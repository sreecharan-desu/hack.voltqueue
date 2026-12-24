# siemens-battery-allocation

[![ci](https://github.com/sreecharan-desu/siemens-battery-allocation/actions/workflows/ci.yml/badge.svg)](https://github.com/sreecharan-desu/siemens-battery-allocation/actions/workflows/ci.yml)

Classifies light-EV battery packs (safe / degraded / unsafe), scores each 0–100 for suitability, and assigns packs to vehicle requests under safety and priority constraints. I built this for the Siemens Energy / IMechE India 2026 challenge.

From `battery-allocation run --sample --skip-viz` on the official dataset (200 packs, 50 requests) — [raw output](benchmarks/results-2026-10-19/pipeline-run.txt):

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

## Setup

Requires Python 3.11+.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

```bash
battery-allocation run --sample          # run the pipeline on the bundled dataset
battery-allocation run --sample --skip-viz
# --sample reads repo data/ when present, otherwise the CSVs packaged in the installed wheel
battery-allocation serve                 # API on :8000, interactive docs at /docs
```

```bash
curl -X POST localhost:8000/pipeline/run -H 'content-type: application/json' \
  -d '{"skip_visualizations": true}'
```

`POST /pipeline/run` only accepts `battery_csv` / `vehicle_csv` paths inside `data/` and `output_dir` inside `outputs/`; anything else returns 400. Endpoint reference: [docs/API.md](docs/API.md). Settings are read from `BATTERY_ALLOCATION_*` environment variables (see `.env.example`).

## Tests

```bash
ruff check src tests
mypy
pytest --cov=battery_allocation
```

Tests run offline against the bundled CSVs. CI runs the same checks plus a pipeline smoke test on Python 3.11 and 3.12. Local load numbers: [benchmarks/README.md](benchmarks/README.md).

## Deployment

- Docker: `docker build -t battery-allocation . && docker run -p 8000:8000 battery-allocation`
- Vercel: the root `app.py` exposes the FastAPI app. Serverless filesystems are generally read-only, so prefer `skip_visualizations` there.

## License

MIT — see [LICENSE](LICENSE).

Built by [SreeCharan Desu](https://www.sreecharandesu.in) · [more projects](https://www.sreecharandesu.in/work)
