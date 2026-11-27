"""Contratos e identidad antes de separar procesos."""
import uuid
import json
import logging
from contextlib import contextmanager

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from fastapi.testclient import TestClient

from agents.orchestrator_agent import Orchestrator
from backend.app.main import app
from backend.app.schemas.service_contracts import MLPredictRequest, ServiceIdentity, XAIExplainRequest
from backend.app.services.run_identity import model_version, new_identity
from backend.app.services import database_service
from backend.app.core.database import Base
from backend.app.models import AgentLog, Evaluation
from backend.app.utils.logger import JsonFormatter
from backend.tests.test_api import EXAMPLE_CASE


client = TestClient(app)


def test_contracts_and_model_identity():
    identity = ServiceIdentity(**new_identity("random_forest"))
    assert uuid.UUID(identity.run_id).version == 4
    assert uuid.UUID(identity.trace_id).version == 4
    assert len(identity.model_version) == 64
    assert identity.model_version == model_version("random_forest")
    assert MLPredictRequest(identity=identity, case=EXAMPLE_CASE, model="random_forest").case.EdadMeses == 53.62
    assert XAIExplainRequest(identity=identity, case=EXAMPLE_CASE, model="random_forest",
                             diagnosis_code="Normal").diagnosis_code == "Normal"


def test_health_endpoints_are_separate():
    assert client.get("/health/live").json() == {"status": "alive"}
    ready = client.get("/health/ready")
    assert ready.status_code in (200, 503)
    assert ready.json()["status"] in ("ready", "not_ready")


def test_agent_error_is_sanitized_and_survives_monitoring(monkeypatch):
    orchestrator = Orchestrator()
    def fail(_context):
        raise ValueError("fallo original")
    monkeypatch.setattr(orchestrator.pipeline[0], "process", fail)
    identity = new_identity("random_forest")
    result = orchestrator.run(EXAMPLE_CASE, identity=identity)
    assert result["ok"] is False
    assert result["error"] == "El agente no pudo completar su tarea"
    assert result["run_id"] == identity["run_id"]
    assert result["agent_logs"][-1]["agent"] == "monitoring_agent"


def test_public_pipeline_keeps_response_and_adds_metadata(monkeypatch, ml_inprocess):
    monkeypatch.setattr("backend.app.services.pipeline_service.persist_run", lambda *_: True)
    response = client.post("/agents/run", json={"case": EXAMPLE_CASE, "model": "random_forest"})
    assert response.status_code == 200
    result = response.json()
    assert result["ok"] and result["persisted"]
    assert result["state"] in ("COMPLETED", "DEGRADED")
    assert uuid.UUID(result["run_id"]).version == 4
    assert uuid.UUID(result["trace_id"]).version == 4
    assert len(result["model_version"]) == 64
    assert result["prediction"]["diagnosis_code"]
    assert all(log["run_id"] == result["run_id"] and log["trace_id"] == result["trace_id"]
               for log in result["agent_logs"])


def test_identity_and_state_are_persisted(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(engine)

    @contextmanager
    def temporary_session():
        with Session(engine) as session:
            yield session
            session.commit()

    monkeypatch.setattr(database_service, "db_available", lambda refresh=False: True)
    monkeypatch.setattr(database_service, "session_scope", temporary_session)
    identity = new_identity("random_forest")
    report = {**identity, "state": "COMPLETED", "case": EXAMPLE_CASE,
              "prediction": {"model": "random_forest", "diagnosis_code": "Normal",
                             "diagnosis_label": "Normal", "probability": 98.0,
                             "class_probabilities": {"Normal": 0.98}},
              "agent_logs": [{"agent": "data_agent", "status": "ok", "elapsed_ms": 1,
                              "message": "validado"}]}
    assert database_service.persist_run(identity["run_id"], report)
    with Session(engine) as session:
        evaluation = session.scalars(select(Evaluation)).one()
        agent_log = session.scalars(select(AgentLog)).one()
        assert evaluation.run_id == agent_log.run_id == identity["run_id"]
        assert evaluation.trace_id == agent_log.trace_id == identity["trace_id"]
        assert evaluation.model_version == identity["model_version"]
        assert evaluation.state == "COMPLETED"


def test_correlated_json_log_excludes_case():
    identity = new_identity("random_forest")
    record = logging.LogRecord("anemia.pipeline", logging.INFO, __file__, 1,
                               "run_started", (), None)
    record.identity = identity
    record.state = "IN_PROGRESS"
    event = json.loads(JsonFormatter().format(record))
    assert event["run_id"] == identity["run_id"]
    assert event["trace_id"] == identity["trace_id"]
    assert event["state"] == "IN_PROGRESS"
    assert "case" not in event and "Hemoglobina" not in str(event)
