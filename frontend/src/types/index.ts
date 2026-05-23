// PhishGuard — Shared TypeScript Types

export interface FeatureInput {
  having_IP_Address: -1 | 0 | 1;
  URL_Length: -1 | 0 | 1;
  Shortining_Service: -1 | 0 | 1;
  having_At_Symbol: -1 | 0 | 1;
  double_slash_redirecting: -1 | 0 | 1;
  Prefix_Suffix: -1 | 0 | 1;
  having_Sub_Domain: -1 | 0 | 1;
  SSLfinal_State: -1 | 0 | 1;
  Domain_registeration_length: -1 | 0 | 1;
  Favicon: -1 | 0 | 1;
  port: -1 | 0 | 1;
  HTTPS_token: -1 | 0 | 1;
  Request_URL: -1 | 0 | 1;
  URL_of_Anchor: -1 | 0 | 1;
  Links_in_tags: -1 | 0 | 1;
  SFH: -1 | 0 | 1;
  Submitting_to_email: -1 | 0 | 1;
  Abnormal_URL: -1 | 0 | 1;
  Redirect: -1 | 0 | 1;
  age_of_domain: -1 | 0 | 1;
  DNSRecord: -1 | 0 | 1;
  web_traffic: -1 | 0 | 1;
  Page_Rank: -1 | 0 | 1;
  Google_Index: -1 | 0 | 1;
  Links_pointing_to_page: -1 | 0 | 1;
  Statistical_report: -1 | 0 | 1;
}

export interface PredictionResult {
  label: "Phishing" | "Legitimate";
  label_code: 0 | 1;
  confidence: number;
  phishing_probability: number;
  top_features: Record<string, number>;
  model_version: string;
  latency_ms: number;
  threshold_used: number;
}

export interface PredictResponse {
  request_id: string;
  timestamp: string;
  result: PredictionResult;
}

export interface UrlScanResponse {
  request_id: string;
  timestamp: string;
  url: string;
  final_url: string;
  features: FeatureInput;
  result: PredictionResult;
  details: Record<string, string>;
}

export interface BatchResponse {
  request_id: string;
  timestamp: string;
  total: number;
  phishing_count: number;
  legitimate_count: number;
  results: PredictionResult[];
}

export interface StatsResponse {
  total_predictions: number;
  phishing_detected: number;
  legitimate_detected: number;
  phishing_rate: number;
  avg_confidence: number;
  avg_latency_ms: number;
}

export interface TrendPoint {
  day: string;
  total: number;
  phishing: number;
}

export interface RecentPrediction {
  id: string;
  label: "Phishing" | "Legitimate";
  confidence: number;
  phishing_prob: number;
  model_name: string;
  latency_ms: number;
  created_at: string;
}

export interface ModelMetrics {
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  auc_roc: number;
  fpr: number;
}

export interface MetricsResponse {
  models: Record<string, ModelMetrics>;
  best_model: string;
  test_samples: number;
  top_features: { name: string; gain: number }[];
}

export const FEATURE_LABELS: Record<keyof FeatureInput, string> = {
  having_IP_Address: "IP Address in URL",
  URL_Length: "URL Length",
  Shortining_Service: "URL Shortening Service",
  having_At_Symbol: "@ Symbol in URL",
  double_slash_redirecting: "Double Slash Redirect",
  Prefix_Suffix: "Prefix/Suffix in Domain",
  having_Sub_Domain: "Sub-Domain Depth",
  SSLfinal_State: "SSL Certificate State",
  Domain_registeration_length: "Domain Registration Length",
  Favicon: "Favicon Source",
  port: "Non-Standard Port",
  HTTPS_token: "HTTPS Token in Domain",
  Request_URL: "Request URL Ratio",
  URL_of_Anchor: "Anchor URL Ratio",
  Links_in_tags: "Links in Tags",
  SFH: "Server Form Handler",
  Submitting_to_email: "Submits to Email",
  Abnormal_URL: "Abnormal URL",
  Redirect: "Redirect Count",
  age_of_domain: "Domain Age",
  DNSRecord: "DNS Record",
  web_traffic: "Web Traffic Rank",
  Page_Rank: "Page Rank",
  Google_Index: "Google Indexed",
  Links_pointing_to_page: "Inbound Links",
  Statistical_report: "Statistical Report Flag",
};