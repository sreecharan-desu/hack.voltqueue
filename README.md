# VoltQueue

VoltQueue reads battery and vehicle CSV files, classifies each pack, and assigns packs to swap requests. Only a pack whose station status is `AVAILABLE` can be assigned. This is a college project.

Method: [docs/METHOD.md](docs/METHOD.md)

## Run

Needs Python 3.11 or newer. The sample run does not need secrets.

```bash
git clone https://github.com/sreecharan-desu/voltqueue.git
cd voltqueue
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
battery-allocation run --sample --skip-viz
```

With charts, or as a local API:

```bash
battery-allocation run --sample
battery-allocation serve
```

The API listens on `127.0.0.1:8000`. Docs are at `/docs`.

## Layout

```
src/       loader, classifier, allocator, API, and CLI
data/      sample CSV files
tests/     offline tests
docs/      method and API notes
outputs/   charts from a local run
```

## Test

```bash
ruff check src tests
mypy
pytest
```

## License

[MIT](LICENSE)
