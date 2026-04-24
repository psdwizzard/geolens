from __future__ import annotations

from typing import Any, TypedDict


class GeoQuery(TypedDict):
    mode: str
    address: str
    lat: float | None
    lon: float | None
    bbox_km: float


class GeoMeta(TypedDict):
    request: dict[str, Any]
    lat: float
    lon: float
    formatted_address: str | None
    bbox: list[float]
    provider: str
    capture_date: str
    cloud_cover_pct: float | None
    original_width: int
    original_height: int
    final_width: int
    final_height: int
    pin_px_original: list[int]
    pin_px_final: list[int]


def make_geo_meta(
    *,
    query: GeoQuery,
    lat: float,
    lon: float,
    formatted_address: str | None,
    bbox: list[float],
    provider: str,
    capture_date: str,
    cloud_cover_pct: float | None,
    width: int,
    height: int,
    pin_px: tuple[int, int],
) -> GeoMeta:
    return {
        "request": {
            "mode": query["mode"],
            "address": query.get("address", ""),
            "bbox_km": query["bbox_km"],
        },
        "lat": lat,
        "lon": lon,
        "formatted_address": formatted_address,
        "bbox": bbox,
        "provider": provider,
        "capture_date": capture_date,
        "cloud_cover_pct": cloud_cover_pct,
        "original_width": width,
        "original_height": height,
        "final_width": width,
        "final_height": height,
        "pin_px_original": [pin_px[0], pin_px[1]],
        "pin_px_final": [pin_px[0], pin_px[1]],
    }
