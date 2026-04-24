from __future__ import annotations


class GeoInputNode:
    CATEGORY = "GeoLens"
    RETURN_TYPES = ("GEO_QUERY",)
    RETURN_NAMES = ("query",)
    FUNCTION = "build_query"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "mode": (["address", "coords"],),
                "address": (
                    "STRING",
                    {
                        "default": "1600 Pennsylvania Ave NW, Washington, DC",
                        "multiline": False,
                    },
                ),
                "latitude": (
                    "FLOAT",
                    {"default": 38.8977, "min": -90, "max": 90, "step": 0.0001},
                ),
                "longitude": (
                    "FLOAT",
                    {"default": -77.0365, "min": -180, "max": 180, "step": 0.0001},
                ),
                "bbox_km": (
                    "FLOAT",
                    {"default": 1.0, "min": 0.1, "max": 10.0, "step": 0.1},
                ),
            }
        }

    def build_query(
        self,
        mode: str,
        address: str,
        latitude: float,
        longitude: float,
        bbox_km: float,
    ):
        if mode not in {"address", "coords"}:
            raise ValueError(f"unsupported GeoLens input mode: {mode}")
        if bbox_km <= 0:
            raise ValueError("bbox_km must be positive")

        if mode == "address":
            clean_address = address.strip()
            if not clean_address:
                raise ValueError("GeoLens address mode requires a non-empty address")
            return (
                {
                    "mode": "address",
                    "address": clean_address,
                    "lat": None,
                    "lon": None,
                    "bbox_km": float(bbox_km),
                },
            )

        if not -90 <= latitude <= 90:
            raise ValueError(f"latitude out of range: {latitude}")
        if not -180 <= longitude <= 180:
            raise ValueError(f"longitude out of range: {longitude}")
        return (
            {
                "mode": "coords",
                "address": "",
                "lat": float(latitude),
                "lon": float(longitude),
                "bbox_km": float(bbox_km),
            },
        )
