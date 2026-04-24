from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests

from ..utils.http import direct_session


class GeocodeNode:
    CATEGORY = "GeoLens"
    RETURN_TYPES = ("GEO_QUERY",)
    RETURN_NAMES = ("query",)
    FUNCTION = "resolve"

    NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
    USER_AGENT = "geolens/0.1 (ComfyUI custom node)"
    CACHE_TTL_SECONDS = 24 * 60 * 60

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"query": ("GEO_QUERY",)}}

    def resolve(self, query: dict[str, Any]):
        if query.get("lat") is not None and query.get("lon") is not None:
            return (query,)
        address = str(query.get("address") or "").strip()
        if not address:
            raise ValueError("GeoLens geocode requires an address")

        cached = self._cache_get(address)
        if cached is None:
            cached = self._fetch(address)
            self._cache_put(address, cached)

        resolved = dict(query)
        resolved["lat"] = float(cached["lat"])
        resolved["lon"] = float(cached["lon"])
        resolved["formatted_address"] = cached.get("display_name")
        return (resolved,)

    def _fetch(self, address: str) -> dict[str, Any]:
        params = urlencode({"format": "json", "q": address, "limit": 1})
        response = direct_session().get(
            f"{self.NOMINATIM_URL}?{params}",
            headers={"User-Agent": self.USER_AGENT},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        if not payload:
            raise ValueError(
                f"No geocoding result for '{address}'. Try coordinates or a more specific address."
            )
        return payload[0]

    @classmethod
    def _cache_path(cls) -> Path:
        return Path.home() / ".cache" / "geolens" / "geocode.json"

    def _read_cache(self) -> dict[str, Any]:
        path = self._cache_path()
        if not path.exists():
            return {}
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def _cache_get(self, address: str) -> dict[str, Any] | None:
        entry = self._read_cache().get(address.lower())
        if not entry:
            return None
        if time.time() - float(entry.get("stored_at", 0)) > self.CACHE_TTL_SECONDS:
            return None
        return entry.get("result")

    def _cache_put(self, address: str, result: dict[str, Any]) -> None:
        path = self._cache_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        cache = self._read_cache()
        cache[address.lower()] = {"stored_at": time.time(), "result": result}
        path.write_text(json.dumps(cache, indent=2, sort_keys=True), encoding="utf-8")
