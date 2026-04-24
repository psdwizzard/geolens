import numpy as np

from GeoLens.nodes.metadata_passthrough import MetadataPassThroughNode


def test_metadata_passthrough_recomputes_pin_for_4x_upscale():
    image = np.zeros((1, 2048, 2048, 3), dtype=np.float32)
    meta = {
        "request": {"mode": "coords", "address": "", "bbox_km": 1.0},
        "lat": 39.0,
        "lon": -77.0,
        "formatted_address": None,
        "bbox": [-77.01, 38.99, -76.99, 39.01],
        "provider": "sentinel2",
        "capture_date": "2026-04-24T00:00:00Z",
        "cloud_cover_pct": None,
        "original_width": 512,
        "original_height": 512,
        "final_width": 512,
        "final_height": 512,
        "pin_px_original": [0, 0],
        "pin_px_final": [0, 0],
    }

    _, updated = MetadataPassThroughNode().recompute(image, meta)

    assert updated["pin_px_original"] == [256, 256]
    assert updated["pin_px_final"] == [1024, 1024]
