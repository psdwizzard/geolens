from __future__ import annotations

import math


def compute_bbox(lat: float, lon: float, bbox_km: float) -> list[float]:
    """Return [min_lon, min_lat, max_lon, max_lat] around a point."""
    if not -90 <= lat <= 90:
        raise ValueError(f"latitude out of range: {lat}")
    if not -180 <= lon <= 180:
        raise ValueError(f"longitude out of range: {lon}")
    if bbox_km <= 0:
        raise ValueError(f"bbox_km must be positive: {bbox_km}")

    half_km = bbox_km / 2.0
    dlat = half_km / 111.32
    cos_lat = math.cos(math.radians(lat))
    if abs(cos_lat) < 1e-6:
        raise ValueError("bbox longitude span is undefined near the poles")
    dlon = half_km / (111.32 * cos_lat)
    return [lon - dlon, lat - dlat, lon + dlon, lat + dlat]


def latlon_to_px(
    lat: float,
    lon: float,
    bbox: list[float] | tuple[float, float, float, float],
    width: int,
    height: int,
) -> tuple[int, int]:
    min_lon, min_lat, max_lon, max_lat = bbox
    if width <= 0 or height <= 0:
        raise ValueError("image dimensions must be positive")
    if max_lon == min_lon or max_lat == min_lat:
        raise ValueError("bbox has zero area")

    x = (lon - min_lon) / (max_lon - min_lon) * width
    y = (max_lat - lat) / (max_lat - min_lat) * height
    return int(round(x)), int(round(y))


def scale_px(px: int, src_dim: int, dst_dim: int) -> int:
    if src_dim <= 0 or dst_dim <= 0:
        raise ValueError("dimensions must be positive")
    return int(round(px * dst_dim / src_dim))
