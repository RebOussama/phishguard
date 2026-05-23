"""CRUD helpers for PhishGuard."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import case, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.db.models import ApiKey, Feedback, Prediction

logger = logging.getLogger(__name__)


def _safe(callback, default=None):
    try:
        return callback()
    except SQLAlchemyError as exc:
        logger.warning("Database operation failed: %s", exc)
        return default


def get_api_key_by_hash(db: Session, key_hash: str) -> Optional[ApiKey]:
    return _safe(lambda: db.query(ApiKey).filter(ApiKey.key_hash == key_hash, ApiKey.is_active.is_(True)).one_or_none())


def touch_api_key(db: Session, key_id: str) -> None:
    def _touch():
        key = db.query(ApiKey).filter(ApiKey.id == key_id).one_or_none()
        if key:
            key.last_used = datetime.utcnow()
            db.commit()

    _safe(_touch)


def create_api_key(db: Session, payload: Dict[str, Any]) -> Optional[ApiKey]:
    def _create():
        api_key = ApiKey(**payload)
        db.add(api_key)
        db.commit()
        db.refresh(api_key)
        return api_key

    return _safe(_create)


def create_prediction(db: Session, payload: Dict[str, Any]) -> Optional[Prediction]:
    def _create():
        prediction = Prediction(**payload)
        db.add(prediction)
        db.commit()
        db.refresh(prediction)
        return prediction

    return _safe(_create)


def get_prediction(db: Session, prediction_id: str) -> Optional[Prediction]:
    return _safe(lambda: db.query(Prediction).filter(Prediction.id == prediction_id).one_or_none())


def create_feedback(db: Session, payload: Dict[str, Any]) -> Optional[Feedback]:
    def _create():
        feedback = Feedback(**payload)
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        return feedback

    return _safe(_create)


def get_recent_predictions(db: Session, limit: int = 50) -> List[Prediction]:
    return _safe(lambda: db.query(Prediction).order_by(Prediction.created_at.desc()).limit(limit).all(), default=[])


def get_summary_stats(db: Session) -> Dict[str, Any]:
    def _query():
        total = db.query(func.count(Prediction.id)).scalar() or 0
        phishing = db.query(func.count(Prediction.id)).filter(Prediction.label == "Phishing").scalar() or 0
        legitimate = db.query(func.count(Prediction.id)).filter(Prediction.label == "Legitimate").scalar() or 0
        avg_confidence = db.query(func.coalesce(func.avg(Prediction.confidence), 0.0)).scalar() or 0.0
        avg_latency = db.query(func.coalesce(func.avg(Prediction.latency_ms), 0.0)).scalar() or 0.0
        phishing_rate = (phishing / total) if total else 0.0
        return {
            "total_predictions": int(total),
            "phishing_detected": int(phishing),
            "legitimate_detected": int(legitimate),
            "phishing_rate": round(float(phishing_rate), 4),
            "avg_confidence": round(float(avg_confidence), 4),
            "avg_latency_ms": round(float(avg_latency), 4),
        }

    return _safe(
        _query,
        default={
            "total_predictions": 0,
            "phishing_detected": 0,
            "legitimate_detected": 0,
            "phishing_rate": 0.0,
            "avg_confidence": 0.0,
            "avg_latency_ms": 0.0,
        },
    )


def get_stats_last_days(db: Session, days: int = 7) -> List[Dict[str, Any]]:
    def _query():
        cutoff = datetime.utcnow() - timedelta(days=days)
        rows = (
            db.query(
                func.date(Prediction.created_at).label("day"),
                func.count(Prediction.id).label("total"),
                func.sum(case((Prediction.label == "Phishing", 1), else_=0)).label("phishing"),
            )
            .filter(Prediction.created_at >= cutoff)
            .group_by(func.date(Prediction.created_at))
            .order_by(func.date(Prediction.created_at).asc())
            .all()
        )
        return [{"day": str(row.day), "total": int(row.total or 0), "phishing": int(row.phishing or 0)} for row in rows]

    return _safe(_query, default=[])