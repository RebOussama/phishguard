// PhishGuard — Axios API Client

import axios from "axios";
import type {
  BatchResponse,
  FeatureInput,
  MetricsResponse,
  PredictResponse,
  RecentPrediction,
  UrlScanResponse,
  StatsResponse,
  TrendPoint,
} from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const API_KEY = process.env.NEXT_PUBLIC_API_KEY || "dev-key-123";

const client = axios.create({
  baseURL: API_URL,
  headers: {
    "Content-Type": "application/json",
    "x-api-key": API_KEY,
  },
  timeout: 30000,
});

export async function predict(features: FeatureInput, model = "xgboost", threshold = 0.5): Promise<PredictResponse> {
  const { data } = await client.post<PredictResponse>("/predict", { features, model, threshold });
  return data;
}

export async function scanUrl(url: string, model = "xgboost", threshold = 0.5): Promise<UrlScanResponse> {
  // Use the running backend's `/predict-url` route for URL scanning.
  const { data } = await client.post<UrlScanResponse>("/predict-url", { url, model, threshold });
  return data;
}

export async function batchPredict(items: { features: FeatureInput; model?: string }[]): Promise<BatchResponse> {
  const { data } = await client.post<BatchResponse>("/batch", { items });
  return data;
}

export async function getStats(): Promise<StatsResponse> {
  const { data } = await client.get<StatsResponse>("/stats");
  return data;
}

export async function getTrend(days = 7): Promise<TrendPoint[]> {
  const { data } = await client.get(`/stats/trend?days=${days}`);
  return data.data;
}

export async function getRecent(limit = 50): Promise<RecentPrediction[]> {
  const { data } = await client.get(`/stats/recent?limit=${limit}`);
  return data.predictions;
}

export async function getMetrics(): Promise<MetricsResponse> {
  const { data } = await client.get<MetricsResponse>("/metrics");
  return data;
}

export async function getHealth(): Promise<{ status: string; model_loaded: boolean; uptime_seconds: number }> {
  const { data } = await client.get("/health");
  return data;
}

export async function submitFeedback(
  predictionId: string,
  analystLabel: "Phishing" | "Legitimate",
  reason?: string
): Promise<{ feedback_id: string; status: string }> {
  const { data } = await client.post("/feedback", {
    prediction_id: predictionId,
    analyst_label: analystLabel,
    reason,
  });
  return data;
}

export async function triggerRetrain(): Promise<{ status: string; job_id: string }> {
  const { data } = await client.post(
    "/retrain",
    {},
    {
      headers: { "x-api-key": process.env.NEXT_PUBLIC_ADMIN_KEY || "admin-key-456" },
    }
  );
  return data;
}