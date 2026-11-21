"""Playwright + Jinja2 code-first rendering engine for Feed and Story PNG assets."""

from __future__ import annotations

import base64
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.config import BASE_DIR, Settings, get_settings, setup_logger

ViewportFormat = Literal["feed", "story"]

TEMPLATES_DIR = BASE_DIR / "assets" / "templates"

# Valid 1x1 transparent PNG used solely when dry-run fallback is explicitly requested without Chromium
_FALLBACK_PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def get_viewport_dimensions(
    viewport_type: ViewportFormat,
    settings: Settings | None = None,
) -> tuple[int, int]:
    """Return (width, height) pixel dimensions for feed (1080x1080) or story (1080x1920)."""
    cfg = settings or get_settings()
    if viewport_type == "feed":
        return cfg.FEED_VIEWPORT_WIDTH, cfg.FEED_VIEWPORT_HEIGHT
    if viewport_type == "story":
        return cfg.STORY_VIEWPORT_WIDTH, cfg.STORY_VIEWPORT_HEIGHT
    raise ValueError(f"Unsupported viewport_type: {viewport_type!r}")


def render_html_template(
    context: dict[str, Any],
    template_name: str = "post_base.html",
) -> str:
    """Compile Jinja2 HTML template with provided context variables."""
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(template_name)
    return template.render(**context)


def render_post_image(
    context: dict[str, Any],
    viewport_type: ViewportFormat = "feed",
    output_filename: str | None = None,
    template_name: str = "post_base.html",
    html_only_if_no_browser: bool = False,
    settings: Settings | None = None,
) -> Path:
    """Render HTML template and capture a high-resolution PNG screenshot via headless Playwright."""
    cfg = settings or get_settings()
    logger = setup_logger("inbound_engine.renderer", cfg)

    width, height = get_viewport_dimensions(viewport_type, cfg)
    render_ctx = {
        "date_label": datetime.now().strftime("%d/%m/%Y • SENS LABS"),
        **context,
        "viewport_type": viewport_type,
    }

    html_content = render_html_template(render_ctx, template_name=template_name)

    output_dir = cfg.output_dir_path
    output_dir.mkdir(parents=True, exist_ok=True)

    stem = output_filename or f"post_{viewport_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    stem = stem.removesuffix(".png")
    html_path = output_dir / f"{stem}.html"
    png_path = output_dir / f"{stem}.png"

    html_path.write_text(html_content, encoding="utf-8")
    logger.info("Compiled HTML template saved to %s (%dx%d)", html_path, width, height)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        if html_only_if_no_browser:
            logger.warning("Playwright not installed; writing fallback PNG stub at %s", png_path)
            png_path.write_bytes(_FALLBACK_PNG_BYTES)
            return png_path
        raise RuntimeError(
            "Playwright is not installed. Run `pip install playwright && playwright install chromium`."
        ) from exc

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(
                viewport={"width": width, "height": height},
                device_scale_factor=cfg.DEVICE_SCALE_FACTOR,
            )
            page.set_content(html_content, wait_until="networkidle")
            page.screenshot(path=str(png_path), type="png", full_page=False)
            browser.close()
        logger.info("Rendered high-res PNG screenshot at %s", png_path)
        return png_path
    except Exception as exc:
        if html_only_if_no_browser:
            logger.warning(
                "Headless browser unavailable (%s); writing fallback PNG stub at %s",
                exc,
                png_path,
            )
            png_path.write_bytes(_FALLBACK_PNG_BYTES)
            return png_path
        raise RuntimeError(f"Playwright rendering failed: {exc}") from exc
