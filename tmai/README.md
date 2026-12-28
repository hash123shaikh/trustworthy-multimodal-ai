# tmai: the library behind the study

<img src="../docs/images/strip-all.svg" width="100%" alt="The patient's journey in seven stops. This folder: all seven stops.">

*The stages tell the story. This is the toolbox they reach into.*

The stages in [`experiments/`](../experiments/README.md) are short scripts. The methods they call live here, one sub-package per topic, in the order the data flows.

| Package | Job |
|---|---|
| [`data`](data/README.md) | Reads the CT scans, readings, RNA and clinical table, decides who is included, and splits patients so that nobody is in both training and test |
| [`models`](models/README.md) | Turns features into fold-safe inputs, and holds the simple baselines and comparison networks |
| [`fusion`](fusion/README.md) | Combines whatever data a patient has into one prediction |
| [`uncertainty`](uncertainty/README.md) | Calibrates probabilities, builds conformal sets and estimates the risk that a prediction is wrong |
| [`retrieval`](retrieval/README.md) | Finds papers and similar patients: the search half of the RAG system |
| [`reasoning`](reasoning/README.md) | The language model writes claims from the evidence it is given |
| [`explainability`](explainability/README.md) | Tests explanations instead of trusting them: what drove a prediction, whether claims follow their sources, and whether the claim checker is right |
| [`evaluation`](evaluation/README.md) | All scores of the study, always per hospital and for rare and common patients |
| [`app`](app/README.md) | Serves the case explorer on this computer only |

## Shared files

| File | What it does |
|---|---|
| [`config.py`](config.py) | Validated experiment configuration. Unknown fields are errors |
| [`pipeline.py`](pipeline.py) | Stages of the study. Each reads files from earlier stages and writes to runs/<task>/ |
| [`runs.py`](runs.py) | Run directories: one config, one directory, one manifest |
| [`smoke.py`](smoke.py) | Check the parts of the environment that depend on this machine |
| [`types.py`](types.py) | Types shared by every module. Modules communicate only through these |

Packages exchange only the types in `types.py`, so one can be replaced without changing the others.

---

Up: [project](../README.md) · Start: [data](data/README.md)
