# The app

<img src="../docs/images/strip-7.svg" width="100%" alt="The patient's journey in seven stops. This folder: app.">

*606 real patients. Open one, read the evidence, and decide whether you would trust the answer.*

A case explorer in plain HTML, CSS and JavaScript, with no build step. [Open the live demo](https://hash123shaikh.github.io/trustworthy-multimodal-ai/).

| File | What it does |
|---|---|
| [`index.html`](index.html), [`style.css`](style.css), [`theme.js`](theme.js) | page, look, light and dark mode |
| [`steps.css`](steps.css) | fonts and colours of the portfolio, tabs |
| [`app.js`](app.js) | the four pages: Overview, Cases, Results, How it works. Long pages are split into tabs, each with its own link |
| [`explain.json`](explain.json) | the explanation on every page: what you see, how to read it, what was found, what to keep in mind |
| [`charts.js`](charts.js) | charts |
| [`diagrams.json`](diagrams.json) | text of all diagrams, also drawn as images for the documents by [`scripts/`](../scripts/README.md) |
| [`data/`](data/README.md) | the patients, their scans and the group results, with credits and licences |

## Run it

```bash
python3 -m http.server 8600 --directory web    # from the project folder
```

Then open http://127.0.0.1:8600. To show your own runs, first run stage [07](../experiments/07_app/README.md). How to read a case: [main README](../README.md#try-it-yourself).

The patients come from public, de-identified collections. Their codes never enter this folder: a test in `tests/app` fails if they do. Changes to `web/` are published on every push.

---

Up: [project](../README.md) · Data comes from: [07_app](../experiments/07_app/README.md)
