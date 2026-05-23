"""Service layer for predictions, feedback, and dashboard stats."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from backend.db import crud


class FeedbackService:
    def submit(
        self,
        db: Session,
        prediction_id: str,
        analyst_label: str,
        reason: Optional[str],
        submitted_by_id: Optional[str] = None,
    ) -> dict:
        if analyst_label not in {"Phishing", "Legitimate"}:
            raise ValueError("analyst_label must be 'Phishing' or 'Legitimate'")

        prediction = crud.get_prediction(db, prediction_id)
        if not prediction:
            raise LookupError(f"Prediction {prediction_id} not found")

        feedback = crud.create_feedback(
            db,
            {
                "prediction_id": prediction_id,
                "analyst_label": analyst_label,
                "reason": reason,
                "submitted_by_id": submitted_by_id,
            },
        )
        return {"feedback_id": str(feedback.id) if feedback else None, "status": "recorded"}


class StatsService:
    def summary(self, db: Session) -> dict:
        return crud.get_summary_stats(db)

    def daily_trend(self, db: Session, days: int = 7) -> list:
        return crud.get_stats_last_days(db, days=days)

    def recent(self, db: Session, limit: int = 50) -> list:
        rows = crud.get_recent_predictions(db, limit=limit)
        return [
            {
                "id": str(row.id),
                "label": row.label,
                "confidence": row.confidence,
                "phishing_prob": row.phishing_prob,
                "model_name": row.model_name,
                "latency_ms": row.latency_ms,
                "created_at": row.created_at.isoformat() + "Z",
            }
            for row in rows
        ]