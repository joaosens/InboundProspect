"""Meta Graph API client for Instagram Content Publishing (Feed and Stories)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

from src.config import Settings, get_settings, setup_logger


@dataclass(slots=True)
class PublishResult:
    """Result payload returned by Instagram publishing operations."""

    success: bool
    creation_id: str | None = None
    media_id: str | None = None
    image_url: str | None = None
    status: str = "unknown"
    error: str | None = None


class MetaGraphClient:
    """Two-step Instagram Content Publishing API client (/media -> /media_publish)."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.logger = setup_logger("inbound_engine.instagram", self.settings)

    @property
    def base_url(self) -> str:
        return (
            f"https://graph.facebook.com/"
            f"{self.settings.META_GRAPH_VERSION}/{self.settings.IG_ACCOUNT_ID}"
        )

    def resolve_public_image_url(self, image_path: Path) -> str:
        """Build public HTTPS URL required by Meta Graph API for container creation."""
        base = self.settings.PUBLIC_IMAGE_BASE_URL.rstrip("/")
        return f"{base}/{image_path.name}"

    def _has_placeholder_credentials(self) -> bool:
        return (
            not self.settings.IG_ACCOUNT_ID
            or self.settings.IG_ACCOUNT_ID == "id_da_conta_instagram"
            or not self.settings.FB_PAGE_ACCESS_TOKEN
            or self.settings.FB_PAGE_ACCESS_TOKEN == "token_de_longa_duracao"
        )

    def publish_media(
        self,
        image_path: Path,
        caption: str,
        viewport_type: str = "feed",
        dry_run: bool = False,
    ) -> PublishResult:
        """Publish rendered PNG asset + caption to Instagram Feed or Stories."""
        if not image_path.exists():
            msg = f"Image file not found: {image_path}"
            self.logger.error(msg)
            return PublishResult(success=False, status="missing_asset", error=msg)

        image_url = self.resolve_public_image_url(image_path)

        if dry_run or self._has_placeholder_credentials():
            reason = "dry_run" if dry_run else "placeholder_credentials"
            self.logger.info(
                "Skipping live Meta Graph API call (%s): format=%s image_url=%s",
                reason,
                viewport_type,
                image_url,
            )
            return PublishResult(
                success=True,
                creation_id="dry-run-creation-id",
                media_id="dry-run-media-id",
                image_url=image_url,
                status=reason,
            )

        container_payload: dict[str, Any] = {
            "image_url": image_url,
            "access_token": self.settings.FB_PAGE_ACCESS_TOKEN,
        }
        if viewport_type == "story":
            container_payload["media_type"] = "STORIES"
        else:
            container_payload["caption"] = caption

        try:
            # Step 1: Create IG Media Container
            create_resp = requests.post(
                f"{self.base_url}/media",
                data=container_payload,
                timeout=self.settings.META_API_TIMEOUT_SECONDS,
            )
            create_data = create_resp.json()
            if not create_resp.ok or "id" not in create_data:
                err_msg = str(create_data.get("error", create_data))
                self.logger.error("Meta /media container creation failed: %s", err_msg)
                return PublishResult(
                    success=False,
                    image_url=image_url,
                    status="container_error",
                    error=err_msg,
                )

            creation_id = str(create_data["id"])
            self.logger.info("Created Meta media container: %s", creation_id)

            # Step 2: Publish IG Media Container
            publish_resp = requests.post(
                f"{self.base_url}/media_publish",
                data={
                    "creation_id": creation_id,
                    "access_token": self.settings.FB_PAGE_ACCESS_TOKEN,
                },
                timeout=self.settings.META_API_TIMEOUT_SECONDS,
            )
            publish_data = publish_resp.json()
            if not publish_resp.ok or "id" not in publish_data:
                err_msg = str(publish_data.get("error", publish_data))
                self.logger.error("Meta /media_publish failed: %s", err_msg)
                return PublishResult(
                    success=False,
                    creation_id=creation_id,
                    image_url=image_url,
                    status="publish_error",
                    error=err_msg,
                )

            media_id = str(publish_data["id"])
            self.logger.info("Published Instagram media successfully: media_id=%s", media_id)
            return PublishResult(
                success=True,
                creation_id=creation_id,
                media_id=media_id,
                image_url=image_url,
                status="published",
            )
        except (requests.RequestException, ValueError) as exc:
            self.logger.error("Meta Graph API network/payload error: %s", exc)
            return PublishResult(
                success=False,
                image_url=image_url,
                status="network_error",
                error=str(exc),
            )
