"""The locked test: Lung3 and the large-cell patients. Runs once, only from a clean commit."""
import argparse
from pathlib import Path

import pandas as pd

from tmai.config import ROOT, load_config
from tmai.evaluation import metrics as M
from tmai.evaluation.report import describe, markdown
from tmai.evaluation.stats import bootstrap_ci
from tmai.pipeline import add_audit, git_state, run_fold, write_json
from tmai.uncertainty.selectors import SELECTORS, Selector

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--i-understand-this-runs-once", action="store_true", required=True)
    cfg = load_config(a.parse_args().config)
    from evidence import build, signals
    commit, dirty = git_state()
    out = ROOT / "runs" / cfg.task / "external"
    lock = out / "LOCK.json"
    if dirty:
        raise SystemExit("Refused: commit all changes first, so the tested code is identifiable.")
    if (out / "scores.parquet").exists():
        raise SystemExit(f"Refused: the external test was already run. See {lock}")
    write_json(lock, {"commit": commit, "config": cfg.sha256()})
    s, sup, ex = build(cfg, "explanations_external.jsonl")
    keys = sorted([*s.cohort.role("external").key, *s.cohort.role("out_of_class").key])
    dev = pd.read_parquet(s.out / "evidence" / "signals.parquet")
    parts = [run_fold(s, f, extra=keys).query("set == 'extra'") for f in s.folds if f.repeat == 0]
    p = pd.concat(parts)
    m = p.groupby("key").agg(p=("p", "mean"), late_p=("late_p", "mean"), disagreement=("disagreement", "mean"), set0=("set0", "mean"),
                             set1=("set1", "mean"), agree1=("case_agreement", "size")).reset_index().drop(columns="agree1")
    m["pred"] = (m.p >= .5).astype(int)
    m["confidence"] = m.p.where(m.pred == 1, 1 - m.p)
    p = p.merge(m[["key", "pred"]], on="key", suffixes=("_fold", ""))
    # case agreement is relative to a prediction: re-express each fold's value for the averaged prediction
    p["ca"] = p.case_agreement.where(p.pred_fold == p.pred, 1 - p.case_agreement)
    m["case_agreement"] = m.key.map(p.groupby("key").ca.mean())
    m[["set0", "set1"]] = m[["set0", "set1"]] >= .5
    m = signals(s, sup, ex, add_audit(s, m))
    for n, sig in SELECTORS.items():
        m[f"risk:{n}"] = sum(Selector(sig).fit(g[g.set == "calib"]).risk(m) for _, g in dev.groupby("fold")) / dev.fold.nunique()
    m.to_parquet(out / "scores.parquet")
    e = m[m.role == "external"].reset_index(drop=True)
    err, y = e.error.to_numpy(float), e.label.to_numpy(int)
    r = {n: e[f"risk:{n}"].to_numpy() for n in SELECTORS}
    d = bootstrap_ci(lambda i: M.aurc(err[i], r["joint"][i]) - M.aurc(err[i], r["confidence"][i]), len(e), 2000)
    disc = pd.DataFrame([{"model": n, **describe(e.assign(p=e[c]))} for n, c in (("attention fusion", "p"), ("late fusion", "late_p"))])
    sel = pd.DataFrame([{"selector": n, "AURC": M.aurc(err, v), "CA-AURC": M.ca_aurc(err, v, y), "risk at 80%": M.risk_at_coverage(err, v)} for n, v in r.items()])
    # out of class: thresholds that answer 80% of development patients
    dv = pd.read_parquet(s.out / "selective" / "scores.parquet")
    o = m[m.role == "out_of_class"]
    ood = pd.DataFrame([{"selector": n, "large cell abstained": float((o[f"risk:{n}"] > dv[f"risk:{n}"].quantile(.8)).mean()),
                         "Lung3 abstained": float((e[f"risk:{n}"] > dv[f"risk:{n}"].quantile(.8)).mean())} for n in SELECTORS])
    cov = {f"class {k}": float(x[f"set{k}"].mean()) for k, x in e.groupby("label")}
    text = [f"# External test: {cfg.task}", "", f"Run once at commit `{commit}`. Lung3, n = {len(e)}. CT, sex, T and N only: no text, genes or age.", "",
            markdown(disc), "", "## Selective prediction", "", markdown(sel), "", f"Joint minus confidence-only AURC: {d}", "",
            f"## Abstention at the development threshold (80% coverage)\n\nLarge cell (n = {len(o)}) is neither class, so every answer is wrong.", "", markdown(ood), "",
            f"Conformal coverage by class (target 0.90, not guaranteed in a new hospital): {cov}"]
    (ROOT / "docs" / f"results_external_{cfg.task}.md").write_text("\n".join(text) + "\n")
    write_json(out / "metrics.json", {"discrimination": disc.to_dict("records"), "selective": sel.to_dict("records"), "difference": d,
                                      "out_of_class": ood.to_dict("records"), "conformal": cov})
    print("\n".join(text))
