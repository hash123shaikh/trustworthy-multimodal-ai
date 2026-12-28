"""The locked test: Lung3 and the large-cell patients. Runs once, only from a clean commit.

Each of the five repeat-0 pipelines scores every patient on its own: prediction, signals, and its own selector. Then results are averaged.
`--report-only` rewrites the report from the saved scores and computes no new prediction.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from tmai.config import ROOT, load_config
from tmai.evaluation import metrics as M
from tmai.evaluation.report import describe, markdown
from tmai.evaluation.stats import bootstrap_ci
from tmai.pipeline import add_audit, git_state, run_fold, write_json
from tmai.runs import file_sha256
from tmai.uncertainty.selectors import SELECTORS, Selector


def average(parts: pd.DataFrame) -> pd.DataFrame:
    """One row per patient: the averaged probability gives the final prediction."""
    m = parts.groupby("key").agg(p=("p", "mean"), late_p=("late_p", "mean"), set0=("set0", "mean"), set1=("set1", "mean")).reset_index()
    m["pred"] = (m.p >= 0.5).astype(int)
    m["confidence"] = np.maximum(m.p, 1 - m.p)
    m[["set0", "set1"]] = m[["set0", "set1"]] >= 0.5
    return m


def add_risks(m: pd.DataFrame, parts: pd.DataFrame, dev: pd.DataFrame, thresholds: dict[str, float]) -> pd.DataFrame:
    """risk = mean over pipelines of P(final prediction is wrong). A pipeline that predicted the other class contributes 1 - its risk.
    abstain = share of pipelines whose own risk is above the development threshold, so it compares like with like."""
    m, final = m.copy(), m.set_index("key").pred
    for n, sig in SELECTORS.items():
        r = []
        for f, g in parts.groupby("fold"):
            cal = dev[(dev.fold == f) & (dev.set == "calib")]
            r.append(pd.DataFrame({"key": g.key, "own": Selector(sig).fit(cal).risk(g), "same": g.pred.to_numpy() == final.loc[g.key].to_numpy()}))
        r = pd.concat(r)
        r["risk"] = np.where(r.same, r.own, 1 - r.own)
        r["abstain"] = r.own > thresholds[n]
        for c in ("risk", "abstain"):
            m[f"{c}:{n}"] = m.key.map(r.groupby("key")[c].mean())
    return m


def report(m: pd.DataFrame, dev_scores: pd.DataFrame, thresholds: dict[str, float], attempt: dict, task: str) -> tuple[str, dict]:
    e = m[m.role == "external"].reset_index(drop=True)
    o = m[m.role == "out_of_class"]
    err, y = e.error.to_numpy(float), e.label.to_numpy(int)
    r = {n: e[f"risk:{n}"].to_numpy() for n in SELECTORS}
    d = {name: bootstrap_ci(lambda i, f=f: f(i, r["joint"]) - f(i, r["confidence"]), len(e), 2000) for name, f in
         (("AURC", lambda i, v: M.aurc(err[i], v[i])), ("CA-AURC", lambda i, v: M.ca_aurc(err[i], v[i], y[i])))}
    a = d["AURC"]
    verdict = "H1 MET externally." if a["high"] < 0 else "H1 NOT MET externally" + (", and the joint selector is worse." if a["low"] > 0 else ": the 95% CI includes 0.")
    disc = pd.DataFrame([{"model": n, **describe(e.assign(p=e[c]))} for n, c in (("attention fusion", "p"), ("late fusion", "late_p"))])
    sel = pd.DataFrame([{"selector": n, "AURC": M.aurc(err, v), "CA-AURC": M.ca_aurc(err, v, y), "risk at 80%": M.risk_at_coverage(err, v)} for n, v in r.items()])

    def dev_rate(n, cohort):
        return float((dev_scores.loc[dev_scores.cohort == cohort, f"risk:{n}"] > thresholds[n]).mean())
    ood = pd.DataFrame([{"selector": n, "large cell": float(o[f"abstain:{n}"].mean()), "Lung1, in class (comparator)": dev_rate(n, "lung1"),
                         "Lung3": float(e[f"abstain:{n}"].mean()), "Radiogenomics, in class": dev_rate(n, "radiogenomics")} for n in SELECTORS])
    cov = pd.DataFrame([{"true class": int(k), "patients": len(x), "coverage": float(x[f"set{int(k)}"].mean())} for k, x in e.groupby("label")])
    text = [f"# External test: {task}", "", f"Run once at commit `{attempt['commit']}`. Lung3, n = {len(e)}. CT, sex, T and N only: no text, genes or age.", "",
            f"**{verdict}**", "", markdown(disc), "", "## Selective prediction", "", markdown(sel), "", "Joint minus confidence-only (negative = better):", "",
            markdown(pd.DataFrame([{"measure": k, **v} for k, v in d.items()])), "", "## Share of patients on whom the system abstains", "",
            f"Threshold: 80% coverage of development patients. Large cell (n = {len(o)}) is neither class, so every answer is wrong. "
            f"{int((o.cohort == 'lung1').sum())} of them come from Lung1, so compare them with in-class Lung1 patients, not with 20%.", "", markdown(ood), "",
            "## Conformal coverage (target 0.90, not guaranteed in a new hospital)", "", markdown(cov)]
    return "\n".join(text) + "\n", {"verdict": verdict, "difference": d, "discrimination": disc.to_dict("records"), "selective": sel.to_dict("records"),
                                    "abstention": ood.to_dict("records"), "conformal": cov.to_dict("records")}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--i-understand-this-runs-once", action="store_true")
    a.add_argument("--report-only", action="store_true")
    a = a.parse_args()
    cfg = load_config(a.config)
    base = ROOT / "runs" / cfg.task
    out, lock = base / "external", base / "external" / "LOCK.json"
    attempts = json.loads(lock.read_text()) if lock.exists() else []
    inputs = {n: base / n for n in ("evidence/signals.parquet", "selective/scores.parquet")}
    if not a.report_only:
        if not a.i_understand_this_runs_once:
            raise SystemExit("Refused: add --i-understand-this-runs-once")
        commit, dirty = git_state()
        if dirty:
            raise SystemExit("Refused: commit all changes first, so the tested code is identifiable.")
        if (out / "scores.parquet").exists():
            raise SystemExit(f"Refused: the external test was already run. See {lock}")
        attempts.append({"started": time.strftime("%FT%T"), "commit": commit, "config": cfg.sha256(), "inputs": {n: file_sha256(p) for n, p in inputs.items()}})
        write_json(lock, attempts)  # every attempt stays on record, also one that crashes
    dev, dev_scores = (pd.read_parquet(p) for p in inputs.values())
    thresholds = {n: float(dev_scores[f"risk:{n}"].quantile(0.8)) for n in SELECTORS}
    if not a.report_only:
        sys.path.insert(0, str(ROOT / "experiments" / "04_evidence"))  # the same evidence code as in development
        from evidence import build, facts_for, signals
        s, sup, ex = build(cfg, "explanations_external.jsonl")
        keys = sorted([*s.cohort.role("external").key, *s.cohort.role("out_of_class").key])
        parts = pd.concat([run_fold(s, f, extra=keys).query("set == 'extra'") for f in s.folds if f.repeat == 0], ignore_index=True)
        m = signals(s, sup, ex, add_audit(s, average(parts)))
        parts["literature_margin"] = [sup.patient_margin(facts_for(s, k), c) for k, c in zip(parts.key, parts.pred)]
        parts["supported_fraction"] = parts.key.map(m.set_index("key").supported_fraction)  # one explanation per patient, for the final prediction
        m = add_risks(m, parts, dev, thresholds)
        parts.to_parquet(out / "pipelines.parquet")
        m.to_parquet(out / "scores.parquet")
    text, metrics = report(pd.read_parquet(out / "scores.parquet"), dev_scores, thresholds, attempts[-1], cfg.task)
    (ROOT / "docs" / "results" / cfg.task / "external.md").write_text(text)
    write_json(out / "metrics.json", metrics)
    print(text)


if __name__ == "__main__":
    main()
