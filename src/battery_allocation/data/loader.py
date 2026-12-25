"""Load and validate battery fleet and vehicle demand datasets."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from pydantic import ValidationError

from battery_allocation.config.settings import get_settings
from battery_allocation.core.models import Battery, VehiclePriority, VehicleRequest
from battery_allocation.data.discovery import resolve_data_file
from battery_allocation.data.schemas import BatteryRow, VehicleRequestRow
from battery_allocation.data.spreadsheet import read_spreadsheet

logger = logging.getLogger(__name__)

BATTERY_COLUMNS = [
    "battery_id",
    "chemistry",
    "nominal_voltage_V",
    "rated_capacity_Ah",
    "state_of_charge_percent",
    "state_of_health_percent",
    "temperature_C",
    "internal_resistance_mOhm",
    "cycle_count",
    "age_years",
    "cell_voltage_imbalance_mV",
    "max_temperature_last_24h_C",
    "estimated_available_energy_kWh",
    "station_status",
]
# station_status may be blank or absent; those packs load and stay unallocated.
REQUIRED_BATTERY_COLUMNS = [c for c in BATTERY_COLUMNS if c != "station_status"]

VEHICLE_COLUMNS = [
    "request_id",
    "arrival_time",
    "vehicle_type",
    "required_range_km",
    "load_category",
    "priority",
    "minimum_acceptable_SOC_percent",
    "maximum_wait_time_min",
]


class DataLoadError(Exception):
    """Raised when dataset loading or validation fails."""


def _validate_columns(df: pd.DataFrame, required: list[str], path: Path) -> None:
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise DataLoadError(f"Missing columns in {path.name}: {missing}")


def _reject_duplicates(ids: list[str], column: str, path: Path) -> None:
    seen: set[str] = set()
    dupes_set: set[str] = set()
    for i in ids:
        if i in seen:
            dupes_set.add(i)
        seen.add(i)
    dupes = sorted(dupes_set)
    if dupes:
        raise DataLoadError(f"Duplicate {column} values in {path.name}: {dupes}")


def load_batteries(
    path: Path | None = None,
    *,
    use_sample: bool = False,
) -> list[Battery]:
    settings = get_settings()
    data_path = resolve_data_file(settings.project_root, "battery", path, use_sample=use_sample)

    df = read_spreadsheet(data_path)
    _validate_columns(df, REQUIRED_BATTERY_COLUMNS, data_path)
    if "station_status" not in df.columns:
        df = df.copy()
        df["station_status"] = ""

    batteries: list[Battery] = []
    for idx, row in df.iterrows():
        try:
            row_dict = {str(k): v for k, v in row.to_dict().items()}
            status = row_dict.get("station_status")
            try:
                missing_status = status is None or bool(pd.isna(status))
            except (TypeError, ValueError):
                missing_status = False
            if missing_status:
                row_dict["station_status"] = ""
            validated = BatteryRow(**row_dict)
        except ValidationError as exc:
            raise DataLoadError(f"Invalid battery row {idx} in {data_path.name}: {exc}") from exc

        batteries.append(
            Battery(
                battery_id=validated.battery_id,
                chemistry=validated.chemistry,
                nominal_voltage_v=validated.nominal_voltage_V,
                rated_capacity_ah=validated.rated_capacity_Ah,
                state_of_charge_percent=validated.state_of_charge_percent,
                state_of_health_percent=validated.state_of_health_percent,
                temperature_c=validated.temperature_C,
                internal_resistance_mohm=validated.internal_resistance_mOhm,
                cycle_count=validated.cycle_count,
                age_years=validated.age_years,
                cell_voltage_imbalance_mv=validated.cell_voltage_imbalance_mV,
                max_temperature_last_24h_c=validated.max_temperature_last_24h_C,
                estimated_available_energy_kwh=validated.estimated_available_energy_kWh,
                station_status=validated.station_status,
            )
        )

    _reject_duplicates([b.battery_id for b in batteries], "battery_id", data_path)
    logger.info("Loaded %d batteries from %s", len(batteries), data_path)
    return batteries


def load_vehicle_requests(
    path: Path | None = None,
    *,
    use_sample: bool = False,
) -> list[VehicleRequest]:
    settings = get_settings()
    data_path = resolve_data_file(settings.project_root, "vehicle", path, use_sample=use_sample)

    df = read_spreadsheet(data_path)
    _validate_columns(df, VEHICLE_COLUMNS, data_path)

    requests: list[VehicleRequest] = []
    for idx, row in df.iterrows():
        try:
            row_dict = {str(k): v for k, v in row.to_dict().items()}
            validated = VehicleRequestRow(**row_dict)
            priority = VehiclePriority(validated.priority)
        except (ValidationError, ValueError) as exc:
            raise DataLoadError(f"Invalid vehicle row {idx} in {data_path.name}: {exc}") from exc

        requests.append(
            VehicleRequest(
                request_id=validated.request_id,
                arrival_time=validated.parsed_arrival_time(),
                vehicle_type=validated.vehicle_type,
                required_range_km=validated.required_range_km,
                load_category=validated.load_category,
                priority=priority,
                minimum_acceptable_soc_percent=validated.minimum_acceptable_SOC_percent,
                maximum_wait_time_min=validated.maximum_wait_time_min,
            )
        )

    _reject_duplicates([r.request_id for r in requests], "request_id", data_path)
    logger.info("Loaded %d vehicle requests from %s", len(requests), data_path)
    return requests


def validate_data_files(battery_path: Path, vehicle_path: Path) -> dict[str, object]:
    """Load and validate files without running the full pipeline."""
    batteries = load_batteries(battery_path)
    requests = load_vehicle_requests(vehicle_path)
    return {
        "battery_file": str(battery_path),
        "vehicle_file": str(vehicle_path),
        "battery_count": len(batteries),
        "vehicle_count": len(requests),
        "valid": True,
    }
