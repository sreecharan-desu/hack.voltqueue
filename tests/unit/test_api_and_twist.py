"""Tests for twist handler and API error paths."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from battery_allocation.api import routes
from battery_allocation.api.app import create_app
from battery_allocation.core.models import Battery
from battery_allocation.core.twist import TwistContext, apply_twist_filters, from_dict


def test_from_dict_parses_optional_fields():
    ctx = from_dict({"name": "heat_wave", "min_soh_percent": 75, "max_temperature_c": 40})
    assert ctx.name == "heat_wave"
    assert ctx.min_soh_percent == 75.0
    assert ctx.max_temperature_c == 40.0


def test_apply_twist_filters(sample_battery: Battery):
    twist = TwistContext(name="filter", min_soh_percent=80.0)
    batteries = [
        sample_battery,
        Battery(**{**sample_battery.__dict__, "battery_id": "BAT-LOW", "state_of_health_percent": 70.0}),
    ]
    filtered, _ = apply_twist_filters(twist, batteries, [])
    assert len(filtered) == 1
    assert filtered[0].battery_id == "BAT-TEST"


def test_pipeline_run_api_with_skip_viz():
    client = TestClient(create_app())
    response = client.post("/pipeline/run", json={"skip_visualizations": True})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["violations"] == []


def test_pipeline_run_api_missing_csv():
    client = TestClient(create_app())
    response = client.post("/pipeline/run", json={"battery_csv": "data/does_not_exist.csv"})
    assert response.status_code == 400


def test_pipeline_run_api_accepts_documented_data_paths():
    client = TestClient(create_app())
    response = client.post(
        "/pipeline/run",
        json={
            "battery_csv": "data/Problem_1_Battery_Fleet_200_Packs.csv",
            "vehicle_csv": "data/Problem_1_Vehicle_Demand_50_Requests.csv",
            "output_dir": "outputs",
            "skip_visualizations": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["violations"] == []
    assert body["proposed_metrics"]["vehicles_served"] == 36
    assert body["proposed_metrics"]["unsafe_allocations"] == 0
    assert all(not path.startswith("outputs/outputs/") for path in body["output_paths"])


def test_pipeline_run_api_accepts_filenames_relative_to_data():
    client = TestClient(create_app())
    response = client.post(
        "/pipeline/run",
        json={
            "battery_csv": "Problem_1_Battery_Fleet_200_Packs.csv",
            "vehicle_csv": "Problem_1_Vehicle_Demand_50_Requests.csv",
            "skip_visualizations": True,
        },
    )
    assert response.status_code == 200


def test_pipeline_run_api_rejects_symlink_escape(project_root, tmp_path):
    target = tmp_path / "outside.csv"
    target.write_text("battery_id\nBAT-1\n", encoding="utf-8")
    link = project_root / "data" / "_symlink_escape_regression.csv"
    try:
        if link.exists() or link.is_symlink():
            link.unlink()
        link.symlink_to(target)
        client = TestClient(create_app())
        response = client.post(
            "/pipeline/run",
            json={"battery_csv": "data/_symlink_escape_regression.csv", "skip_visualizations": True},
        )
        assert response.status_code == 400
        assert "must be inside" in response.json()["detail"]
    finally:
        if link.exists() or link.is_symlink():
            link.unlink()


@pytest.mark.parametrize(
    "payload",
    [
        {"battery_csv": "/etc/hostname"},
        {"vehicle_csv": "../pyproject.toml"},
        {"output_dir": "/tmp/battery-allocation-escape"},
        {"output_dir": "../data"},
    ],
)
def test_pipeline_run_api_rejects_paths_outside_project(payload):
    client = TestClient(create_app())
    response = client.post("/pipeline/run", json=payload)
    assert response.status_code == 400
    assert "must be inside" in response.json()["detail"]


def test_summary_endpoints_and_health():
    client = TestClient(create_app())
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/classifications/summary").json()["total_batteries"] == 200
    assert client.get("/requests/summary").json()["total_requests"] == 50


def test_setup_logging():
    from battery_allocation.utils.logging import setup_logging

    setup_logging("DEBUG", "json")
    setup_logging("INFO", "text")


def test_exclude_degraded_twist_drops_degraded_batteries(sample_battery: Battery):
    degraded = Battery(**{**sample_battery.__dict__, "battery_id": "BAT-DEG", "state_of_health_percent": 65.0})
    # SOH 65 is above the unsafe floor (60) but below the degraded threshold (70).
    filtered, _ = apply_twist_filters(TwistContext(exclude_degraded=True), [sample_battery, degraded], [])
    assert [b.battery_id for b in filtered] == ["BAT-TEST"]


def test_pipeline_run_api_rejects_null_byte_path():
    client = TestClient(create_app())
    response = client.post("/pipeline/run", json={"battery_csv": "data/a\u0000b.csv"})
    assert response.status_code == 400


def test_loader_rejects_duplicate_ids(tmp_path, project_root):
    import pandas as pd

    from battery_allocation.data.loader import DataLoadError, load_batteries

    df = pd.read_csv(project_root / "data" / "Problem_1_Battery_Fleet_200_Packs.csv").head(3)
    df.loc[1, "battery_id"] = df.loc[0, "battery_id"]
    path = tmp_path / "dup_battery.csv"
    df.to_csv(path, index=False)
    with pytest.raises(DataLoadError, match="Duplicate battery_id"):
        load_batteries(path)


def test_concurrent_api_runs_write_to_separate_directories():
    client = TestClient(create_app())
    payload = {"skip_visualizations": True}
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(lambda _: client.post("/pipeline/run", json=payload), range(4)))

    assert [r.status_code for r in responses] == [200] * 4
    folders = {str(Path(r.json()["output_paths"][0]).parent) for r in responses}
    assert len(folders) == 4


def test_pipeline_run_api_reports_busy_instead_of_stacking(monkeypatch):
    monkeypatch.setattr(routes, "PIPELINE_WAIT_SECONDS", 0.01)
    assert routes._PIPELINE_SLOT.acquire(blocking=False)
    try:
        response = TestClient(create_app()).post("/pipeline/run", json={})
    finally:
        routes._PIPELINE_SLOT.release()
    assert response.status_code == 503
