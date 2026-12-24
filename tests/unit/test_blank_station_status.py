"""Regression tests for blank CSV station_status ingest."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from battery_allocation.core.allocation import (
    allocate_highest_soc_first,
    allocate_priority_suitability,
)
from battery_allocation.core.classification import classify_battery, classify_fleet
from battery_allocation.core.models import BatteryCategory, VehiclePriority, VehicleRequest
from battery_allocation.data.loader import load_batteries

BATTERY_HEADER = (
    "battery_id,chemistry,nominal_voltage_V,rated_capacity_Ah,state_of_charge_percent,"
    "state_of_health_percent,temperature_C,internal_resistance_mOhm,cycle_count,age_years,"
    "cell_voltage_imbalance_mV,max_temperature_last_24h_C,estimated_available_energy_kWh,"
    "station_status"
)

SAFE_ROW = "BAT-SYN-{idx:03d},LFP,48,40,80.0,85.0,30.0,50.0,500,2.0,30.0,35.0,1.2,{status}"


def _write_battery_csv(path: Path, statuses: list[str]) -> Path:
    lines = [BATTERY_HEADER]
    for idx, status in enumerate(statuses, start=1):
        lines.append(SAFE_ROW.format(idx=idx, status=status))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _sample_request() -> VehicleRequest:
    return VehicleRequest(
        request_id="REQ-SYN-001",
        arrival_time=datetime(2026, 7, 1, 8, 0, 0),
        vehicle_type="Personal Commuter",
        required_range_km=30.0,
        load_category="Light",
        priority=VehiclePriority.HIGH,
        minimum_acceptable_soc_percent=30.0,
        maximum_wait_time_min=10,
    )


def test_blank_csv_station_status_loads_without_crash(tmp_path: Path) -> None:
    path = _write_battery_csv(tmp_path / "blank_status.csv", [""])
    batteries = load_batteries(path)
    assert len(batteries) == 1
    battery = batteries[0]
    assert battery.station_status == ""
    assert battery.is_station_available is False
    classification = classify_battery(battery)
    assert classification.category == BatteryCategory.UNSAFE_QUARANTINE


def test_missing_and_unavailable_csv_statuses_stay_unallocated(tmp_path: Path) -> None:
    statuses = ["", "   ", "CHARGING", "MAINTENANCE", "UNKNOWN", "UNAVAILABLE", "AVAILABLE"]
    path = _write_battery_csv(tmp_path / "mixed_status.csv", statuses)
    batteries = load_batteries(path)
    by_status = {b.station_status: b for b in batteries}

    assert by_status[""].is_station_available is False
    request = _sample_request()
    classifications = classify_fleet(batteries)

    for fn in (allocate_priority_suitability, allocate_highest_soc_first):
        allocations = fn(batteries, [request], classifications)
        assert allocations[0].served is True
        allocated_id = allocations[0].battery_id
        assert allocated_id is not None
        allocated = next(b for b in batteries if b.battery_id == allocated_id)
        assert allocated.station_status == "AVAILABLE"
        unavailable_ids = {b.battery_id for b in batteries if not b.is_station_available}
        assert allocated_id not in unavailable_ids


def test_only_blank_status_pack_is_not_allocated(tmp_path: Path) -> None:
    path = _write_battery_csv(tmp_path / "only_blank.csv", [""])
    batteries = load_batteries(path)
    request = _sample_request()
    for fn in (allocate_priority_suitability, allocate_highest_soc_first):
        allocations = fn(batteries, [request])
        assert allocations[0].served is False
        assert allocations[0].battery_id is None


def test_missing_station_status_column_loads_unallocated(tmp_path: Path) -> None:
    header = ",".join(BATTERY_HEADER.split(",")[:-1])
    row = SAFE_ROW.format(idx=1, status="AVAILABLE").rsplit(",", 1)[0]
    path = tmp_path / "missing_status_column.csv"
    path.write_text(f"{header}\n{row}\n", encoding="utf-8")
    batteries = load_batteries(path)
    assert len(batteries) == 1
    assert batteries[0].station_status == ""
    assert batteries[0].is_station_available is False
    allocations = allocate_priority_suitability(batteries, [_sample_request()])
    assert allocations[0].served is False
    assert allocations[0].battery_id is None
