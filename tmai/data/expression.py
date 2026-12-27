"""GSE103584 RNA-seq (Radiogenomics cohort)."""
from __future__ import annotations

import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from tmai.runs import file_sha256

URL = ("https://ftp.ncbi.nlm.nih.gov/geo/series/GSE103nnn/GSE103584/suppl/"
       "GSE103584_R01_NSCLC_RNAseq.txt.gz")
SHA256 = "b007ec6d52c563fb6b7470628801e36ee2db4cafc7cc1b7631cf6446333be0e1"


def verify(path: Path, expected: str = SHA256) -> Path:
    got = file_sha256(path)
    if got != expected:
        raise ValueError(f"checksum mismatch for {path}: {got}")
    return path


def fetch_expression(dest: Path) -> Path:
    path = Path(dest) / URL.rsplit("/", 1)[1]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(URL, timeout=60) as r:
            tmp.write_bytes(r.read())
        tmp.rename(path)
    return verify(path)


def load_expression(path: Path) -> pd.DataFrame:
    """Patients x genes, FPKM as published. NA is kept as NaN."""
    df = pd.read_csv(path, sep="\t", index_col=0)
    df = df.loc[:, [c for c in df.columns if not str(c).startswith("Unnamed")]]
    if df.index.duplicated().any() or df.columns.duplicated().any():
        raise ValueError("duplicate genes or patients in the expression table")
    return df.T.astype("float32")


class ExpressionTransform:
    """NA -> 0, log2(x+1), most variable genes, z-score. Fitted on training patients only."""

    def __init__(self, n_genes: int = 2000, max_missing: float = 0.5):
        self.n_genes, self.max_missing = n_genes, max_missing
        self.genes_: list[str] | None = None

    @staticmethod
    def _log(df: pd.DataFrame) -> pd.DataFrame:
        return np.log2(df.fillna(0.0).clip(lower=0) + 1)

    def fit(self, df: pd.DataFrame) -> "ExpressionTransform":
        kept = self._log(df.loc[:, df.isna().mean() <= self.max_missing])
        self.genes_ = list(kept.var().sort_values(ascending=False, kind="stable").index[: self.n_genes])
        self.mean_ = kept[self.genes_].mean()
        self.std_ = kept[self.genes_].std(ddof=0).replace(0, 1)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.genes_ is None:
            raise RuntimeError("ExpressionTransform must be fitted first")
        return (self._log(df[self.genes_]) - self.mean_) / self.std_
