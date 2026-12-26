# API Reference

Base URL: `http://localhost:8000`

## `GET /`

Operator console (HTML). Use this path after a Vercel deploy. It is a page, not a JSON 404.

## `GET /station/snapshot`

Fleet and demand counts for the operator console, including classification totals, available packs, and request priorities.

## `GET /health`

Health check for load balancers and Docker.

**Response**
```json
{"status": "ok", "service": "battery-allocation"}
```

## `GET /classifications/summary`

Summary of battery classification counts from default dataset paths.

## `GET /requests/summary`

Summary of vehicle request counts by priority.

## `POST /pipeline/run`

Run full pipeline (classification, allocation, metrics, optional charts).

**Body**
```json
{
  "battery_csv": "data/Problem_1_Battery_Fleet_200_Packs.csv",
  "vehicle_csv": "data/Problem_1_Vehicle_Demand_50_Requests.csv",
  "output_dir": "outputs",
  "skip_visualizations": false,
  "twist": {
    "name": "onsite_twist",
    "min_soh_percent": 75,
    "max_temperature_c": 40
  }
}
```

All fields are optional; defaults resolve from config and project paths.

`battery_csv` and `vehicle_csv` accept the documented project-relative paths above, or filenames relative to `data/`. Resolved paths must stay inside `data/`; symlinks and paths that escape that directory return 400. `output_dir` accepts `outputs` or a path inside `outputs/`.

Each API run writes to its own folder, `<output_dir>/runs/<id>/`, so concurrent calls do not overwrite each other. Old folders are pruned past the newest 20. One pipeline runs at a time per instance; a caller that waits more than 20 seconds gets `503` with `Retry-After`.

**Response**
```json
{
  "success": true,
  "proposed_metrics": { ... },
  "baseline_metrics": { ... },
  "output_paths": ["outputs/runs/<id>/battery_classifications.csv", ...],
  "violations": [],
  "proposed_allocations": [{"request_id": "...", "battery_id": "...", "served": true, "reason": "..."}],
  "baseline_allocations": [{"request_id": "...", "battery_id": "...", "served": true, "reason": "..."}]
}
```

On Vercel, files listed in `output_paths` are written under `/tmp` because the Function filesystem is read-only. The JSON metrics and allocation rows are the durable result of the request.

## Start server

```bash
battery-allocation serve --host 0.0.0.0 --port 8000
```

## OpenAPI

Interactive docs: `http://localhost:8000/docs`

Operator console: `http://localhost:8000/`
