"""Wheel packaging: sample files must be usable from an unrelated working directory."""

from __future__ import annotations

import os
import subprocess
import sys
import zipfile
from pathlib import Path

SAMPLE_FILES = (
    "Problem_1_Battery_Fleet_200_Packs.csv",
    "Problem_1_Vehicle_Demand_50_Requests.csv",
)


def test_built_wheel_contains_sample_and_config(project_root: Path, tmp_path: Path):
    subprocess.check_call(
        [sys.executable, "-m", "pip", "wheel", str(project_root), "-w", str(tmp_path), "--no-deps"],
        cwd=project_root,
    )
    wheels = list(tmp_path.glob("battery_allocation-*.whl"))
    assert wheels, "expected a built wheel"
    names = zipfile.ZipFile(wheels[0]).namelist()
    for filename in SAMPLE_FILES:
        assert any(name.endswith(f"battery_allocation/resources/{filename}") for name in names)
    assert any(name.endswith("battery_allocation/resources/config/thresholds.yaml") for name in names)
    assert any(name.endswith("battery_allocation/resources/config/default.yaml") for name in names)


def test_installed_wheel_sample_runs_from_unrelated_cwd(project_root: Path, tmp_path: Path):
    wheel_dir = tmp_path / "wheels"
    site_dir = tmp_path / "site"
    cwd = tmp_path / "cwd"
    out = tmp_path / "out"
    wheel_dir.mkdir()
    cwd.mkdir()
    subprocess.check_call(
        [sys.executable, "-m", "pip", "wheel", str(project_root), "-w", str(wheel_dir), "--no-deps"],
        cwd=project_root,
    )
    wheel = next(wheel_dir.glob("battery_allocation-*.whl"))
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "--target", str(site_dir), str(wheel), "--no-deps"],
    )

    env = os.environ.copy()
    env["PYTHONPATH"] = str(site_dir)
    probe = subprocess.check_output(
        [
            sys.executable,
            "-c",
            "import battery_allocation, pathlib; print(pathlib.Path(battery_allocation.__file__).resolve())",
        ],
        cwd=cwd,
        env=env,
        text=True,
    ).strip()
    assert str(site_dir) in probe

    result = subprocess.run(
        [sys.executable, "-m", "battery_allocation", "run", "--sample", "--skip-viz", "--json", "-o", str(out)],
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    assert '"vehicles_served": 36' in result.stdout
    assert '"unsafe_allocations": 0' in result.stdout
    assert (out / "metrics_report.json").is_file()
