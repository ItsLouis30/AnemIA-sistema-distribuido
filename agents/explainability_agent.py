"""
agents/explainability_agent.py — Agente 4 · Explicabilidad XAI
================================================================
Genera explicaciones SHAP (global + local) y LIME (local) para el caso,
extrayendo los factores de mayor influencia en el diagnóstico.
"""
from __future__ import annotations

from typing import Any, Dict

from agents.base import Agent
from backend.app.services.xai_client import XAIServiceError, explain


class ExplainabilityAgent(Agent):
    name = "explainability_agent"
    description = "Calcula importancia de variables vía SHAP y LIME."

    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        case = context["case"]
        model_name = context.get("model", "random_forest")

        try:
            result = explain(case, model_name, context["identity"],
                             context["prediction"]["diagnosis_code"])
        except XAIServiceError as exc:
            context["degradation_code"] = "XAI_DEGRADED"
            context["xai_error_code"] = exc.code
            raise
        result["_message"] = f"Factor más influyente: {result['top_factor']}."
        context["explainability"] = result
        return result
