# VoltQueue

This is a college project: EV battery classification and swap allocation over CSV files.

[![CI](https://github.com/sreecharan-desu/voltqueue/actions/workflows/ci.yml/badge.svg)](https://github.com/sreecharan-desu/voltqueue/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

VoltQueue classifies light-EV battery packs (safe / degraded / unsafe), scores each 0–100 for suitability, and assigns packs to vehicle requests under safety and priority constraints. It was built for the Siemens Energy / IMechE India 2026 challenge.

From `battery-allocation run --sample --skip-viz` on the bundled sample dataset (200 packs, 50 requests) — [raw output](benchmarks/results-2026-10-19/pipeline-run.txt):

| metric | proposed (priority + suitability) | baseline (highest SoC first) |
|---|---|---|
| vehicles served | 36 / 50 | 36 / 50 |
| high/critical-priority served | 73.1% | 69.2% |
| unsafe packs allocated | 0 | 0 |
| avg state of health of allocated packs | 90.4% | 80.5% |
| avg suitability score | 84.5 | 76.8 |

Live docs: https://siemens-battery-allocation.vercel.app/docs · Method: [docs/METHOD.md](docs/METHOD.md)

## Architecture

`data/` loads and validates the CSVs, `core/` classifies packs, scores them and allocates, `pipeline/` ties these together and writes exports, and `api/` and `cli/` are thin front ends over the pipeline. Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/METHOD.md](docs/METHOD.md).

Allocation fails closed: only a pack whose station status is explicitly `AVAILABLE` can be assigned. Blank, missing, charging, maintenance, unavailable, and unknown statuses stay unallocated.

## Local run

Python 3.11+ is enough. The sample pipeline, tests, and local API do **not** need production secrets, API keys, or hosted credentials.

```bash
git clone https://github.com/sreecharan-desu/voltqueue.git && cd voltqueue
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
battery-allocation run --sample --skip-viz
```

`--sample` reads the CSVs in `data/` when you are in a checkout, otherwise the copies packaged in the installed wheel.

Optional overrides (log level, bind address, CSV paths) are listed in [`.env.example`](.env.example). Copy that file to `.env` only if you want to change the defaults. Leave it unset for a normal local run.

```bash
battery-allocation run --sample          # same run, with charts in outputs/
battery-allocation serve                 # API on 127.0.0.1:8000, docs at /docs
```

```bash
curl -X POST localhost:8000/pipeline/run -H 'content-type: application/json' \
  -d '{"skip_visualizations": true}'
```

`POST /pipeline/run` only accepts `battery_csv` / `vehicle_csv` paths inside `data/` and `output_dir` inside `outputs/`; anything else returns 400. Endpoint reference: [docs/API.md](docs/API.md). Settings are read from `BATTERY_ALLOCATION_*` environment variables.

## Tests

```bash
ruff check src tests
mypy
pytest --cov=battery_allocation
```

Tests run offline against synthetic fixtures and the bundled sample CSVs. CI runs the same checks plus a pipeline smoke test on Python 3.11 and 3.12. Local load numbers: [benchmarks/README.md](benchmarks/README.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md), and [CHANGELOG.md](CHANGELOG.md).

## Deployment

Local Docker does not need secrets either:

```bash
docker build -t voltqueue .
docker run -p 8000:8000 voltqueue
```

The root `app.py` exposes the FastAPI app for hosts such as Vercel. Serverless filesystems are generally read-only, so prefer `skip_visualizations` there.

## License

[MIT](LICENSE)

Built by [SreeCharan Desu](https://www.sreecharandesu.in) · [more projects](https://www.sreecharandesu.in/work)
