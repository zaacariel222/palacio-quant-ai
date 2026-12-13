"""Fase 06.1 — modelos de aprendizado em numpy (sem dependências novas).

Todos recebem X (n × k) e y ∈ {0,1}, e devolvem a probabilidade da classe 1.
- Logistic: regressão logística com regularização L2 (gradiente descendente).
- Tree: árvore de regressão de profundidade limitada (base da floresta e do boosting).
- RandomForest: média de árvores em amostras bootstrap com subconjunto de atributos.
- GradientBoosting: boosting de árvores rasas sobre a perda logística.
- anomaly_score: distância de Mahalanobis em relação ao treino (filtro de anomalias).
XGBoost e LightGBM NÃO estão instalados: não são avaliados (e nenhum resultado é atribuído a eles).
"""
from __future__ import annotations

import numpy as np


def _sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


class Standardizer:
    def fit(self, X):
        self.m, self.s = X.mean(0), X.std(0) + 1e-12
        return self

    def __call__(self, X):
        return (X - self.m) / self.s


class Logistic:
    def __init__(self, l2=1.0, iters=400, lr=0.1):
        self.l2, self.iters, self.lr = l2, iters, lr

    def fit(self, X, y):
        self.sc = Standardizer().fit(X)
        Z = self.sc(X)
        self.w, self.b = np.zeros(Z.shape[1]), 0.0
        for _ in range(self.iters):
            p = _sigmoid(Z @ self.w + self.b)
            g = p - y
            self.w -= self.lr * (Z.T @ g / len(y) + self.l2 * self.w / len(y))
            self.b -= self.lr * g.mean()
        return self

    def predict(self, X):
        return _sigmoid(self.sc(X) @ self.w + self.b)


class Tree:
    """Árvore de regressão (MSE) com divisões em quantis; usada para probabilidades e resíduos."""

    def __init__(self, depth=3, min_leaf=20, features=None, rng=None, bins=16):
        self.depth, self.min_leaf, self.features, self.rng, self.bins = depth, min_leaf, features, rng, bins

    def fit(self, X, y):
        self.root = self._grow(X, y, self.depth)
        return self

    def _grow(self, X, y, d):
        if d == 0 or len(y) < 2 * self.min_leaf:
            return float(y.mean())
        cols = range(X.shape[1])
        if self.features:
            cols = self.rng.choice(X.shape[1], self.features, replace=False)
        best = None
        for j in cols:
            for thr in np.unique(np.quantile(X[:, j], np.linspace(0.1, 0.9, self.bins))):
                left = X[:, j] <= thr
                nl = left.sum()
                if nl < self.min_leaf or len(y) - nl < self.min_leaf:
                    continue
                sse = ((y[left] - y[left].mean()) ** 2).sum() + ((y[~left] - y[~left].mean()) ** 2).sum()
                if best is None or sse < best[0]:
                    best = (sse, j, thr, left)
        if best is None:
            return float(y.mean())
        _, j, thr, left = best
        return (j, thr, self._grow(X[left], y[left], d - 1), self._grow(X[~left], y[~left], d - 1))

    def predict(self, X):
        out = np.empty(len(X))
        for i, x in enumerate(X):
            node = self.root
            while isinstance(node, tuple):
                node = node[2] if x[node[0]] <= node[1] else node[3]
            out[i] = node
        return out


class RandomForest:
    def __init__(self, trees=60, depth=4, seed=0):
        self.trees, self.depth, self.seed = trees, depth, seed

    def fit(self, X, y):
        rng = np.random.default_rng(self.seed)
        k = max(1, int(np.sqrt(X.shape[1])))
        self.models = []
        for _ in range(self.trees):
            idx = rng.integers(0, len(y), len(y))
            self.models.append(Tree(self.depth, 20, k, rng).fit(X[idx], y[idx]))
        return self

    def predict(self, X):
        return np.clip(np.mean([m.predict(X) for m in self.models], axis=0), 0, 1)


class GradientBoosting:
    def __init__(self, rounds=80, depth=2, lr=0.05):
        self.rounds, self.depth, self.lr = rounds, depth, lr

    def fit(self, X, y):
        p0 = np.clip(y.mean(), 1e-3, 1 - 1e-3)
        self.f0 = np.log(p0 / (1 - p0))
        f = np.full(len(y), self.f0)
        self.models = []
        for _ in range(self.rounds):
            res = y - _sigmoid(f)
            t = Tree(self.depth, 20).fit(X, res)
            f += self.lr * t.predict(X)
            self.models.append(t)
        return self

    def predict(self, X):
        f = np.full(len(X), self.f0)
        for t in self.models:
            f += self.lr * t.predict(X)
        return _sigmoid(f)


def anomaly_score(X_train, X):
    """Distância de Mahalanobis ao treino; valores altos = condição incomum."""
    m = X_train.mean(0)
    cov = np.cov(X_train, rowvar=False) + 1e-9 * np.eye(X_train.shape[1])
    inv = np.linalg.inv(cov)
    d = X - m
    return np.sqrt(np.einsum("ij,jk,ik->i", d, inv, d))
