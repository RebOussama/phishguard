-- PhishGuard Database Schema
-- PostgreSQL 15+

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- API Keys / Users
CREATE TABLE api_keys (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    key_hash    VARCHAR(64) UNIQUE NOT NULL,
    name        VARCHAR(100) NOT NULL,
    role        VARCHAR(20) DEFAULT 'analyst' CHECK (role IN ('admin', 'analyst', 'readonly')),
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    last_used   TIMESTAMPTZ,
    is_active   BOOLEAN DEFAULT TRUE
);

-- Prediction Log
CREATE TABLE predictions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    request_id      UUID NOT NULL,
    api_key_id      UUID REFERENCES api_keys(id),
    label           VARCHAR(20) NOT NULL,
    label_code      SMALLINT NOT NULL,
    confidence      FLOAT NOT NULL,
    phishing_prob   FLOAT NOT NULL,
    model_version   VARCHAR(20) NOT NULL,
    threshold_used  FLOAT NOT NULL,
    latency_ms      FLOAT,
    features        JSONB NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_predictions_created ON predictions(created_at DESC);
CREATE INDEX idx_predictions_label   ON predictions(label);
CREATE INDEX idx_predictions_api_key ON predictions(api_key_id);

-- Analyst Feedback (for retraining)
CREATE TABLE feedback (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    prediction_id   UUID REFERENCES predictions(id),
    analyst_label   VARCHAR(20) NOT NULL,
    reason          TEXT,
    submitted_by    UUID REFERENCES api_keys(id),
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Model Registry
CREATE TABLE model_versions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_name      VARCHAR(50) NOT NULL,
    version         VARCHAR(20) NOT NULL,
    accuracy        FLOAT,
    auc_roc         FLOAT,
    fpr             FLOAT,
    artifact_path   TEXT NOT NULL,
    deployed        BOOLEAN DEFAULT FALSE,
    trained_at      TIMESTAMPTZ DEFAULT NOW(),
    deployed_at     TIMESTAMPTZ,
    UNIQUE(model_name, version)
);

-- Daily stats view
CREATE VIEW daily_stats AS
SELECT
    DATE(created_at)    AS day,
    COUNT(*)            AS total,
    SUM(CASE WHEN label = 'Phishing'   THEN 1 ELSE 0 END) AS phishing,
    SUM(CASE WHEN label = 'Legitimate' THEN 1 ELSE 0 END) AS legitimate,
    AVG(confidence)     AS avg_confidence,
    AVG(latency_ms)     AS avg_latency_ms
FROM predictions
GROUP BY DATE(created_at)
ORDER BY day DESC;
