# VoltQueue

VoltQueue reads battery and vehicle CSV files, classifies each pack, and assigns packs to swap requests. Only a pack whose station status is `AVAILABLE` can be assigned. Classification is rule-based; this repository does not ship a trained model file. This is a college project.

The operator console is served at `/`. Interactive API docs are at `/docs`.

## Live URLs

Production: [https://siemens-battery-allocation.vercel.app](https://siemens-battery-allocation.vercel.app)

Until [pull request 17](https://github.com/sreecharan-desu/hack.voltqueue/pull/17) is merged, production still serves the previous revision:

- [https://siemens-battery-allocation.vercel.app/](https://siemens-battery-allocation.vercel.app/) returns `404` with `{"detail":"Not Found"}`.
- [https://siemens-battery-allocation.vercel.app/docs](https://siemens-battery-allocation.vercel.app/docs) returns `200` and the Swagger UI.

The GitHub homepage currently points at `https://siemens-battery-allocation.vercel.app/docs`, which matches that production status. After this change is deployed, `/` serves the operator console.

The preview for this change deployed successfully and is behind Vercel Authentication: [https://siemens-battery-allocation-git-e85bda-sreecharan-desus-projects.vercel.app](https://siemens-battery-allocation-git-e85bda-sreecharan-desus-projects.vercel.app).

Method: [docs/METHOD.md](docs/METHOD.md)

## Run locally

Needs Python 3.11 or newer. The sample run does not need secrets.

```bash
git clone https://github.com/sreecharan-desu/hack.voltqueue.git
cd hack.voltqueue
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
battery-allocation run --sample --skip-viz
```

With charts, or as a local API:

```bash
battery-allocation run --sample
battery-allocation serve
```

The API listens on `127.0.0.1:8000`. Open `http://127.0.0.1:8000/` for the operator console.

You can also install runtime packages only:

```bash
pip install -r requirements.txt
PYTHONPATH=src uvicorn app:app --host 127.0.0.1 --port 8000
```

## Deploy on Vercel

Production is [https://siemens-battery-allocation.vercel.app](https://siemens-battery-allocation.vercel.app). See [Live URLs](#live-urls) for the current `/` and `/docs` status.

Vercel detects the FastAPI app from `app.py` (`app = create_app()`). `vercel.json` sets the function duration and excludes tests, docs, and other files the runtime does not read. There is no separate frontend build.

Use these project settings:

| Setting | Value |
| --- | --- |
| Framework Preset | FastAPI |
| Root Directory | `.` (repository root) |
| Build Command | leave empty |
| Output Directory | leave empty |
| Install Command | leave empty (Vercel installs `requirements.txt`) |
| Python version | 3.12 (`.python-version`) |

Environment variables: none are required for the sample station. Do not add secrets for this deploy.

Optional overrides, using the same names as local runs:

| Variable | Purpose |
| --- | --- |
| `BATTERY_ALLOCATION_LOG_LEVEL` | Log level. Default `INFO`. |
| `BATTERY_ALLOCATION_BATTERY_CSV` | Alternate battery CSV path inside the deployment. |
| `BATTERY_ALLOCATION_VEHICLE_CSV` | Alternate vehicle CSV path inside the deployment. |
| `BATTERY_ALLOCATION_OUTPUT_DIR` | Writable output directory. On Vercel the default is `/tmp/voltqueue-outputs`. |
| `BATTERY_ALLOCATION_CONFIG_DIR` | Alternate directory for `thresholds.yaml` and `default.yaml`. |
| `BATTERY_ALLOCATION_MPL_CONFIG_DIR` | Matplotlib cache directory. On Vercel the default is `/tmp/matplotlib`. |

Vercel sets `VERCEL=1` automatically. The application directory on a Function is read-only, so pipeline CSV and chart files are written under `/tmp`.

### Size limits

Python Functions have a 500 MB uncompressed bundle limit. This project has no model artifact. Sample CSVs are under 20 KB. Runtime dependencies (FastAPI, pandas, NumPy, Matplotlib) fit the standard Python limit. If a future model file exceeds that limit, keep serving the rule-based classifier and document the omitted artifact rather than shipping a file the Function cannot load.

## Layout

```
app.py         Vercel and ASGI entrypoint
src/           loader, classifier, allocator, API, operator console, and CLI
data/          sample CSV files
tests/         offline tests
docs/          method and API notes
outputs/       charts from a local run
vercel.json    Vercel Function settings
```

## Test

```bash
ruff check src tests app.py
mypy
pytest
```

## License

[MIT](LICENSE)
