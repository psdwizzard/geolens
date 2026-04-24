# GeoLens

GeoLens is a ComfyUI custom-node pack and lightweight web demo for address-based satellite image enhancement. It geocodes an address, pulls a satellite tile, sends it through a SeedVR2 upscale workflow, and renders a before/after swipe comparison with a coordinate-accurate pin overlay.

The goal is a simple interview/demo flow:

```text
address -> satellite image -> SeedVR2 upscale -> aligned comparison + metadata
```

## Demo Video

[![GeoLens demo video](https://img.youtube.com/vi/rEqJcRlhCIc/maxresdefault.jpg)](https://youtu.be/rEqJcRlhCIc)

Watch the demo: https://youtu.be/rEqJcRlhCIc

## Features

- Address or latitude/longitude input.
- Nominatim geocoding with local 24-hour cache.
- Mapbox Satellite static imagery for demo-quality source images.
- Sentinel-2 fallback support through Sentinel Hub credentials.
- Metadata-carrying `GEO_META` pipeline type.
- Pin coordinate recomputation after upscaling.
- ComfyUI output node with swipe comparison.
- Standalone frontend at `/geolens`.
- Download buttons for original PNG, upscaled PNG, and metadata JSON.
- Mouse wheel zoom and drag-to-compare result viewer.

## Requirements

- ComfyUI running on Python 3.11+.
- SeedVR2 nodes installed and working in ComfyUI.
- Mapbox access token for the best demo imagery.
- Optional Sentinel Hub credentials for Sentinel-2 fallback.

Python package requirements are listed in `requirements.txt`.

## Install

Place this folder inside ComfyUI `custom_nodes`:

```text
ComfyUI/custom_nodes/GeoLens
```

Install dependencies from the GeoLens folder:

```powershell
pip install -r requirements.txt
```

Restart ComfyUI after installing or updating the node pack.

## Credentials

Create a local `.env` file in the GeoLens folder:

```env
MAPBOX_ACCESS_TOKEN=your-mapbox-access-token

# Optional Sentinel-2 fallback.
SH_CLIENT_ID=your-sentinel-hub-client-id
SH_CLIENT_SECRET=your-sentinel-hub-client-secret
```

`.env` is ignored by git. Use `.env.example` as a template.

Provider behavior:

- `mapbox`: Uses Mapbox Satellite Static Images.
- `sentinel2`: Uses Sentinel Hub Process API.
- `auto`: Uses Mapbox first if `MAPBOX_ACCESS_TOKEN` exists, then falls back to other configured providers.
- `planet` and `blacksky`: Stubbed for future integration.

## Standalone Demo

Start ComfyUI, then open:

```text
http://127.0.0.1:8188/geolens
```

If ComfyUI is exposed on your LAN, replace the host:

```text
http://<comfy-host>:8188/geolens
```

The frontend queues `workflows/geolens_demo.json` through ComfyUI's `/prompt` API, polls `/history`, then renders the GeoLens comparison when the workflow finishes.

Recommended demo settings:

- `Provider`: `Mapbox`
- `Tile Size`: `1024`
- `Area Width`: `0.2-0.5 km`

Smaller `Area Width` means a tighter, more zoomed-in scene. It maps to the GIS bounding-box width used for the imagery request.

## ComfyUI Nodes

- `GeoLens Input`: Builds an address or coordinate query.
- `GeoLens Geocode`: Resolves addresses through Nominatim.
- `GeoLens Satellite Fetch`: Fetches a 512-2048 px satellite tile and emits `IMAGE + GEO_META`.
- `GeoLens Metadata Pass Through`: Preserves image data and recomputes final pin coordinates after upscale.
- `GeoLens Pin Overlay UI`: Output node that renders a swipe comparison in ComfyUI.

## Demo Workflow

The included workflow is:

```text
workflows/geolens_demo.json
```

It is wired for the SeedVR2 setup from `SeedVR2_Demo_API.json`:

- `SeedVR2VideoUpscaler`
- `seedvr2_ema_7b_fp16.safetensors`
- `ema_vae_fp16.safetensors`
- `3x` target resolution
- LAB color correction

The satellite image feeds directly into the SeedVR2 image input. The output is saved with prefix `GeoLens\SeedVR2_3x` and rendered in the GeoLens UI.

## Notes On Image Quality

Mapbox is recommended for the interview/demo frontend because it behaves like a normal map imagery service: enter an address, get an image back immediately.

Sentinel-2 is useful as a free satellite fallback, but it is much lower resolution for building-scale demos. Increasing `tile_size` creates a larger raster, but it does not create more true source detail. For tighter detail, reduce `Area Width`.

## Troubleshooting

- If `/geolens` does not load, restart ComfyUI so `routes.py` is registered.
- If the Run button appears inert, hard refresh the browser with `Ctrl+F5`.
- If Mapbox fails, confirm `MAPBOX_ACCESS_TOKEN` exists in `GeoLens/.env`.
- If geocoding fails with a proxy error, GeoLens bypasses inherited proxy env vars, but a system firewall or network proxy may still block public API calls.
- If the workflow completes without a GeoLens result, open the ComfyUI console and check which SeedVR2 or GeoLens node failed.

## Project Layout

```text
GeoLens/
  __init__.py
  routes.py
  nodes/
  providers/
  utils/
  web/
  workflows/
  tests/
```

## Status

This is a demo-oriented prototype. Mapbox and Sentinel-2 are implemented. Planet Labs and BlackSky are placeholders for future key-gated provider integrations.
