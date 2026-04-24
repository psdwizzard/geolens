from GeoLens.utils.coord_pixel import compute_bbox, latlon_to_px, scale_px


def test_latlon_center_maps_to_image_center():
    bbox = [-77.01, 38.99, -76.99, 39.01]
    assert latlon_to_px(39.0, -77.0, bbox, 512, 512) == (256, 256)


def test_scale_px_handles_integer_upscale():
    assert scale_px(128, 512, 2048) == 512


def test_compute_bbox_contains_center():
    bbox = compute_bbox(38.8977, -77.0365, 1.0)
    assert bbox[0] < -77.0365 < bbox[2]
    assert bbox[1] < 38.8977 < bbox[3]
