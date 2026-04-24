from __future__ import annotations

import io
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

import numpy as np
from PIL import Image

from .base import ImageryProvider
from ..utils.coord_pixel import compute_bbox, latlon_to_px
from ..utils.env import get_env
from ..utils.http import direct_session
from ..utils.types import GeoMeta, make_geo_meta


class MapboxProvider(ImageryProvider):
    name = "mapbox"
    STATIC_URL = "https://api.mapbox.com/styles/v1/mapbox/satellite-v9/static"

    def fetch(self, query: dict[str, Any]) -> tuple[np.ndarray, GeoMeta]:
        token = get_env("MAPBOX_ACCESS_TOKEN")
        if not token:
            raise ValueError("MAPBOX_ACCESS_TOKEN is not set; add it to GeoLens/.env.")

        lat = float(query["lat"])
        lon = float(query["lon"])
        bbox_km = float(query["bbox_km"])
        target_size = _clamp_output_size(int(query.get("output_size", 1024)))
        request_size, scale_suffix = _mapbox_request_size(target_size)
        bbox = compute_bbox(lat, lon, bbox_km)

        bbox_part = ",".join(f"{value:.8f}" for value in bbox)
        params = urlencode({"access_token": token, "padding": 0})
        url = f"{self.STATIC_URL}/[{bbox_part}]/{request_size}x{request_size}{scale_suffix}?{params}"
        response = direct_session().get(url, timeout=60)
        response.raise_for_status()

        image = Image.open(io.BytesIO(response.content)).convert("RGB")
        image_np = np.asarray(image)
        height, width = image_np.shape[:2]
        pin_px = latlon_to_px(lat, lon, bbox, width, height)
        meta = make_geo_meta(
            query=query,
            lat=lat,
            lon=lon,
            formatted_address=query.get("formatted_address"),
            bbox=bbox,
            provider=self.name,
            capture_date=datetime.now(UTC).isoformat(),
            cloud_cover_pct=None,
            width=width,
            height=height,
            pin_px=pin_px,
        )
        return image_np, meta


def _clamp_output_size(size: int) -> int:
    if size < 512:
        return 512
    if size > 2048:
        return 2048
    return size


def _mapbox_request_size(target_size: int) -> tuple[int, str]:
    # Static Images request dimensions max at 1280 px. @2x gives a larger
    # returned raster while staying inside the request-size limit.
    if target_size > 1280:
        return min(1280, max(512, round(target_size / 2))), "@2x"
    return target_size, ""
