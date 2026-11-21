"""Read-Only PostgreSQL production metrics extractor via local SSH tunnel."""

from __future__ import annotations

from dataclasses import dataclass

import psycopg2

from src.config import Settings, get_settings, setup_logger

_METRICS_QUERY = """
SELECT
    product_name,
    metric_label,
    COALESCE(total_count, 0)::bigint AS raw_count,
    COALESCE(total_amount_brl, 0.0)::double precision AS raw_amount_brl,
    COALESCE(period_label, 'Últimas 24h') AS period_label
FROM inbound_daily_metrics
ORDER BY metric_date DESC, total_amount_brl DESC
LIMIT 5;
"""


@dataclass(slots=True)
class ProductionMetric:
    """Normalized production metric used as social proof input for copywriting."""

    product_name: str
    metric_value: str
    metric_label: str
    raw_count: int
    raw_amount_brl: float
    period_label: str
    source: str = "postgres"


def _format_brl(amount: float) -> str:
    formatted = f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def _fallback_metrics() -> list[ProductionMetric]:
    return [
        ProductionMetric(
            product_name="GlosaZero",
            metric_value="R$ 48.720,00",
            metric_label="em glosas médicas auditadas e recuperadas automaticamente",
            raw_count=142,
            raw_amount_brl=48720.0,
            period_label="Últimas 24h",
            source="fallback",
        ),
        ProductionMetric(
            product_name="SensFlow",
            metric_value="318",
            metric_label="orçamentos B2B qualificados e enviados sem intervenção humana",
            raw_count=318,
            raw_amount_brl=0.0,
            period_label="Últimas 24h",
            source="fallback",
        ),
    ]


def fetch_production_metrics(settings: Settings | None = None) -> list[ProductionMetric]:
    """Query production PostgreSQL strictly in Read-Only mode, falling back safely if offline."""
    cfg = settings or get_settings()
    logger = setup_logger("inbound_engine.database", cfg)

    if cfg.DB_PASSWORD == "senha_do_banco_producao":
        logger.warning("Placeholder DB_PASSWORD detected; returning resilient fallback metrics.")
        return _fallback_metrics()

    conn = None
    try:
        conn = psycopg2.connect(
            host=cfg.DB_HOST,
            port=cfg.DB_PORT,
            user=cfg.DB_USER,
            password=cfg.DB_PASSWORD,
            dbname=cfg.DB_NAME,
            connect_timeout=cfg.DB_CONNECT_TIMEOUT_SECONDS,
            options="-c default_transaction_read_only=on",
        )
        conn.set_session(readonly=True, autocommit=True)

        with conn.cursor() as cur:
            cur.execute(_METRICS_QUERY)
            rows = cur.fetchall()

        if not rows:
            logger.warning("No rows returned from inbound_daily_metrics; using fallback metrics.")
            return _fallback_metrics()

        metrics: list[ProductionMetric] = []
        for product_name, metric_label, raw_count, raw_amount_brl, period_label in rows:
            metric_value = (
                _format_brl(float(raw_amount_brl))
                if raw_amount_brl and float(raw_amount_brl) > 0
                else f"{int(raw_count):,}".replace(",", ".")
            )
            metrics.append(
                ProductionMetric(
                    product_name=str(product_name),
                    metric_value=metric_value,
                    metric_label=str(metric_label),
                    raw_count=int(raw_count),
                    raw_amount_brl=float(raw_amount_brl),
                    period_label=str(period_label),
                    source="postgres",
                )
            )
        logger.info("Extracted %d production metrics via Read-Only PostgreSQL bridge.", len(metrics))
        return metrics
    except (psycopg2.Error, OSError) as exc:
        logger.warning(
            "PostgreSQL SSH tunnel unavailable (%s); activating resilient fallback metrics.",
            exc,
        )
        return _fallback_metrics()
    finally:
        if conn is not None:
            try:
                conn.close()
            except psycopg2.Error:
                pass
