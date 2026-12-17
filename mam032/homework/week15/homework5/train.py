"""Download authentic UCI mathematics records and evaluate a held-out grade model."""

import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
FEATURES = ["G1", "G2", "studytime", "failures", "traveltime"]
URL = "https://archive.ics.uci.edu/static/public/320/student+performance.zip"


def train():
    data = ROOT / "data"
    data.mkdir(exist_ok=True)
    archive = data / "student-performance.zip"
    if not archive.exists():
        with urllib.request.urlopen(URL, timeout=60) as response:
            archive.write_bytes(response.read())
    with zipfile.ZipFile(archive) as outer:
        if "student.zip" in outer.namelist():
            inner = zipfile.ZipFile(io.BytesIO(outer.read("student.zip")))
            raw = inner.read("student-mat.csv")
        else:
            raw = outer.read("student-mat.csv")
    frame = pd.read_csv(io.BytesIO(raw), sep=";")
    assert len(frame) == 395 and frame.G3.between(0, 20).all()
    X, y = frame[FEATURES], frame.G3
    train_ids, test_ids = train_test_split(np.arange(len(frame)), test_size=0.2, random_state=42)
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    candidates = {
        "Ridge": (make_pipeline(StandardScaler(), Ridge()), {"ridge__alpha": [0.1, 1, 10, 100]}),
        "Random Forest": (
            RandomForestRegressor(random_state=42, n_jobs=1),
            {"n_estimators": [160], "min_samples_leaf": [3, 6], "max_depth": [None, 8]},
        ),
    }
    searches = {}
    scores = {}
    for name, (model, params) in candidates.items():
        search = GridSearchCV(model, params, scoring="neg_root_mean_squared_error", cv=cv, n_jobs=1)
        search.fit(X.iloc[train_ids], y.iloc[train_ids])
        searches[name] = search
        scores[name] = {"cv_rmse": float(-search.best_score_), "parameters": search.best_params_}
    winner = min(scores, key=lambda n: scores[n]["cv_rmse"])
    fitted = searches[winner].best_estimator_
    baseline = DummyRegressor(strategy="mean").fit(X.iloc[train_ids], y.iloc[train_ids])
    metrics = {}
    for name, model in [(winner, fitted), ("Mean baseline", baseline)]:
        prediction = np.clip(model.predict(X.iloc[test_ids]), 0, 20)
        metrics[name] = {
            "mae": float(mean_absolute_error(y.iloc[test_ids], prediction)),
            "rmse": float(root_mean_squared_error(y.iloc[test_ids], prediction)),
        }
    out = ROOT / "model"
    out.mkdir(exist_ok=True)
    joblib.dump({"model": fitted, "features": FEATURES, "name": winner}, out / "grade_model.joblib")
    result = {
        "dataset": "UCI Student Performance, mathematics",
        "source": URL,
        "dataset_page": "https://archive.ics.uci.edu/dataset/320/student+performance",
        "csv_sha256": hashlib.sha256(raw).hexdigest(),
        "license": "CC BY 4.0",
        "rows": 395,
        "train_rows": len(train_ids),
        "test_rows": len(test_ids),
        "seed": 42,
        "features": FEATURES,
        "target": "G3",
        "selected_model": winner,
        "selection": scores,
        "test": metrics,
        "evaluation": "Random 80/20 holdout; five-fold CV on training rows only; predictions clipped to 0–20.",
        "limitations": [
            "Retrospective records from two Portuguese schools; not validated for current local students.",
            "G1 and G2 must already be available. This is not a before-term or causal prediction.",
            "Questionnaire features are historical snapshots; prospective timing was not validated.",
            "No student identifiers or sensitive demographic fields are model inputs.",
        ],
    }
    (out / "metrics.json").write_text(json.dumps(result, indent=2))
    (out / "split.json").write_text(
        json.dumps({"train": train_ids.tolist(), "test": test_ids.tolist()}, indent=2)
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    train()
