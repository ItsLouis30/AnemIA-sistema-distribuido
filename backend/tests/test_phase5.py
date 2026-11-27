"""Una ejecución fallida queda correlacionada sin inventar un diagnóstico."""
from contextlib import contextmanager

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app.core.database import Base
from backend.app.models import AgentLog, Evaluation, Prediction
from backend.app.services import database_service
from backend.app.services.run_identity import new_identity
from backend.tests.test_api import EXAMPLE_CASE


def test_failed_run_persists_state_but_no_prediction(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(engine)

    @contextmanager
    def local_session():
        with Session(engine) as session:
            yield session
            session.commit()

    monkeypatch.setattr(database_service, "db_available", lambda refresh=False: True)
    monkeypatch.setattr(database_service, "session_scope", local_session)
    identity = new_identity("random_forest")
    report = {**identity, "case": EXAMPLE_CASE, "state": "FAILED", "prediction": None,
              "error_code": "ML_UNAVAILABLE", "agent_logs": [{"agent": "prediction_agent",
               "status": "error", "elapsed_ms": 1, "message": "Servicio ML no disponible"}]}

    assert database_service.persist_run(identity["run_id"], report)
    with Session(engine) as session:
        evaluation = session.scalars(select(Evaluation)).one()
        log = session.scalars(select(AgentLog)).one()
        assert evaluation.run_id == log.run_id == identity["run_id"]
        assert evaluation.trace_id == log.trace_id == identity["trace_id"]
        assert evaluation.state == "FAILED"
        assert evaluation.model_version == identity["model_version"]
        assert session.scalars(select(Prediction)).all() == []
