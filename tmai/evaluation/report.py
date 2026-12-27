"""Discrimination and calibration by cohort, stratum and modality pattern."""
from __future__ import annotations

import pandas as pd

from tmai.evaluation import metrics as M
from tmai.evaluation.stats import bootstrap_ci


def describe(df: pd.DataFrame, draws: int = 1000) -> dict:
    """`df` has columns label and p (one row per patient)."""
    y, p = df.label.to_numpy(int), df.p.to_numpy(float)
    ci = bootstrap_ci(lambda i: M.auroc(y[i], p[i]), len(y), draws)
    return {"n": len(y), "positive": int(y.sum()), "auroc": ci["estimate"], "auroc_low": ci["low"],
            "auroc_high": ci["high"], "auprc": M.auprc(y, p), "brier": M.brier(y, p), "ece": M.ece(y, p),
            "ece_adaptive": M.ece(y, p, adaptive=True),
            "error": float(((p >= 0.5).astype(int) != y).mean()) if len(y) else float("nan")}


def by_group(df: pd.DataFrame, columns: tuple[str, ...] = ("cohort", "stratum", "pattern"), draws: int = 1000) -> pd.DataFrame:
    rows = [{"group": "pooled (hospital mix inflates AUROC)", **describe(df, draws)}]
    for c in columns:
        if c in df:
            rows += [{"group": f"{c}={v}", **describe(g, draws)} for v, g in df.groupby(c)]
    return pd.DataFrame(rows)


def markdown(df: pd.DataFrame, digits: int = 3) -> str:
    def f(v):
        if isinstance(v, float):
            return "not estimable" if v != v else f"{v:.{digits}f}"
        return str(v)
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    return "\n".join([head, *("| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False))])
