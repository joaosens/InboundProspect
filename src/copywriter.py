"""AI Copywriter (Gemini) with deterministic fallback and template context mapper."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import httpx

from src.config import Settings, get_settings, setup_logger
from src.database import ProductionMetric


@dataclass(slots=True)
class GeneratedCopy:
    """Copy payload ready for both HTML template injection and Instagram caption."""

    product_name: str
    badge: str
    headline: str
    metric_value: str
    metric_label: str
    subheadline: str
    cta_text: str
    caption: str
    hashtags: str
    source: str = "gemini"

    def to_template_context(self, viewport_type: str = "feed") -> dict[str, Any]:
        """Map generated copy directly to Jinja2 template placeholders."""
        return {
            "product_name": self.product_name,
            "badge": self.badge,
            "headline": self.headline,
            "metric_value": self.metric_value,
            "metric_label": self.metric_label,
            "subheadline": self.subheadline,
            "cta_text": self.cta_text,
            "viewport_type": viewport_type,
        }

    @property
    def full_caption(self) -> str:
        """Return caption joined with configured hashtags."""
        return f"{self.caption.strip()}\n\n{self.hashtags.strip()}".strip()


def _build_fallback_copy(metric: ProductionMetric, settings: Settings) -> GeneratedCopy:
    return GeneratedCopy(
        product_name=metric.product_name,
        badge=f"PROVA SOCIAL • {metric.period_label.upper()}",
        headline=f"Resultado real sem aumentar sua equipe operacional.",
        metric_value=metric.metric_value,
        metric_label=metric.metric_label,
        subheadline=(
            f"Enquanto processos manuais travam o faturamento, o {metric.product_name} "
            f"processou {metric.raw_count} operações em produção com precisão auditável."
        ),
        cta_text="Quer rodar esse motor na sua operação?",
        caption=(
            f"Dados reais de produção ({metric.period_label}) no {metric.product_name}: "
            f"{metric.metric_value} {metric.metric_label}.\n\n"
            "Sem planilhas manuais, sem gargalo operacional. Automação B2B desenhada para "
            "proteger margem e acelerar receita.\n\n"
            "Envie 'DIAGNÓSTICO' no Direct para aplicar na sua empresa."
        ),
        hashtags=settings.DEFAULT_HASHTAGS,
        source="fallback",
    )


def _extract_gemini_json(payload: dict[str, Any]) -> dict[str, str]:
    candidates = payload.get("candidates") or []
    text = candidates[0]["content"]["parts"][0]["text"]
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("Gemini output JSON is not an object.")
    return {str(k): str(v) for k, v in parsed.items()}


def generate_copy_from_metric(
    metric: ProductionMetric,
    settings: Settings | None = None,
) -> GeneratedCopy:
    """Generate high-conversion B2B social proof copy via Gemini with resilient fallback."""
    cfg = settings or get_settings()
    logger = setup_logger("inbound_engine.copywriter", cfg)

    if not cfg.GEMINI_API_KEY or cfg.GEMINI_API_KEY == "sua_chave_aqui":
        logger.warning("Placeholder GEMINI_API_KEY detected; using deterministic fallback copy.")
        return _build_fallback_copy(metric, cfg)

    prompt = (
        "Você é um copywriter B2B sênior da Sens Labs. Gere uma peça de prova social curta, "
        "direta e de alta conversão em Português (PT-BR) com base na métrica real abaixo.\n"
        f"- Produto: {metric.product_name}\n"
        f"- Valor destacado: {metric.metric_value}\n"
        f"- Descrição da métrica: {metric.metric_label}\n"
        f"- Quantidade processada: {metric.raw_count}\n"
        f"- Período: {metric.period_label}\n\n"
        "Retorne EXCLUSIVAMENTE um JSON válido com as chaves:\n"
        '{"badge": "...", "headline": "...", "subheadline": "...", "cta_text": "...", "caption": "..."}'
    )

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{cfg.GEMINI_MODEL}:generateContent?key={cfg.GEMINI_API_KEY}"
    )
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.4,
        },
    }

    try:
        with httpx.Client(timeout=cfg.AI_TIMEOUT_SECONDS) as client:
            response = client.post(endpoint, json=body)
            response.raise_for_status()
            data = _extract_gemini_json(response.json())

        fallback = _build_fallback_copy(metric, cfg)
        generated = GeneratedCopy(
            product_name=metric.product_name,
            badge=data.get("badge") or fallback.badge,
            headline=data.get("headline") or fallback.headline,
            metric_value=metric.metric_value,
            metric_label=metric.metric_label,
            subheadline=data.get("subheadline") or fallback.subheadline,
            cta_text=data.get("cta_text") or fallback.cta_text,
            caption=data.get("caption") or fallback.caption,
            hashtags=cfg.DEFAULT_HASHTAGS,
            source="gemini",
        )
        logger.info("Generated AI copy via Gemini (%s) for %s.", cfg.GEMINI_MODEL, metric.product_name)
        return generated
    except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError) as exc:
        logger.warning("Gemini API failed (%s); falling back to deterministic copy.", exc)
        return _build_fallback_copy(metric, cfg)
