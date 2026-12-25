# Contributing to VoltQueue

Thanks for helping make VoltQueue better.

## Reporting bugs and ideas

Open an issue with the bug or feature template. For bugs, include your OS, Python version, the VoltQueue version (`battery-allocation version`), the command you ran, and what you expected to happen.

Please do not attach production fleet data. Reproduce with a small synthetic CSV, or with `battery-allocation run --sample`.

## Development setup

Needs Python 3.11 or later. No API keys or production secrets are required.

```bash
git clone https://github.com/sreecharan-desu/hack.voltqueue.git && cd hack.voltqueue
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

On Windows, activate with `.venv\Scripts\activate`.

## Testing

Run the same checks as CI:

```bash
ruff check src tests
mypy
pytest --cov=battery_allocation
battery-allocation run --sample --skip-viz
```

Coverage must stay at or above 80%. New loader or allocation cases should use synthetic CSVs written in the test (see `tests/unit/test_blank_station_status.py`). Do not add real customer or station exports.

## Pull requests

- Keep changes focused, and describe what you changed and how you tested it.
- Follow the existing style: typed Python, ruff, and mypy.
- Everything must run locally with the sample CSVs and the commands above.
- Only add data you created yourself or that is already in this repo as sample fixtures.
- Update `CHANGELOG.md` under Unreleased if the change is visible to users.
- Make sure `ruff check src tests`, `mypy`, `pytest --cov=battery_allocation`, and `battery-allocation run --sample --skip-viz` succeed.

By contributing, you agree that your contributions are licensed under the MIT License.
