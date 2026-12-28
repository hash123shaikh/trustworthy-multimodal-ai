"""Can this search be trusted? A small model learned from questions whose right article is known."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ("top_similarity", "mean_similarity", "gap", "journal_variety", "paper_age", "method_agreement", "stability")


def shorten(query: str) -> str:
    """The same question with every fourth word left out."""
    w = query.split()
    return " ".join(x for i, x in enumerate(w) if i % 4 != 3) if len(w) > 3 else query


def _shared(a: list[str], b: list[str]) -> float:
    return len(set(a) & set(b)) / len(set(a) | set(b)) if a or b else 1.0


def search_features(index, vectors: np.ndarray, position: dict[str, int], query: str, today: int, k: int = 8) -> tuple[dict[str, float], list]:
    """`vectors`: unit length, one per passage. Returns the features and the hits."""
    hits = [h.evidence for h in index.search(query, k)]
    if not hits:
        return dict.fromkeys(FEATURES, float("nan")), []
    q = index.embed_query([query])[0]
    s = np.sort([vectors[position[e.id]] @ q / np.linalg.norm(q) for e in hits])[::-1]
    ids = {m: [h.evidence.source.origin for h in index.search(query, k, mode=m)] for m in ("bm25", "dense")}
    years = [int(e.meta["year"]) for e in hits if str(e.meta["year"]).isdigit()]
    return {"top_similarity": float(s[0]), "mean_similarity": float(s.mean()), "gap": float(s[0] - s[1]) if len(s) > 1 else 0.0,
            "journal_variety": len({e.meta["journal"] for e in hits}) / len(hits), "paper_age": float(today - np.median(years)) if years else float("nan"),
            "method_agreement": _shared(ids["bm25"], ids["dense"]),
            "stability": _shared([e.source.origin for e in hits], [h.evidence.source.origin for h in index.search(shorten(query), k)])}, hits


class Reliability:
    def __init__(self):
        self.model = make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(C=0.5, max_iter=2000))

    def fit(self, features: pd.DataFrame, right) -> "Reliability":
        self.model.fit(features[list(FEATURES)].to_numpy(float), np.asarray(right, int))
        return self

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(features[list(FEATURES)].to_numpy(float))[:, 1]
