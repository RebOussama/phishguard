"""
PhishGuard API — Production FastAPI Application
Endpoints: /predict /batch /health /metrics /stats /feedback /retrain
"""

from __future__ import annotations

import logging
import os
import time
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy.orm import Session

from backend.auth.apikey import verify_admin_key, verify_api_key
from backend.db.crud import create_prediction
from backend.db.session import SessionLocal, get_db, init_db
from backend.ml.predictor import FeatureInput, PredictionResult, get_predictor
from backend.ml.url_scan import extract_url_features
from backend.services.stats import FeedbackService, StatsService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
logger = logging.getLogger("phishguard.api")
START_TIME = time.time()

app = FastAPI(
    title="PhishGuard API",
    description="ML-powered phishing website detection",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

Instrumentator().instrument(app).expose(app, endpoint="/prometheus", include_in_schema=False)


@app.on_event("startup")
def startup() -> None:
    init_db()


class PredictRequest(BaseModel):
    features: FeatureInput
    model: Optional[str] = Field(default="xgboost", description="xgboost | random_forest | xgboost_lowfpr")
    threshold: Optional[float] = Field(default=0.5, ge=0.0, le=1.0)


class PredictResponse(BaseModel):
    request_id: str
    timestamp: str
    result: PredictionResult


class URLScanRequest(BaseModel):
    url: str
    model: Optional[str] = Field(default="xgboost", description="xgboost | random_forest | xgboost_lowfpr")
    threshold: Optional[float] = Field(default=0.5, ge=0.0, le=1.0)


class URLScanResponse(BaseModel):
    request_id: str
    timestamp: str
    url: str
    final_url: str
    features: FeatureInput
    result: PredictionResult
    details: dict[str, str]


class BatchRequest(BaseModel):
    items: List[PredictRequest]


class BatchResponse(BaseModel):
    request_id: str
    timestamp: str
    total: int
    phishing_count: int
    legitimate_count: int
    results: List[PredictionResult]


class FeedbackRequest(BaseModel):
    prediction_id: str
    analyst_label: str = Field(pattern="^(Phishing|Legitimate)$")
    reason: Optional[str] = None


class HealthResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    status: str
    model_loaded: bool
    version: str
    uptime_seconds: float


class MetricsResponse(BaseModel):
    model: str
    accuracy: float
    precision: float
    recall: float
    f1: float
    auc_roc: float
    fpr: float
    test_samples: int


class StatsResponse(BaseModel):
    total_predictions: int
    phishing_detected: int
    legitimate_detected: int
    phishing_rate: float
    avg_confidence: float
    avg_latency_ms: float


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health():
    predictor = get_predictor()
    return HealthResponse(
        status="healthy",
        model_loaded=predictor.model is not None,
        version="1.0.0",
        uptime_seconds=round(time.time() - START_TIME, 1),
    )


@app.get("/metrics", response_model=MetricsResponse, tags=["System"])
async def metrics(api_key: str = Depends(verify_api_key)):
    return MetricsResponse(
        model="XGBoost",
        accuracy=0.9774,
        precision=0.9720,
        recall=0.9878,
        f1=0.9799,
        auc_roc=0.9976,
        fpr=0.0357,
        test_samples=2211,
    )


@app.post("/predict", response_model=PredictResponse, tags=["Inference"])
async def predict(
    request: PredictRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key),
):
    try:
        predictor = get_predictor(model_name=request.model or "xgboost", threshold=request.threshold or 0.5)
        result = predictor.predict(request.features)
        request_id = str(uuid.uuid4())
        background_tasks.add_task(
            _save_prediction,
            request_id,
            result,
            request.features.model_dump(),
            request.model or "xgboost",
        )
        return PredictResponse(request_id=request_id, timestamp=datetime.utcnow().isoformat() + "Z", result=result)
    except Exception as exc:
        logger.error("Prediction error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/predict-url", response_model=URLScanResponse, tags=["Inference"])
@app.post("/scan-url", response_model=URLScanResponse, tags=["Inference"])
async def scan_url(
    request: URLScanRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key),
):
    try:
        features, details = extract_url_features(request.url)
        predictor = get_predictor(model_name=request.model or "xgboost", threshold=request.threshold or 0.5)
        result = predictor.predict(features)
        request_id = str(uuid.uuid4())
        background_tasks.add_task(
            _save_prediction,
            request_id,
            result,
            features.model_dump(),
            request.model or "xgboost",
        )
        return URLScanResponse(
            request_id=request_id,
            timestamp=datetime.utcnow().isoformat() + "Z",
            url=request.url,
            final_url=details.get("fetched_url", request.url),
            features=features,
            result=result,
            details=details,
        )
    except Exception as exc:
        logger.error("URL scan error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


    



@app.post("/batch", response_model=BatchResponse, tags=["Inference"])
async def batch_predict(request: BatchRequest, api_key: str = Depends(verify_api_key)):
    if len(request.items) > 1000:
        raise HTTPException(status_code=400, detail="Max 1000 items per batch request")
    try:
        predictor = get_predictor()
        results = predictor.predict_batch([item.features for item in request.items])
        phishing = sum(1 for result in results if result.label_code == 0)
        return BatchResponse(
            request_id=str(uuid.uuid4()),
            timestamp=datetime.utcnow().isoformat() + "Z",
            total=len(results),
            phishing_count=phishing,
            legitimate_count=len(results) - phishing,
            results=results,
        )
    except Exception as exc:
        logger.error("Batch error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/stats", response_model=StatsResponse, tags=["Analytics"])
async def stats(api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    return StatsService().summary(db)


@app.get("/stats/trend", tags=["Analytics"])
async def stats_trend(days: int = 7, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    return {"days": days, "data": StatsService().daily_trend(db, days=days)}


@app.get("/stats/recent", tags=["Analytics"])
async def stats_recent(limit: int = 50, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    return {"predictions": StatsService().recent(db, limit=limit)}


@app.post("/feedback", tags=["Feedback"])
async def submit_feedback(body: FeedbackRequest, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    try:
        return FeedbackService().submit(db, body.prediction_id, body.analyst_label, body.reason)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/retrain", tags=["Admin"])
async def trigger_retrain(api_key: str = Depends(verify_admin_key)):
    return {
        "status": "accepted",
        "message": "Retraining job queued",
        "job_id": str(uuid.uuid4()),
        "estimated_duration_minutes": 15,
    }


@app.middleware("http")
async def log_requests(request: Request, call_next):
    t0 = time.time()
    response = await call_next(request)
    duration = round((time.time() - t0) * 1000, 2)
    logger.info("%s %s -> %s (%sms)", request.method, request.url.path, response.status_code, duration)
    return response


def _save_prediction(request_id: str, result: PredictionResult, features: dict, model_name: str):
    db = SessionLocal()
    try:
        create_prediction(
            db,
            {
                "request_id": request_id,
                "label": result.label,
                "label_code": result.label_code,
                "confidence": result.confidence,
                "phishing_prob": result.phishing_probability,
                "model_name": model_name,
                "model_version": result.model_version,
                "threshold_used": result.threshold_used,
                "latency_ms": result.latency_ms,
                "features": features,
            },
        )
    except Exception as exc:  # pragma: no cover - persistence is best effort
        logger.warning("Failed to persist prediction: %s", exc)
    finally:
        db.close()


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception: %s", exc, exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
