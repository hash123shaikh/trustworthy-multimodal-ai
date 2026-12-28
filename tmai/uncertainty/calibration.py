"""Temperature scaling, ensemble disagreement and class-conditional conformal sets."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar


def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -50, 50)))


class Temperature:
    def fit(self, logits, y) -> "Temperature":
        z, y = np.asarray(logits, float), np.asarray(y, float)

        def nll(log_t):
            a = z / np.exp(log_t)
            return float(np.mean(np.logaddexp(0, a) - y * a))
        self.t_ = float(np.exp(minimize_scalar(nll, bounds=(-3, 3), method="bounded").x))
        return self

    def predict(self, logits) -> np.ndarray:
        return sigmoid(np.asarray(logits, float) / self.t_)


def disagreement(member_logits) -> np.ndarray:
    """Standard deviation of member probabilities. Input (members, patients)."""
    return sigmoid(np.asarray(member_logits, float)).std(axis=0)


class ClassConditionalConformal:
    """Split conformal, one threshold per class. Valid only if calibration and test patients are exchangeable."""

    def __init__(self, alpha: float = 0.1):
        self.alpha = alpha

    def fit(self, p1, y) -> "ClassConditionalConformal":
        p1, y = np.asarray(p1, float), np.asarray(y, int)
        self.q_, self.reachable_ = {}, {}
        for c in (0, 1):
            s = np.sort(1 - np.where(c == 1, p1, 1 - p1)[y == c])
            k = int(np.ceil((len(s) + 1) * (1 - self.alpha) - 1e-9))
            self.reachable_[c] = k <= len(s)
            self.q_[c] = float(s[k - 1]) if k <= len(s) else np.inf  # too few patients: always include the class
        return self

    def sets(self, p1) -> list[frozenset[int]]:
        return [frozenset(c for c, s in ((0, p), (1, 1 - p)) if s <= self.q_[c]) for p in np.asarray(p1, float)]


class Isotonic:
    """Free-form calibration. It can overfit, because a fold has only about 66 calibration patients."""

    def fit(self, logits, y) -> "Isotonic":
        from sklearn.isotonic import IsotonicRegression
        self.model = IsotonicRegression(y_min=0.01, y_max=0.99, out_of_bounds="clip").fit(np.asarray(logits, float), np.asarray(y, float))
        return self

    def predict(self, logits) -> np.ndarray:
        return self.model.predict(np.asarray(logits, float))


def entropy(p) -> np.ndarray:
    """Binary entropy in bits: 0 = certain, 1 = undecided."""
    p = np.clip(np.asarray(p, float), 1e-12, 1 - 1e-12)
    return -(p * np.log2(p) + (1 - p) * np.log2(1 - p))


def mutual_information(member_logits) -> np.ndarray:
    """Part of the entropy that comes from members disagreeing (model uncertainty). Input (members, patients)."""
    p = sigmoid(np.asarray(member_logits, float))
    return np.maximum(entropy(p.mean(0)) - entropy(p).mean(0), 0)
