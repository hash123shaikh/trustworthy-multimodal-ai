# The app

<img src="../docs/images/strip-7.svg" width="100%" alt="The patient's journey in seven stops. This folder: app.">

*Six made-up patients. In two of them the model leans the wrong way. Can you find both?*

A case explorer in plain HTML, CSS and JavaScript, with no build step. [Open the live demo](https://hash123shaikh.github.io/trustworthy-multimodal-ai/).

| File | What it does |
|---|---|
| [`index.html`](index.html), [`style.css`](style.css), [`theme.js`](theme.js) | page, look, light and dark mode |
| [`app.js`](app.js) | the four pages: Overview, Cases, Results, How it works |
| [`charts.js`](charts.js), [`drawing.js`](drawing.js) | charts, and the drawn CT images of the demo |
| [`diagrams.json`](diagrams.json) | text of all diagrams, also drawn as images for the documents by [`scripts/`](../scripts/README.md) |
| [`demo/`](demo/index.json) | made-up patients and the real group results |

## Run it

```bash
python3 -m http.server 8600 --directory web    # demo, from the project folder
```

Then open http://127.0.0.1:8600. To see your own runs, use [`tmai/app`](../tmai/app/README.md). How to read a case: [main README](../README.md#try-it-yourself).

Real patients never enter this folder: a test in `tests/app` fails if they do. Changes to `web/` are published to the demo on every push.

---

Up: [project](../README.md) · Data comes from: [07_app](../experiments/07_app/README.md)
