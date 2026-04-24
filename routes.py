from __future__ import annotations

import json
from pathlib import Path

from aiohttp import web

from .utils.env import get_env

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
WORKFLOW = ROOT / "workflows" / "geolens_demo.json"


def register_routes() -> None:
    try:
        from server import PromptServer
    except Exception:
        return

    routes = PromptServer.instance.routes

    @routes.get("/geolens")
    async def geolens_page(request):
        return web.FileResponse(WEB / "frontend.html")

    @routes.get("/geolens/app.js")
    async def geolens_app_js(request):
        return web.FileResponse(WEB / "frontend.js")

    @routes.get("/geolens/app.css")
    async def geolens_app_css(request):
        return web.FileResponse(WEB / "frontend.css")

    @routes.get("/geolens/api/workflow")
    async def geolens_workflow(request):
        return web.json_response(json.loads(WORKFLOW.read_text(encoding="utf-8")))

    @routes.get("/geolens/api/config")
    async def geolens_config(request):
        return web.json_response(
            {
                "providers": {
                    "mapbox": bool(get_env("MAPBOX_ACCESS_TOKEN")),
                    "sentinel2": bool(get_env("SH_CLIENT_ID") and get_env("SH_CLIENT_SECRET")),
                }
            }
        )
