"""Automated verification suite for the Sens Labs Inbound Content Engine."""

from __future__ import annotations

import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.config import Settings
from src.copywriter import generate_copy_from_metric
from src.database import ProductionMetric, fetch_production_metrics
from src.instagram_client import MetaGraphClient
from src.renderer import get_viewport_dimensions, render_html_template, render_post_image


class InboundPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.settings = Settings(
            ENV="test",
            DEBUG=False,
            DB_PASSWORD="senha_do_banco_producao",
            GEMINI_API_KEY="sua_chave_aqui",
            IG_ACCOUNT_ID="123456789",
            FB_PAGE_ACCESS_TOKEN="token_de_longa_duracao",
            OUTPUT_DIR=self.temp_dir.name,
            LOG_FILE=str(Path(self.temp_dir.name) / "test.log"),
        )

    def tearDown(self) -> None:
        for logger_name in list(logging.Logger.manager.loggerDict):
            if logger_name.startswith("inbound_engine"):
                logger = logging.getLogger(logger_name)
                for handler in list(logger.handlers):
                    handler.close()
                    logger.removeHandler(handler)
        self.temp_dir.cleanup()

    def test_settings_respects_environment_overrides(self) -> None:
        with patch.dict(os.environ, {"POSTS_PER_DAY": "4", "FEED_VIEWPORT_WIDTH": "1080"}):
            cfg = Settings(POSTS_PER_DAY=4)
            self.assertEqual(cfg.POSTS_PER_DAY, 4)
            self.assertEqual(cfg.FEED_VIEWPORT_WIDTH, 1080)
            self.assertEqual(cfg.STORY_VIEWPORT_HEIGHT, 1920)

    def test_database_fallback_when_placeholder_or_offline(self) -> None:
        metrics = fetch_production_metrics(self.settings)
        self.assertGreaterEqual(len(metrics), 1)
        self.assertEqual(metrics[0].source, "fallback")
        self.assertEqual(metrics[0].product_name, "GlosaZero")

    def test_copywriter_fallback_and_template_context(self) -> None:
        metric = ProductionMetric(
            product_name="GlosaZero",
            metric_value="R$ 15.000,00",
            metric_label="em guias recuperadas",
            raw_count=42,
            raw_amount_brl=15000.0,
            period_label="Hoje",
            source="test",
        )
        copy = generate_copy_from_metric(metric, self.settings)
        self.assertEqual(copy.source, "fallback")
        self.assertIn("#SensLabs", copy.full_caption)
        ctx = copy.to_template_context("feed")
        self.assertEqual(ctx["metric_value"], "R$ 15.000,00")
        self.assertEqual(ctx["viewport_type"], "feed")

    def test_renderer_dynamic_viewports_and_html_injection(self) -> None:
        self.assertEqual(get_viewport_dimensions("feed", self.settings), (1080, 1080))
        self.assertEqual(get_viewport_dimensions("story", self.settings), (1080, 1920))

        ctx = {
            "product_name": "GlosaZero",
            "badge": "PROVA SOCIAL",
            "headline": "Faturamento protegido",
            "metric_value": "R$ 99.900,00",
            "metric_label": "em guias auditadas",
            "subheadline": "Zero intervenção manual.",
            "cta_text": "Fale conosco",
            "viewport_type": "story",
        }
        html = render_html_template(ctx)
        self.assertIn("R$ 99.900,00", html)
        self.assertIn("px-16 py-24", html)

        png_path = render_post_image(
            context=ctx,
            viewport_type="story",
            output_filename="unit_test_story",
            html_only_if_no_browser=True,
            settings=self.settings,
        )
        self.assertTrue(png_path.exists())
        self.assertTrue((Path(self.temp_dir.name) / "unit_test_story.html").exists())

    def test_instagram_client_dry_run_and_mocked_publish(self) -> None:
        dummy_png = Path(self.temp_dir.name) / "sample_feed.png"
        dummy_png.write_bytes(b"\x89PNG\r\n\x1a\n")

        client = MetaGraphClient(self.settings)
        dry_result = client.publish_media(dummy_png, "Legenda teste", "feed", dry_run=True)
        self.assertTrue(dry_result.success)
        self.assertEqual(dry_result.status, "dry_run")

        live_settings = Settings(
            IG_ACCOUNT_ID="99999",
            FB_PAGE_ACCESS_TOKEN="real-looking-token",
            OUTPUT_DIR=self.temp_dir.name,
            LOG_FILE=str(Path(self.temp_dir.name) / "test.log"),
        )
        live_client = MetaGraphClient(live_settings)

        resp_create = MagicMock(ok=True)
        resp_create.json.return_value = {"id": "creation_123"}
        resp_publish = MagicMock(ok=True)
        resp_publish.json.return_value = {"id": "media_456"}

        with patch("src.instagram_client.requests.post", side_effect=[resp_create, resp_publish]) as mock_post:
            live_result = live_client.publish_media(dummy_png, "Legenda real", "feed", dry_run=False)

        self.assertTrue(live_result.success)
        self.assertEqual(live_result.creation_id, "creation_123")
        self.assertEqual(live_result.media_id, "media_456")
        self.assertEqual(live_result.status, "published")
        self.assertEqual(mock_post.call_count, 2)


if __name__ == "__main__":
    unittest.main()
