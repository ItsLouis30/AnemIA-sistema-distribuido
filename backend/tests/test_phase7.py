"""Seguridad de la demo sin depender de red ni de credenciales reales."""
from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.core import security
from backend.app.main import app
from backend.tests.test_api import EXAMPLE_CASE


def test_admin_endpoints_are_closed_by_default(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_token", "")
    client = TestClient(app)
    assert client.get("/agents/logs").status_code == 403
    assert client.get("/dashboard").status_code == 403


def test_admin_token_is_required(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_token", "demo-secret")
    client = TestClient(app)
    assert client.get("/dashboard", headers={"X-Admin-Token": "wrong"}).status_code == 403
    assert client.get("/dashboard", headers={"X-Admin-Token": "demo-secret"}).status_code == 200


def test_body_size_limit(monkeypatch):
    monkeypatch.setattr(get_settings(), "max_request_bytes", 100)
    response = TestClient(app).post("/predict", json={"case": EXAMPLE_CASE})
    assert response.status_code == 413


def test_rate_limit_window(monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_per_minute", 2)
    security._hits.clear()
    assert security.allow_request("phase7", now=100)
    assert security.allow_request("phase7", now=101)
    assert not security.allow_request("phase7", now=102)
    assert security.allow_request("phase7", now=161)
    security._hits.clear()


def test_gemini_requires_explicit_opt_in(monkeypatch):
    from agents.llm import gemini_client
    monkeypatch.setenv("GEMINI_API_KEY", "dummy")
    monkeypatch.delenv("GEMINI_ALLOW_EXTERNAL_CLINICAL", raising=False)
    assert not gemini_client.is_configured()
    monkeypatch.setenv("GEMINI_ALLOW_EXTERNAL_CLINICAL", "true")
    assert gemini_client.is_configured()


def test_recommendation_prompt_omits_full_case():
    from agents.recommendation_agent import _build_prompt
    text = _build_prompt({"diagnosis_label": "Normal"}, EXAMPLE_CASE, {})
    assert "3877" not in text and "13.7" not in text and "53.62" not in text


def test_agent_error_does_not_echo_clinical_values():
    from agents.base import Agent

    class FailingAgent(Agent):
        def process(self, context):
            raise RuntimeError("Hemoglobina 13.7 y DNI privado")

    log = FailingAgent().run({})
    assert log.status == "error"
    assert "13.7" not in log.message and "DNI" not in log.message
    assert not log.detail


def test_chat_does_not_send_complete_report(monkeypatch):
    from backend.app.services import chat_service
    sent = []
    monkeypatch.setattr(chat_service, "is_configured", lambda: True)
    monkeypatch.setattr(chat_service, "generate_text",
                        lambda prompt: (sent.append(prompt) or "respuesta", "mock"))
    chat_service.ask_chat("¿Qué significa?", {
        "case": {"Hemoglobina": 13.7, "AlturaREN": 3877},
        "prediction": {"diagnosis_code": "Normal"},
    })
    assert "13.7" not in sent[0] and "3877" not in sent[0]
