# 🔒 PhishGuard — ML-Powered Phishing Detection Platform

> XGBoost-based phishing website classifier · REST API · SOC Dashboard · SIEM Integration

## Model Performance

| Model | Accuracy | AUC-ROC | FPR |
|-------|----------|---------|-----|
| XGBoost (default) | **97.7%** | **0.9976** | 3.6% |
| Random Forest | 97.4% | 0.9977 | 3.8% |
| XGBoost (low FPR) | 94.9% | 0.9961 | **0.8%** |

Test set: 2,211 samples · 26 features

---

## Quick Start

```bash
# 1. Place model files
cp path/to/*.pkl backend/ml/models/

# 2. Configure environment
cp .env.example .env   # set API_KEYS, DB_PASSWORD

# 3. Launch stack
docker compose -f infrastructure/docker/docker-compose.yml up -d

# 4. Verify
curl http://localhost:8000/health
```

## API Usage

```bash
# Single prediction
curl -X POST http://localhost:8000/predict \
  -H "x-api-key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"features": {"having_IP_Address": -1, "URL_Length": 0, ...}, "model": "xgboost"}'

# Health check (no auth)
curl http://localhost:8000/health

# Interactive API docs
open http://localhost:8000/docs
```

## Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/health` | None | Service liveness |
| GET | `/metrics` | API Key | Model performance stats |
| POST | `/predict` | API Key | Single URL prediction |
| POST | `/batch` | API Key | Bulk prediction (≤1000) |
| POST | `/retrain` | Admin Key | Trigger retraining |

## Feature Encoding

All 26 features use ternary encoding: `-1` (phishing indicator), `0` (suspicious/N/A), `1` (legitimate indicator).

Top features by XGBoost gain: `SSLfinal_State` (0.318) · `URL_of_Anchor` (0.231) · `Prefix_Suffix` (0.135)

## Project Structure

```
phishguard/
├── backend/api/main.py          # FastAPI app
├── backend/ml/predictor.py      # Inference engine
├── backend/ml/models/           # .pkl model files
├── backend/tests/test_api.py    # pytest suite
├── infrastructure/docker/       # Dockerfiles + compose
├── infrastructure/nginx/        # Reverse proxy config
└── scripts/init.sql             # DB schema
```

## Running Tests

```bash
pip install -r requirements.txt pytest pytest-cov httpx
pytest backend/tests/ -v --cov=backend
```

## Architecture

```
SOC Analyst / SIEM / Batch Upload
         ↓
    Nginx (TLS + Rate Limiting)
         ↓
    FastAPI Gateway (Auth + Routing)
         ↓
    XGBoost Inference Engine
         ↓
    PostgreSQL (Audit Log) + Redis (Cache)
         ↓
    JSON Response → Dashboard / SIEM Feed
```

---

*PhishGuard ML Project · 2024-2025 · Academic Use*
