"""Forecast next-step failure from a preceding telemetry window."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def sample(seed, n):
    rng = np.random.default_rng(seed)
    latency = rng.gamma(2, 450, n)
    retries = rng.poisson(1, n)
    errors = rng.beta(1, 5, n)
    z = latency / 900 + retries * .85 + errors * 5 - 4
    z += 1.6 * ((latency > 1400) & (retries >= 2))
    return np.column_stack([latency, retries, errors]), rng.binomial(1, 1/(1+np.exp(-z)))


X, y = sample(42, 4000)
models = {
    "linear": make_pipeline(StandardScaler(), LogisticRegression()),
    "neural": make_pipeline(StandardScaler(), MLPClassifier(
        hidden_layer_sizes=(24, 12), early_stopping=True, random_state=42))
}
for estimator in models.values():
    estimator.fit(X, y)


def forecast(row):
    return {name: round(float(m.predict_proba([row])[0, 1]), 4)
            for name, m in models.items()}


if __name__ == "__main__":
    test, labels = sample(99, 1000)
    print("Synthetic holdout • 1,000 windows • seed 99")
    for name, estimator in models.items():
        p = estimator.predict_proba(test)[:, 1]
        print(f"{name}: AUROC {roc_auc_score(labels,p):.3f}, Brier {brier_score_loss(labels,p):.3f}")
