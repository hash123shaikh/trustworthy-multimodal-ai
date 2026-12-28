# App: show finished runs

Serves the case explorer on this computer only. It reads saved results and never trains or predicts.

- **In:** files written by stage [07](../../experiments/07_app/README.md)
- **Out:** the app at http://127.0.0.1:8600
- **Used by:** [`web/`](../../web/README.md) holds the pages

## Files

| File | What it does |
|---|---|
| [`main.py`](main.py) | Research interface. Reads saved runs only: it never trains, predicts or generates |
| [`serve.py`](serve.py) | Serve the web app on this computer only: `python -m tmai.app.serve` (real patients) or `--demo` (made-up patients) |

## Run

```bash
python -m tmai.app.serve --demo    # made-up patients
python -m tmai.app.serve           # your own runs, after stage 07
```

Up: [tmai](../README.md) | Previous: [evaluation](../evaluation/README.md)
