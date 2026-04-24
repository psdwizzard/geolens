from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import numpy as np

from ..utils.types import GeoMeta


class ImageryProvider(ABC):
    name: str

    @abstractmethod
    def fetch(self, query: dict[str, Any]) -> tuple[np.ndarray, GeoMeta]:
        raise NotImplementedError
