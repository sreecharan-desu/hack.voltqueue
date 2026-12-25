"""FastAPI application factory."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from battery_allocation.api.routes import router

WEB_DIR = Path(__file__).resolve().parent / "web"


def create_app() -> FastAPI:
    app = FastAPI(
        title="VoltQueue",
        description=(
            "Classify light-EV battery packs and assign available packs to swap requests. "
            "Critical and high-priority vehicles are considered first."
        ),
        version="1.2.1",
    )
    app.include_router(router)

    if WEB_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def operator_console() -> Response:
        index = WEB_DIR / "index.html"
        if not index.is_file():
            return HTMLResponse(
                "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
                "<title>VoltQueue</title></head><body>"
                "<h1>VoltQueue</h1>"
                "<p>The operator console is unavailable. Open <a href='/docs'>API docs</a> "
                "or <a href='/health'>health</a>.</p>"
                "</body></html>",
                status_code=200,
            )
        return FileResponse(index, media_type="text/html; charset=utf-8")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> Response:
        icon = WEB_DIR / "favicon.svg"
        if icon.is_file():
            return FileResponse(icon, media_type="image/svg+xml")
        return Response(status_code=204)

    return app

