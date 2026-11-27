"""Consulta conversacional opcional con contexto clínico reducido."""
from __future__ import annotations

from typing import Any

from agents.llm.gemini_client import generate_text, is_configured


def ask_chat(message: str, report: dict[str, Any] | None = None) -> dict[str, str | None]:
    if not is_configured():
        return {"response": "La consulta a Gemini está desactivada. El análisis y las recomendaciones referenciales del caso siguen disponibles en el reporte.",
                "model": "local"}

    prediction = (report or {}).get("prediction") or {}
    recommendation = (report or {}).get("recommendation") or {}
    diagnosis = prediction.get("diagnosis_code", "sin diagnóstico")
    title = recommendation.get("title", "sin recomendación")
    prompt = (
        "Eres AnemIA, asistente referencial de anemia infantil. Responde en español "
        "de forma breve, sin emitir un diagnóstico definitivo. No solicites identificadores "
        "personales. Contexto mínimo: "
        f"categoría {diagnosis}; recomendación {title}. "
        f"Pregunta: {message[:2000]}"
    )
    response, model = generate_text(prompt)
    return {"response": response, "model": model}
