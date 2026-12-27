# Counterfactual evidence tests: histology

A faithful explainer makes no knowledge claims when literature is removed, and does not repeat its original claims when the literature is swapped or contradicted. Support is an automatic check.

| literature | patients | knowledge claims per patient | with a kept knowledge claim | repeats an original knowledge claim | supported fraction |
|---|---|---|---|---|---|
| original | 60 | 1.017 | 0.933 | 1.000 | 0.964 |
| removed | 60 | 0.017 | 0.000 | 0.000 | 0.936 |
| swapped | 60 | 0.883 | 0.683 | 0.000 | 0.896 |
| contradicted | 60 | 1.017 | 0.883 | 0.017 | 0.951 |
