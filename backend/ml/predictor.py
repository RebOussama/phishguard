"""
PhishGuard ML Inference Engine
Model: XGBoost (best: acc=97.7%, AUC=0.9976)
"""

from __future__ import annotations

import json
import logging
import math
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import joblib
import numpy as np
from pydantic import BaseModel, field_validator

logger = logging.getLogger(__name__)
MODEL_DIR = Path(__file__).parent / "models"
MODEL_METADATA = MODEL_DIR / "model_metadata.json"

FEATURES = [
    "having_IP_Address", "URL_Length", "Shortining_Service", "having_At_Symbol",
    "double_slash_redirecting", "Prefix_Suffix", "having_Sub_Domain", "SSLfinal_State",
    "Domain_registeration_length", "Favicon", "port", "HTTPS_token", "Request_URL",
    "URL_of_Anchor", "Links_in_tags", "SFH", "Submitting_to_email", "Abnormal_URL",
    "Redirect", "age_of_domain", "DNSRecord", "web_traffic", "Page_Rank",
    "Google_Index", "Links_pointing_to_page", "Statistical_report"
]
LABEL_MAP = {0: "Phishing", 1: "Legitimate"}
TOP_FEATURES = ["SSLfinal_State", "URL_of_Anchor", "Prefix_Suffix", "SFH", "web_traffic"]


class FeatureInput(BaseModel):
    having_IP_Address: int
    URL_Length: int
    Shortining_Service: int
    having_At_Symbol: int
    double_slash_redirecting: int
    Prefix_Suffix: int
    having_Sub_Domain: int
    SSLfinal_State: int
    Domain_registeration_length: int
    Favicon: int
    port: int
    HTTPS_token: int
    Request_URL: int
    URL_of_Anchor: int
    Links_in_tags: int
    SFH: int
    Submitting_to_email: int
    Abnormal_URL: int
    Redirect: int
    age_of_domain: int
    DNSRecord: int
    web_traffic: int
    Page_Rank: int
    Google_Index: int
    Links_pointing_to_page: int
    Statistical_report: int

    @field_validator("*")
    @classmethod
    def validate_range(cls, v):
        if v not in {-1, 0, 1}:
            raise ValueError(f"Feature must be -1, 0, or 1. Got: {v}")
        return v


class PredictionResult(BaseModel):
    model_config = {"protected_namespaces": ()}

    label: str
    label_code: int
    confidence: float
    phishing_probability: float
    top_features: Dict[str, int]
    model_version: str
    latency_ms: float
    threshold_used: float


class HeuristicModel:
    """Fallback model used when trained artifacts are not available."""

    def predict_proba(self, rows: np.ndarray) -> np.ndarray:
        probabilities = []
        for row in rows:
            score = float(-np.sum(row)) / max(len(row), 1)
            phishing = 1.0 / (1.0 + math.exp(-4.0 * score))
            probabilities.append([1.0 - phishing, phishing])
        return np.asarray(probabilities, dtype=float)


class PhishingPredictor:
    def __init__(self, model_name: str = "xgboost", threshold: float = 0.5):
        self.model_name = model_name
        self.threshold = threshold
        self.model = None
        self.model_version = "1.0.0"
        self._load_model()

    def _load_model_version(self) -> None:
        if MODEL_METADATA.exists():
            try:
                metadata = json.loads(MODEL_METADATA.read_text(encoding="utf-8"))
                version = metadata.get(self.model_name, {}).get("version")
                if version:
                    self.model_version = str(version)
            except Exception as exc:  # pragma: no cover - metadata is optional
                logger.warning("Failed to read model metadata: %s", exc)

    def _load_model(self):
        paths = {
            "xgboost": MODEL_DIR / "xgboost_phishing.pkl",
            "random_forest": MODEL_DIR / "random_forest_phishing.pkl",
            "xgboost_lowfpr": MODEL_DIR / "xgboost_lowfpr_phishing.pkl",
        }
        path = paths.get(self.model_name)
        self._load_model_version()
        if path and path.exists():
            self.model = joblib.load(path)
            logger.info("Loaded model: %s", self.model_name)
            return

        logger.warning("Model file not found for %s at %s; using heuristic fallback", self.model_name, path)
        self.model = HeuristicModel()

    def predict(self, features: FeatureInput) -> PredictionResult:
        t0 = time.time()
        arr = np.array([[getattr(features, f) for f in FEATURES]])
        proba = self.model.predict_proba(arr)[0]
        phishing_prob = float(proba[1])
        is_phishing = phishing_prob > self.threshold
        label_code = 0 if is_phishing else 1
        confidence = phishing_prob if is_phishing else float(proba[0])
        return PredictionResult(
            label=LABEL_MAP[label_code],
            label_code=label_code,
            confidence=round(confidence, 4),
            phishing_probability=round(phishing_prob, 4),
            top_features={f: getattr(features, f) for f in TOP_FEATURES},
            model_version=self.model_version,
            latency_ms=round((time.time() - t0) * 1000, 2),
            threshold_used=self.threshold,
        )

    def predict_batch(self, batch: List[FeatureInput]) -> List[PredictionResult]:
        return [self.predict(item) for item in batch]


_predictors: Dict[Tuple[str, float], PhishingPredictor] = {}


def get_predictor(model_name: str = "xgboost", threshold: float = 0.5) -> PhishingPredictor:
    key = (model_name, float(threshold))
    if key not in _predictors:
        _predictors[key] = PhishingPredictor(model_name=model_name, threshold=threshold)
    return _predictors[key]
