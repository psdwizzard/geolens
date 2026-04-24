from __future__ import annotations

from typing import Any

import numpy as np
import torch

from ..providers.blacksky import BlackSkyProvider
from ..providers.mapbox import MapboxProvider
from ..providers.planet_labs import PlanetLabsProvider
from ..providers.sentinel2 import Sentinel2Provider
from ..utils.env import get_env


class SatelliteFetchNode:
    CATEGORY = "GeoLens"
    RETURN_TYPES = ("IMAGE", "GEO_META")
    RETURN_NAMES = ("image", "meta")
    FUNCTION = "fetch"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "query": ("GEO_QUERY",),
                "provider": (["auto", "mapbox", "sentinel2", "planet", "blacksky"], {"default": "auto"}),
                "tile_size": (
                    "INT",
                    {"default": 1024, "min": 512, "max": 2048, "step": 256},
                ),
            }
        }

    def fetch(self, query: dict[str, Any], provider: str, tile_size: int):
        query = dict(query)
        query["output_size"] = int(tile_size)
        if provider == "auto":
            return self._fetch_auto(query)
        selected = self._select_provider(provider)
        image_np, meta = selected.fetch(query)
        return self._to_tensor(image_np), meta

    def _fetch_auto(self, query: dict[str, Any]):
        candidates = []
        if get_env("MAPBOX_ACCESS_TOKEN"):
            candidates.append(MapboxProvider())
        if get_env("PLANET_API_KEY"):
            candidates.append(PlanetLabsProvider())
        if get_env("BLACKSKY_API_KEY"):
            candidates.append(BlackSkyProvider())
        candidates.append(Sentinel2Provider())

        last_error: Exception | None = None
        for candidate in candidates:
            try:
                image_np, meta = candidate.fetch(query)
                return self._to_tensor(image_np), meta
            except NotImplementedError as exc:
                last_error = exc
                continue
        if last_error:
            raise last_error
        raise ValueError("GeoLens auto provider routing failed unexpectedly.")

    def _select_provider(self, provider: str):
        if provider == "auto":
            if get_env("MAPBOX_ACCESS_TOKEN"):
                return MapboxProvider()
            if get_env("PLANET_API_KEY"):
                return PlanetLabsProvider()
            if get_env("BLACKSKY_API_KEY"):
                return BlackSkyProvider()
            return Sentinel2Provider()
        if provider == "sentinel2":
            return Sentinel2Provider()
        if provider == "mapbox":
            return MapboxProvider()
        if provider == "planet":
            return PlanetLabsProvider()
        if provider == "blacksky":
            return BlackSkyProvider()
        raise ValueError(f"unsupported GeoLens provider: {provider}")

    @staticmethod
    def _to_tensor(image: np.ndarray):
        if image.ndim != 3 or image.shape[2] not in {3, 4}:
            raise ValueError(f"expected HxWx3/4 image array, got shape {image.shape}")
        if image.shape[2] == 4:
            image = image[:, :, :3]
        if image.dtype == np.uint8:
            image = image.astype(np.float32) / 255.0
        else:
            image = image.astype(np.float32)
        image = np.clip(image, 0.0, 1.0)
        return torch.from_numpy(image)[None, ...]
