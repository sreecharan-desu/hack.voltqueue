# Changelog

All notable changes to this project are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- A blank CSV `station_status` is no longer rejected at ingest. Pandas reads the empty cell as NaN; the loader now keeps that pack and treats the status as empty, not `AVAILABLE`.
- Unavailable, blank, charging, maintenance, and unknown station statuses stay unallocated.
- `GET /` now serves the operator console instead of a JSON 404.
- Pipeline runs on Vercel write outputs under `/tmp` because the Function filesystem is read-only.
- README clone instructions now point at `hack.voltqueue`.
- README records the production Vercel URL, the current `/` 404 and `/docs` 200 status, and the authenticated preview URL.

### Added
- Operator console at `/` with station snapshot, sample allocation, and empty and error states.
- `GET /station/snapshot` for fleet and demand counts.
- `vercel.json`, a slim `requirements.txt`, and documented Vercel project settings.
- Open-source project files: contributing guide, security policy, code of conduct, and this changelog.
- README instructions for a local run that does not need production secrets.

## [1.2.1]

Current package version (`battery-allocation version`).

### Fixed
- Packs that are not explicitly `AVAILABLE` fail closed and are not allocated.
- `--sample` finds the bundled CSVs from a checkout or from the installed wheel.
- API file paths stay inside `data/` and `outputs/`.
- Duplicate battery or request IDs, malformed API paths, and the `exclude_degraded` twist are rejected or applied as documented.

## [1.0.0] - 2026-08-04

Initial public release of the Siemens IMechE battery allocation system.

### Added
- Battery classification (safe / degraded / unsafe), suitability scoring, and priority-aware allocation.
- Highest-SoC-first baseline comparison.
- CLI (`battery-allocation`), REST API, and Docker image.
- CI: ruff, mypy, and pytest with coverage at or above 80%.
- Config-driven thresholds and onsite twist support.

[Unreleased]: https://github.com/sreecharan-desu/hack.voltqueue/compare/v1.0.0...HEAD
[1.2.1]: https://github.com/sreecharan-desu/hack.voltqueue/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/sreecharan-desu/hack.voltqueue/releases/tag/v1.0.0
