# App: show finished runs

<img src="../../docs/images/strip-7.svg" width="100%" alt="The patient's journey in seven stops. This folder: app.">

*Your patients stay on your computer. This is the small server that makes sure of it.*

Serves the case explorer on this computer only. It reads saved results and never trains or predicts.

- **In:** files written by stage [07](../../experiments/07_app/README.md)
- **Out:** the app at http://127.0.0.1:8600
- **Used by:** [`web/`](../../web/README.md) holds the pages

## Files

| File | What it does |
|---|---|
| [`main.py`](main.py) | Second, plainer interface (Streamlit). Reads saved runs only: it never trains, predicts or generates |
| [`serve.py`](serve.py) | Serve the web app on this computer only: `python -m tmai.app.serve` (real patients) or `--demo` (made-up patients) |

## Run

```bash
python -m tmai.app.serve --demo    # made-up patients
python -m tmai.app.serve           # your own runs, after stage 07
```

---

← [evaluation](../evaluation/README.md) · Up: [tmai](../README.md)
