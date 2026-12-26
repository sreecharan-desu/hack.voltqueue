"""REST API routes."""

from __future__ import annotations

import os
import threading
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from battery_allocation.config.settings import get_settings
from battery_allocation.core.classification import classify_fleet
from battery_allocation.core.twist import from_dict
from battery_allocation.data.loader import DataLoadError, load_batteries, load_vehicle_requests
from battery_allocation.pipeline.runner import run_pipeline

router = APIRouter()

# One pipeline at a time per instance: chart rendering uses matplotlib's global
# state, and the endpoint is public, so work is bounded rather than stacked.
_PIPELINE_SLOT = threading.Semaphore(1)
PIPELINE_WAIT_SECONDS = 20.0


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "battery-allocation"


class TwistRequest(BaseModel):
    name: str = "onsite_twist"
    exclude_degraded: bool = False
    min_soh_percent: float | None = None
    max_temperature_c: float | None = None
    priority_boost_critical: float = 0.0


class PipelineRequest(BaseModel):
    battery_csv: str | None = None
    vehicle_csv: str | None = None
    output_dir: str | None = None
    skip_visualizations: bool = False
    twist: TwistRequest | None = None


class AllocationRow(BaseModel):
    request_id: str
    battery_id: str | None = None
    served: bool
    reason: str = ""


class PipelineResponse(BaseModel):
    success: bool
    proposed_metrics: dict[str, Any]
    baseline_metrics: dict[str, Any]
    output_paths: list[str]
    violations: list[str] = Field(default_factory=list)
    proposed_allocations: list[AllocationRow] = Field(default_factory=list)
    baseline_allocations: list[AllocationRow] = Field(default_factory=list)


def _has_symlink_under(path: Path, allowed: Path) -> bool:
    """Return True if ``path`` or an ancestor down to ``allowed`` is a symlink."""
    allowed_abs = Path(os.path.abspath(allowed))
    current = Path(os.path.abspath(path))
    while True:
        try:
            if current.is_symlink():
                return True
        except OSError:
            return True
        if current == allowed_abs or current.parent == current:
            return False
        current = current.parent


def _confined(raw: str | None, project_root: Path, allowed_subdir: str, label: str) -> Path | None:
    """Resolve a client-supplied path and require it to stay inside ``allowed_subdir``.

    Documented API paths are relative to the project root (``data/...``, ``outputs``).
    Filenames relative to the allowed directory are also accepted. Symlinks are rejected.
    """
    if not raw:
        return None
    if "\x00" in raw:
        raise HTTPException(status_code=400, detail=f"{label} is not a valid path")

    allowed_dir = project_root / allowed_subdir
    allowed = allowed_dir.resolve()
    allowed_abs = Path(os.path.abspath(allowed_dir))
    path = Path(raw)
    # Documented paths are project-relative (`data/...`); filenames relative to the allowed dir also work.
    candidates = [path] if path.is_absolute() else [project_root / path, allowed_dir / path]

    for candidate in candidates:
        unresolved = Path(os.path.abspath(candidate))
        try:
            resolved = candidate.resolve()
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=f"{label} is not a valid path") from exc
        under_allowed = unresolved == allowed_abs or unresolved.is_relative_to(allowed_abs)
        if under_allowed:
            if _has_symlink_under(unresolved, allowed_dir) or not resolved.is_relative_to(allowed):
                raise HTTPException(status_code=400, detail=f"{label} must be inside {allowed_subdir}/")
            return resolved
        if resolved.is_relative_to(allowed) and not unresolved.is_symlink():
            return resolved

    raise HTTPException(status_code=400, detail=f"{label} must be inside {allowed_subdir}/")


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()


@router.post("/pipeline/run", response_model=PipelineResponse)
def run_pipeline_endpoint(body: PipelineRequest) -> PipelineResponse:
    root = get_settings().project_root
    battery_csv = _confined(body.battery_csv, root, "data", "battery_csv")
    vehicle_csv = _confined(body.vehicle_csv, root, "data", "vehicle_csv")
    output_dir = _confined(body.output_dir, root, "outputs", "output_dir")
    twist_ctx = from_dict(body.twist.model_dump()) if body.twist else None
    if not _PIPELINE_SLOT.acquire(timeout=PIPELINE_WAIT_SECONDS):
        raise HTTPException(
            status_code=503,
            detail="The pipeline is busy. Try again shortly.",
            headers={"Retry-After": "5"},
        )
    try:
        result = run_pipeline(
            battery_csv=battery_csv,
            vehicle_csv=vehicle_csv,
            output_dir=output_dir,
            twist=twist_ctx,
            skip_visualizations=body.skip_visualizations,
            run_id=uuid.uuid4().hex,
        )
    except (DataLoadError, FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail="The allocation run could not write its output files.",
        ) from exc
    finally:
        _PIPELINE_SLOT.release()

    return PipelineResponse(
        success=True,
        proposed_metrics=result.proposed_metrics,
        baseline_metrics=result.baseline_metrics,
        output_paths=result.output_paths,
        violations=result.violations_proposed + result.violations_baseline,
        proposed_allocations=[
            AllocationRow(
                request_id=row.request_id,
                battery_id=row.battery_id,
                served=row.served,
                reason=row.reason,
            )
            for row in result.proposed_allocations
        ],
        baseline_allocations=[
            AllocationRow(
                request_id=row.request_id,
                battery_id=row.battery_id,
                served=row.served,
                reason=row.reason,
            )
            for row in result.baseline_allocations
        ],
    )


@router.get("/station/snapshot")
def station_snapshot() -> dict[str, Any]:
    """Fleet and demand counts for the operator console."""
    try:
        batteries = load_batteries()
        requests = load_vehicle_requests()
    except DataLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    classifications = classify_fleet(batteries)
    by_category: dict[str, int] = {}
    for cls in classifications.values():
        by_category[cls.category.value] = by_category.get(cls.category.value, 0) + 1

    by_priority: dict[str, int] = {}
    for req in requests:
        by_priority[req.priority.value] = by_priority.get(req.priority.value, 0) + 1

    available = sum(1 for battery in batteries if battery.is_station_available)
    return {
        "total_batteries": len(batteries),
        "available_batteries": available,
        "total_requests": len(requests),
        "by_category": by_category,
        "by_priority": by_priority,
        "classification": "rule-based",
        "model_artifact": None,
    }


@router.get("/classifications/summary")
def classifications_summary() -> dict[str, Any]:
    try:
        batteries = load_batteries()
    except DataLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    classifications = classify_fleet(batteries)
    summary: dict[str, int] = {}
    for cls in classifications.values():
        summary[cls.category.value] = summary.get(cls.category.value, 0) + 1

    return {
        "total_batteries": len(batteries),
        "by_category": summary,
    }


@router.get("/requests/summary")
def requests_summary() -> dict[str, Any]:
    try:
        requests = load_vehicle_requests()
    except DataLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    by_priority: dict[str, int] = {}
    for req in requests:
        by_priority[req.priority.value] = by_priority.get(req.priority.value, 0) + 1

    return {
        "total_requests": len(requests),
        "by_priority": by_priority,
    }
