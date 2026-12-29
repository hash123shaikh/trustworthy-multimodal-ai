# Reporting checklist

The 27 main topics of TRIPOD+AI (2024), in our own short wording. This is a self-assessment, not the official form.

| # | Topic | Where, or what is missing |
|---|---|---|
| 1 | Title | README |
| 2 | Abstract | README, first section; no journal abstract yet |
| 3 | Background | [literature.md](literature.md) |
| 4 | Objectives | [PROTOCOL.md](PROTOCOL.md) |
| 5 | Data | [datasets.md](datasets.md) |
| 6 | Participants | [datasets.md](datasets.md); treatment is not described |
| 7 | Data preparation | [datasets.md](datasets.md), image audit |
| 8 | Outcome | [datasets.md](datasets.md); how each hospital made the diagnosis is not described |
| 9 | Predictors | [PROTOCOL.md](PROTOCOL.md) |
| 10 | Sample size | all eligible patients used; **no formal calculation** |
| 11 | Missing data | [datasets.md](datasets.md), PROTOCOL.md |
| 12 | Analysis methods | [PROTOCOL.md](PROTOCOL.md) |
| 13 | Class imbalance | balancing weights, with an unweighted comparison |
| 14 | Fairness | by hospital and rare diagnosis; **not by sex, age or ethnicity** |
| 15 | Model output | probability, risk of error, answer or abstain |
| 16 | Training versus evaluation | differences between hospitals in RESULTS.md |
| 17 | Ethical approval | public, de-identified data; no separate approval was sought |
| 18 | Open science | code, protocol and change log public; protocol **not independently registered** |
| 19 | Patient and public involvement | **none** |
| 20 | Participants (results) | [datasets.md](datasets.md) |
| 21 | Model development | patients and events per analysis in `docs/results/` |
| 22 | Model specification | code and settings public; trained weights not published |
| 23 | Model performance | [RESULTS.md](RESULTS.md) with 95% intervals |
| 24 | Model updating | none done |
| 25 | Interpretation | [RESULTS.md](RESULTS.md) |
| 26 | Limitations | [RESULTS.md](RESULTS.md) |
| 27 | Usability in current care | not studied: no hospital workflow was tested |

A formal risk-of-bias judgement (PROBAST+AI) should be made by someone who did not do the study. The points most likely to be marked down: small samples, no human check of the claims, and one small external dataset from a centre that also contributed development patients.
