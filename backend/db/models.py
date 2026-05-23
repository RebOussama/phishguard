"""SQLAlchemy ORM models for PhishGuard."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, JSON, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def gen_uuid() -> str:
    return str(uuid.uuid4())


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    key_hash = Column(String(64), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    role = Column(String(20), default="analyst")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime, nullable=True)

    predictions = relationship("Prediction", back_populates="api_key")
    feedback = relationship("Feedback", back_populates="submitted_by_key")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    request_id = Column(UUID(as_uuid=False), nullable=False)
    api_key_id = Column(UUID(as_uuid=False), ForeignKey("api_keys.id"), nullable=True)
    label = Column(String(20), nullable=False)
    label_code = Column(SmallInteger, nullable=False)
    confidence = Column(Float, nullable=False)
    phishing_prob = Column(Float, nullable=False)
    model_name = Column(String(50), nullable=False, default="xgboost")
    model_version = Column(String(20), nullable=False, default="1.0.0")
    threshold_used = Column(Float, nullable=False, default=0.5)
    latency_ms = Column(Float, nullable=True)
    features = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    api_key = relationship("ApiKey", back_populates="predictions")
    feedback = relationship("Feedback", back_populates="prediction")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    prediction_id = Column(UUID(as_uuid=False), ForeignKey("predictions.id"), nullable=True)
    analyst_label = Column(String(20), nullable=False)
    reason = Column(Text, nullable=True)
    submitted_by_id = Column(UUID(as_uuid=False), ForeignKey("api_keys.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    prediction = relationship("Prediction", back_populates="feedback")
    submitted_by_key = relationship("ApiKey", back_populates="feedback")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    model_name = Column(String(50), nullable=False)
    version = Column(String(20), nullable=False)
    accuracy = Column(Float, nullable=True)
    auc_roc = Column(Float, nullable=True)
    fpr = Column(Float, nullable=True)
    artifact_path = Column(Text, nullable=False)
    deployed = Column(Boolean, default=False)
    trained_at = Column(DateTime, default=datetime.utcnow)
    deployed_at = Column(DateTime, nullable=True)