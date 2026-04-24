from __future__ import annotations

from copy import deepcopy

from ..utils.coord_pixel import latlon_to_px, scale_px


class MetadataPassThroughNode:
    CATEGORY = "GeoLens"
    RETURN_TYPES = ("IMAGE", "GEO_META")
    RETURN_NAMES = ("image", "meta",)
    FUNCTION = "recompute"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "meta_in": ("GEO_META",)}}

    def recompute(self, image, meta_in):
        _, height, width, _ = image.shape
        meta = deepcopy(meta_in)
        meta["final_width"] = int(width)
        meta["final_height"] = int(height)

        x, y = latlon_to_px(
            float(meta["lat"]),
            float(meta["lon"]),
            meta["bbox"],
            int(meta["original_width"]),
            int(meta["original_height"]),
        )
        meta["pin_px_original"] = [x, y]
        meta["pin_px_final"] = [
            scale_px(x, int(meta["original_width"]), int(width)),
            scale_px(y, int(meta["original_height"]), int(height)),
        ]
        return image, meta
