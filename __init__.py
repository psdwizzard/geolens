from .nodes import (
    GeoInputNode,
    GeocodeNode,
    MetadataPassThroughNode,
    PinOverlayUINode,
    SatelliteFetchNode,
)
from .routes import register_routes

NODE_CLASS_MAPPINGS = {
    "GeoLensGeoInput": GeoInputNode,
    "GeoLensGeocode": GeocodeNode,
    "GeoLensSatelliteFetch": SatelliteFetchNode,
    "GeoLensMetadataPassThrough": MetadataPassThroughNode,
    "GeoLensPinOverlayUI": PinOverlayUINode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "GeoLensGeoInput": "GeoLens Input",
    "GeoLensGeocode": "GeoLens Geocode",
    "GeoLensSatelliteFetch": "GeoLens Satellite Fetch",
    "GeoLensMetadataPassThrough": "GeoLens Metadata Pass Through",
    "GeoLensPinOverlayUI": "GeoLens Pin Overlay UI",
}

WEB_DIRECTORY = "./web"
register_routes()

__all__ = [
    "NODE_CLASS_MAPPINGS",
    "NODE_DISPLAY_NAME_MAPPINGS",
    "WEB_DIRECTORY",
]
