"""Operator console, snapshot, and serverless write paths."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from fastapi.testclient import TestClient

from battery_allocation.api.app import create_app
from battery_allocation.config.settings import get_settings
from battery_allocation.pipeline.runner import run_pipeline


def test_asgi_entrypoint_exports_app():
    import importlib.util

    path = Path(__file__).resolve().parents[2] / "app.py"
    spec = importlib.util.spec_from_file_location("voltqueue_asgi", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.app.title == "VoltQueue"


def test_root_serves_operator_console():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "VoltQueue" in response.text
    assert "Run sample allocation" in response.text
    assert '{"detail":"Not Found"}' not in response.text


def test_static_assets_and_favicon():
    client = TestClient(create_app())
    css = client.get("/static/app.css")
    js = client.get("/static/app.js")
    icon = client.get("/favicon.ico")
    assert css.status_code == 200
    assert js.status_code == 200
    assert icon.status_code == 200
    assert "Run sample allocation" in client.get("/").text


def test_station_snapshot():
    client = TestClient(create_app())
    response = client.get("/station/snapshot")
    assert response.status_code == 200
    body = response.json()
    assert body["total_batteries"] == 200
    assert body["total_requests"] == 50
    assert body["classification"] == "rule-based"
    assert body["model_artifact"] is None
    assert body["available_batteries"] <= 200


def test_pipeline_response_includes_allocations():
    client = TestClient(create_app())
    response = client.post("/pipeline/run", json={"skip_visualizations": True})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert len(body["proposed_allocations"]) == 50
    assert body["proposed_metrics"]["vehicles_served"] == 36


def test_pipeline_writes_to_tmp_when_output_dir_is_read_only(tmp_path: Path):
    blocked = tmp_path / "blocked"
    blocked.mkdir()
    blocked.chmod(stat.S_IREAD | stat.S_IEXEC)
    try:
        settings = get_settings()
        result = run_pipeline(
            battery_csv=settings.resolved_battery_csv(),
            vehicle_csv=settings.resolved_vehicle_csv(),
            output_dir=blocked,
            skip_visualizations=True,
        )
    finally:
        blocked.chmod(stat.S_IRWXU)
    assert result.proposed_metrics["vehicles_served"] == 36
    assert result.output_paths
    assert all(Path(path).is_file() for path in result.output_paths)
    assert all(str(path).startswith("/tmp/") for path in result.output_paths)


def test_serverless_default_output_dir(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("VERCEL", "1")
    try:
        settings = get_settings()
        assert settings.resolved_output_dir() == Path("/tmp/voltqueue-outputs")
        assert settings.resolved_mpl_config_dir() == Path("/tmp/matplotlib")
    finally:
        get_settings.cache_clear()
        os.environ.pop("VERCEL", None)
        get_settings.cache_clear()
