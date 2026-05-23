"""PhishGuard model retraining pipeline.

Usage:
    python ml_pipeline/retrain.py --data "Training Dataset.arff" --model all --output backend/ml/models
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
import xgboost as xgb

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s - %(message)s")
logger = logging.getLogger("phishguard.retrain")

FEATURES = [
    "having_IP_Address", "URL_Length", "Shortining_Service", "having_At_Symbol",
    "double_slash_redirecting", "Prefix_Suffix", "having_Sub_Domain", "SSLfinal_State",
    "Domain_registeration_length", "Favicon", "port", "HTTPS_token", "Request_URL",
    "URL_of_Anchor", "Links_in_tags", "SFH", "Submitting_to_email", "Abnormal_URL",
    "Redirect", "age_of_domain", "DNSRecord", "web_traffic", "Page_Rank",
    "Google_Index", "Links_pointing_to_page", "Statistical_report",
]

DROP_FEATURES = ["RightClick", "popUpWidnow", "Iframe", "on_mouseover"]

XGBOOST_PARAMS = {
    "n_estimators": 300,
    "max_depth": 6,
    "learning_rate": 0.1,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "min_child_weight": 1,
    "gamma": 0,
    "reg_alpha": 0,
    "reg_lambda": 1,
    "eval_metric": "logloss",
    "random_state": 42,
    "n_jobs": -1,
}

RF_PARAMS = {
    "n_estimators": 200,
    "max_depth": None,
    "min_samples_split": 2,
    "min_samples_leaf": 1,
    "max_features": "sqrt",
    "random_state": 42,
    "n_jobs": -1,
}


def load_arff(path: str) -> pd.DataFrame:
    logger.info("Loading ARFF file: %s", path)
    data, _ = arff.loadarff(path)
    frame = pd.DataFrame(data)
    for column in frame.select_dtypes([object]).columns:
        frame[column] = frame[column].map(lambda value: value.decode("utf-8") if isinstance(value, bytes) else value)
    return frame


def prepare_data(frame: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    data = frame.copy()
    for column in DROP_FEATURES:
        if column in data.columns:
            data = data.drop(columns=[column])

    data["Result"] = data["Result"].astype(str).map({"-1": 0, "0": 0, "1": 1, "phishing": 0, "legitimate": 1}).fillna(0).astype(int)

    for column in FEATURES:
        if column in data.columns:
            data[column] = pd.to_numeric(data[column], errors="coerce").fillna(0).astype(int)

    x_values = data[FEATURES].to_numpy()
    y_values = data["Result"].to_numpy()
    logger.info("Prepared dataset: %s samples x %s features", x_values.shape[0], x_values.shape[1])
    return x_values, y_values


def evaluate(model, x_test, y_test, threshold: float = 0.5) -> Dict[str, float]:
    probabilities = model.predict_proba(x_test)[:, 1]
    predictions = (probabilities > threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, predictions).ravel()
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    return {
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "precision": round(float(precision_score(y_test, predictions)), 4),
        "recall": round(float(recall_score(y_test, predictions)), 4),
        "f1": round(float(f1_score(y_test, predictions)), 4),
        "auc_roc": round(float(roc_auc_score(y_test, probabilities)), 4),
        "fpr": round(float(fpr), 4),
    }


def train_xgboost(x_train, y_train):
    logger.info("Training XGBoost")
    model = xgb.XGBClassifier(**XGBOOST_PARAMS)
    model.fit(x_train, y_train)
    return model


def train_random_forest(x_train, y_train):
    logger.info("Training Random Forest")
    model = RandomForestClassifier(**RF_PARAMS)
    model.fit(x_train, y_train)
    return model


def run(args):
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    frame = load_arff(args.data)
    x_values, y_values = prepare_data(frame)
    x_train, x_test, y_train, y_test = train_test_split(x_values, y_values, test_size=0.2, random_state=42, stratify=y_values)

    results: Dict[str, Dict[str, float]] = {}
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    if args.model in {"xgboost", "all"}:
        model = train_xgboost(x_train, y_train)
        metrics = evaluate(model, x_test, y_test)
        path = output_dir / "xgboost_phishing.pkl"
        joblib.dump(model, path)
        results["xgboost"] = {**metrics, "path": str(path)}

    if args.model in {"random_forest", "all"}:
        model = train_random_forest(x_train, y_train)
        metrics = evaluate(model, x_test, y_test)
        path = output_dir / "random_forest_phishing.pkl"
        joblib.dump(model, path)
        results["random_forest"] = {**metrics, "path": str(path)}

    metadata = {
        "best_model": "XGBoost",
        "features": FEATURES,
        "n_features": len(FEATURES),
        "dropped_features": DROP_FEATURES,
        "label_encoding": {"0": "Phishing", "1": "Legitimate"},
        "trained_at": timestamp,
        **{name: {key: value for key, value in metrics.items() if key != "path"} for name, metrics in results.items()},
    }

    metadata_path = output_dir / "model_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info("Saved metadata to %s", metadata_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PhishGuard retraining pipeline")
    parser.add_argument("--data", default="Training Dataset.arff", help="Path to the ARFF dataset")
    parser.add_argument("--model", default="all", choices=["xgboost", "random_forest", "all"], help="Which model to train")
    parser.add_argument("--output", default="backend/ml/models", help="Directory for trained artifacts")
    run(parser.parse_args())