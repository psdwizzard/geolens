from __future__ import annotations

import base64
import io
from copy import deepcopy

import numpy as np
from PIL import Image


class PinOverlayUINode:
    CATEGORY = "GeoLens"
    RETURN_TYPES = ()
    FUNCTION = "render"
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image_original": ("IMAGE",),
                "image_upscaled": ("IMAGE",),
                "meta": ("GEO_META",),
            }
        }

    def render(self, image_original, image_upscaled, meta):
        payload = {
            "original_png_b64": _tensor_to_png_b64(image_original),
            "upscaled_png_b64": _tensor_to_png_b64(image_upscaled),
            "meta": deepcopy(meta),
        }
        return {"ui": {"geolens": [payload]}}


def _tensor_to_png_b64(image) -> str:
    arr = image.detach().cpu().numpy() if hasattr(image, "detach") else np.asarray(image)
    if arr.ndim == 4:
        arr = arr[0]
    if arr.shape[-1] == 4:
        arr = arr[..., :3]
    arr = (np.clip(arr, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(arr, mode="RGB").save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")
