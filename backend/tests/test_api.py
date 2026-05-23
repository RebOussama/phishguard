"""
PhishGuard API Test Suite
Run: pytest backend/tests/test_api.py -v
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Minimal feature dict — all values valid (-1, 0, or 1)
PHISHING_FEATURES = {
    "having_IP_Address": -1, "URL_Length": -1, "Shortining_Service": 1,
    "having_At_Symbol": -1, "double_slash_redirecting": -1, "Prefix_Suffix": -1,
    "having_Sub_Domain": -1, "SSLfinal_State": -1, "Domain_registeration_length": -1,
    "Favicon": -1, "port": 1, "HTTPS_token": -1, "Request_URL": 1,
    "URL_of_Anchor": -1, "Links_in_tags": -1, "SFH": -1,
    "Submitting_to_email": -1, "Abnormal_URL": -1, "Redirect": 0,
    "age_of_domain": -1, "DNSRecord": -1, "web_traffic": -1,
    "Page_Rank": -1, "Google_Index": -1, "Links_pointing_to_page": 0,
    "Statistical_report": -1
}

LEGIT_FEATURES = {k: 1 for k in PHISHING_FEATURES}
LEGIT_FEATURES["Redirect"] = 0
LEGIT_FEATURES["Links_pointing_to_page"] = 0

HEADERS = {"x-api-key": "dev-key-123"}


@pytest.fixture
def mock_predictor():
    mock = MagicMock()
    mock.model = object()
    mock.model_version = "1.0.0"
    from backend.ml.predictor import PredictionResult
    mock.predict.return_value = PredictionResult(
        label="Phishing", label_code=0, confidence=0.98,
        phishing_probability=0.98,
        top_features={"SSLfinal_State": -1, "URL_of_Anchor": -1,
                      "Prefix_Suffix": -1, "SFH": -1, "web_traffic": -1},
        model_version="1.0.0", latency_ms=9.5, threshold_used=0.5
    )
    mock.predict_batch.return_value = [mock.predict.return_value] * 3
    return mock


@pytest.fixture
def client(mock_predictor):
    with patch("backend.api.main.get_predictor", return_value=mock_predictor):
        from backend.api.main import app
        with TestClient(app) as c:
            yield c


# ── Health ────────────────────────────────────────────────────────────────────

def test_health_no_auth(client):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True


# ── Auth ──────────────────────────────────────────────────────────────────────

def test_predict_requires_auth(client):
    r = client.post("/predict", json={"features": PHISHING_FEATURES})
    assert r.status_code == 422  # missing header


def test_predict_rejects_bad_key(client):
    r = client.post("/predict",
                    json={"features": PHISHING_FEATURES},
                    headers={"x-api-key": "wrong-key"})
    assert r.status_code == 401


# ── Predict ───────────────────────────────────────────────────────────────────

def test_predict_phishing(client):
    r = client.post("/predict",
                    json={"features": PHISHING_FEATURES, "model": "xgboost", "threshold": 0.5},
                    headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert data["result"]["label"] == "Phishing"
    assert 0 <= data["result"]["confidence"] <= 1
    assert data["result"]["latency_ms"] > 0
    assert "request_id" in data
    assert "timestamp" in data


def test_predict_invalid_feature_value(client):
    bad = PHISHING_FEATURES.copy()
    bad["URL_Length"] = 5  # invalid — must be -1, 0, or 1
    r = client.post("/predict", json={"features": bad}, headers=HEADERS)
    assert r.status_code == 422


def test_predict_missing_feature(client):
    incomplete = {k: v for k, v in list(PHISHING_FEATURES.items())[:20]}
    r = client.post("/predict", json={"features": incomplete}, headers=HEADERS)
    assert r.status_code == 422


# ── Batch ─────────────────────────────────────────────────────────────────────

def test_batch_predict(client):
    items = [{"features": PHISHING_FEATURES}] * 3
    r = client.post("/batch", json={"items": items}, headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 3
    assert len(data["results"]) == 3


def test_batch_limit_enforced(client):
    items = [{"features": PHISHING_FEATURES}] * 1001
    r = client.post("/batch", json={"items": items}, headers=HEADERS)
    assert r.status_code == 400


# ── Metrics ───────────────────────────────────────────────────────────────────

def test_metrics_endpoint(client):
    r = client.get("/metrics", headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert data["accuracy"] == pytest.approx(0.9774)
    assert data["auc_roc"] == pytest.approx(0.9976)
    assert data["model"] == "XGBoost"
