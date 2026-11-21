"""Cron-ready CLI orchestrator for the Sens Labs Inbound Content Engine."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from src.config import get_settings, setup_logger
from src.copywriter import generate_copy_from_metric
from src.database import fetch_production_metrics
from src.instagram_client import MetaGraphClient, PublishResult
from src.renderer import ViewportFormat, render_post_image


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sens Labs Inbound Content Engine — Dados -> IA -> Playwright -> Meta Graph API"
    )
    parser.add_argument(
        "--format",
        choices=("feed", "story", "both"),
        default="feed",
        help="Formato de renderizacao/publicacao (feed 1080x1080, story 1080x1920 ou both).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Executa o pipeline completo sem publicar na Meta Graph API.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Sobrescreve POSTS_PER_DAY para limitar quantas metricas processar.",
    )
    parser.add_argument(
        "--allow-html-fallback",
        action="store_true",
        help="Permite gerar stub PNG se o binario headless do Playwright nao estiver instalado.",
    )
    return parser.parse_args(argv)


def run_pipeline(
    fmt: str = "feed",
    dry_run: bool = False,
    limit: int | None = None,
    allow_html_fallback: bool = False,
) -> list[PublishResult]:
    """Execute end-to-end inbound content pipeline."""
    settings = get_settings()
    logger = setup_logger("inbound_engine.main", settings)

    max_posts = limit if limit is not None else settings.POSTS_PER_DAY
    formats: list[ViewportFormat] = ["feed", "story"] if fmt == "both" else [fmt]  # type: ignore[list-item]

    logger.info(
        "Starting Inbound Engine (env=%s, formats=%s, max_posts=%d, dry_run=%s)",
        settings.ENV,
        formats,
        max_posts,
        dry_run,
    )

    metrics = fetch_production_metrics(settings)[:max_posts]
    client = MetaGraphClient(settings)
    results: list[PublishResult] = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for idx, metric in enumerate(metrics, start=1):
        copy = generate_copy_from_metric(metric, settings)
        slug = metric.product_name.lower().replace(" ", "_")

        for viewport in formats:
            filename = f"{timestamp}_{idx}_{slug}_{viewport}"
            image_path = render_post_image(
                context=copy.to_template_context(viewport),
                viewport_type=viewport,
                output_filename=filename,
                html_only_if_no_browser=allow_html_fallback,
                settings=settings,
            )
            result = client.publish_media(
                image_path=image_path,
                caption=copy.full_caption,
                viewport_type=viewport,
                dry_run=dry_run,
            )
            results.append(result)
            logger.info(
                "Item %d (%s/%s) finished: success=%s status=%s asset=%s",
                idx,
                metric.product_name,
                viewport,
                result.success,
                result.status,
                image_path.name,
            )

    succeeded = sum(1 for r in results if r.success)
    logger.info("Pipeline completed: %d/%d publications succeeded.", succeeded, len(results))
    return results


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    results = run_pipeline(
        fmt=args.format,
        dry_run=args.dry_run,
        limit=args.limit,
        allow_html_fallback=args.allow_html_fallback,
    )
    if results and all(r.success for r in results):
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
