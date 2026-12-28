# App: show finished runs

<img src="../../docs/images/strip-7.svg" width="100%" alt="The patient's journey in seven stops. This folder: app.">

*Sometimes you want a plain table, not a story.*

A second, plainer view of the development patients, for checking the main app against. It reads saved results and never trains or predicts.

- **In:** `runs/<task>/` from stages 03 to 05
- **Out:** a page at http://127.0.0.1:8501
- **Used by:** people who have run the study. Everyone else can use the [main app](../../web/README.md)

## Files

| File | What it does |
|---|---|
| [`main.py`](main.py) | The page, made with Streamlit |

## Run

```bash
streamlit run tmai/app/main.py --server.address 127.0.0.1
```

---

← [evaluation](../evaluation/README.md) · Up: [tmai](../README.md)
