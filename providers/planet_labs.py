from __future__ import annotations

from typing import Any

import numpy as np

from .base import ImageryProvider
from ..utils.env import get_env
from ..utils.types import GeoMeta


class PlanetLabsProvider(ImageryProvider):
    name = "planet"

    def fetch(self, query: dict[str, Any]) -> tuple[np.ndarray, GeoMeta]:
        if not get_env("PLANET_API_KEY"):
            raise ValueError("PLANET_API_KEY is not set; choose sentinel2 or auto fallback.")
        raise NotImplementedError("Planet Labs provider is a GeoLens stub pending API-key integration.")
