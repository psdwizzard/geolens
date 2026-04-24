from __future__ import annotations

import io
import json
import tarfile
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np
import requests
from PIL import Image

from .base import ImageryProvider
from ..utils.coord_pixel import compute_bbox, latlon_to_px
from ..utils.env import get_env
from ..utils.http import direct_session
from ..utils.types import GeoMeta, make_geo_meta


class Sentinel2Provider(ImageryProvider):
    name = "sentinel2"
    TOKEN_URL = "https://services.sentinel-hub.com/auth/realms/main/protocol/openid-connect/token"
    PROCESS_URL = "https://services.sentinel-hub.com/api/v1/process"

    _token: str | None = None
    _token_expires_at: datetime | None = None

    def fetch(self, query: dict[str, Any]) -> tuple[np.ndarray, GeoMeta]:
        lat = float(query["lat"])
        lon = float(query["lon"])
        bbox_km = float(query["bbox_km"])
        width = height = _clamp_output_size(int(query.get("output_size", 1024)))
        bbox = compute_bbox(lat, lon, bbox_km)

        image, sentinel_meta = self._process_api(bbox, width, height)
        capture_date = sentinel_meta.get("capture_date") or datetime.now(UTC).isoformat()
        cloud_cover = sentinel_meta.get("cloud_cover_pct")
        pin_px = latlon_to_px(lat, lon, bbox, width, height)
        meta = make_geo_meta(
            query=query,
            lat=lat,
            lon=lon,
            formatted_address=query.get("formatted_address"),
            bbox=bbox,
            provider=self.name,
            capture_date=capture_date,
            cloud_cover_pct=cloud_cover,
            width=width,
            height=height,
            pin_px=pin_px,
        )
        return image, meta

    def _process_api(self, bbox: list[float], width: int, height: int) -> tuple[np.ndarray, dict[str, Any]]:
        token = self._get_token()
        now = datetime.now(UTC)
        time_from = (now - timedelta(days=60)).strftime("%Y-%m-%dT00:00:00Z")
        time_to = now.strftime("%Y-%m-%dT23:59:59Z")
        body = {
            "input": {
                "bounds": {
                    "bbox": bbox,
                    "properties": {"crs": "http://www.opengis.net/def/crs/EPSG/0/4326"},
                },
                "data": [
                    {
                        "type": "sentinel-2-l2a",
                        "dataFilter": {
                            "timeRange": {"from": time_from, "to": time_to},
                            "maxCloudCoverage": 40,
                            "mosaickingOrder": "leastCC",
                        },
                    }
                ],
            },
            "output": {
                "width": width,
                "height": height,
                "responses": [
                    {"identifier": "default", "format": {"type": "image/png"}},
                    {"identifier": "userdata", "format": {"type": "application/json"}},
                ],
            },
            "evalscript": EVALSCRIPT_TRUE_COLOR_WITH_METADATA,
        }
        response = direct_session().post(
            self.PROCESS_URL,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/tar",
            },
            json=body,
            timeout=90,
        )
        response.raise_for_status()
        return self._parse_tar_response(response.content)

    @classmethod
    def _get_token(cls) -> str:
        client_id = get_env("SH_CLIENT_ID")
        client_secret = get_env("SH_CLIENT_SECRET")
        if not client_id or not client_secret:
            raise ValueError(
                "Sentinel Hub credentials are not set. Add SH_CLIENT_ID and SH_CLIENT_SECRET "
                "to GeoLens/.env or your environment, then rerun the graph."
            )
        if cls._token and cls._token_expires_at and cls._token_expires_at > datetime.now(UTC):
            return cls._token

        response = direct_session().post(
            cls.TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        cls._token = payload["access_token"]
        expires_in = int(payload.get("expires_in", 300))
        cls._token_expires_at = datetime.now(UTC) + timedelta(seconds=max(30, expires_in - 60))
        return cls._token

    @staticmethod
    def _parse_tar_response(content: bytes) -> tuple[np.ndarray, dict[str, Any]]:
        image_bytes: bytes | None = None
        userdata: dict[str, Any] = {}
        with tarfile.open(fileobj=io.BytesIO(content)) as archive:
            for member in archive.getmembers():
                extracted = archive.extractfile(member)
                if extracted is None:
                    continue
                data = extracted.read()
                name = member.name.lower()
                if name.endswith(".png") or name == "default":
                    image_bytes = data
                elif name.endswith(".json") or "userdata" in name:
                    userdata = json.loads(data.decode("utf-8"))

        if image_bytes is None:
            raise ValueError("Sentinel Hub response did not contain a PNG image.")
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        return np.asarray(image), _extract_scene_metadata(userdata)


def _extract_scene_metadata(userdata: dict[str, Any]) -> dict[str, Any]:
    scenes = userdata.get("scenes") or userdata.get("inputMetadata", {}).get("scenes") or {}
    tiles = []
    for orbit in scenes.get("orbits", []) if isinstance(scenes, dict) else []:
        tiles.extend(orbit.get("tiles", []))
    if not tiles and isinstance(scenes, dict):
        tiles = scenes.get("tiles", [])
    if not tiles:
        return {}

    tile = tiles[0]
    return {
        "capture_date": tile.get("date"),
        "cloud_cover_pct": tile.get("cloudCoverage"),
    }


def _clamp_output_size(size: int) -> int:
    if size < 512:
        return 512
    if size > 2048:
        return 2048
    return size


EVALSCRIPT_TRUE_COLOR_WITH_METADATA = """
//VERSION=3
function setup() {
  return {
    input: [{ bands: ["B04", "B03", "B02", "dataMask"] }],
    output: [{ id: "default", bands: 4, sampleType: "UINT8" }]
  };
}

function updateOutputMetadata(scenes, inputMetadata, outputMetadata) {
  outputMetadata.userData = { scenes: scenes };
}

function evaluatePixel(sample) {
  return {
    default: [
      Math.min(255, sample.B04 * 255 * 2.5),
      Math.min(255, sample.B03 * 255 * 2.5),
      Math.min(255, sample.B02 * 255 * 2.5),
      sample.dataMask * 255
    ]
  };
}
"""
