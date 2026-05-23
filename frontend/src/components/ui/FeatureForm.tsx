// PhishGuard — Feature Input Form (all 26 features)
import { useState } from "react";
import type { FeatureInput, UrlScanResponse } from "@/types";
import { FEATURE_LABELS } from "@/types";
import { scanUrl } from "@/lib/api";

type FeatureValue = -1 | 0 | 1;

const DEFAULT_FEATURES: FeatureInput = {
  having_IP_Address: 1, URL_Length: 1, Shortining_Service: 1,
  having_At_Symbol: 1, double_slash_redirecting: 1, Prefix_Suffix: 1,
  having_Sub_Domain: 1, SSLfinal_State: 1, Domain_registeration_length: 1,
  Favicon: 1, port: 1, HTTPS_token: 1, Request_URL: 1, URL_of_Anchor: 1,
  Links_in_tags: 1, SFH: 1, Submitting_to_email: 1, Abnormal_URL: 1,
  Redirect: 0, age_of_domain: 1, DNSRecord: 1, web_traffic: 1,
  Page_Rank: 1, Google_Index: 1, Links_pointing_to_page: 0, Statistical_report: 1,
};

const PHISHING_EXAMPLE: FeatureInput = {
  having_IP_Address: -1, URL_Length: -1, Shortining_Service: -1,
  having_At_Symbol: -1, double_slash_redirecting: -1, Prefix_Suffix: -1,
  having_Sub_Domain: -1, SSLfinal_State: -1, Domain_registeration_length: -1,
  Favicon: -1, port: -1, HTTPS_token: -1, Request_URL: -1, URL_of_Anchor: -1,
  Links_in_tags: -1, SFH: -1, Submitting_to_email: -1, Abnormal_URL: -1,
  Redirect: 0, age_of_domain: -1, DNSRecord: -1, web_traffic: -1,
  Page_Rank: -1, Google_Index: -1, Links_pointing_to_page: 0, Statistical_report: -1,
};

interface Props {
  onSubmit: (features: FeatureInput, model: string, threshold: number) => void;
  onScanComplete?: (response: UrlScanResponse) => void;
  loading: boolean;
}

const VALUE_OPTS = [
  { value: "1", label: "1 — Legitimate" },
  { value: "0", label: "0 — Suspicious" },
  { value: "-1", label: "-1 — Phishing" },
];

export default function FeatureForm({ onSubmit, onScanComplete, loading }: Props) {
  const [features, setFeatures] = useState<FeatureInput>({ ...DEFAULT_FEATURES });
  const [model, setModel] = useState("xgboost");
  const [threshold, setThreshold] = useState(0.5);
  const [url, setUrl] = useState("");
  const [analyzing, setAnalyzing] = useState(false);

  const setFeature = (key: keyof FeatureInput, val: string) => {
    setFeatures((prev) => ({ ...prev, [key]: Number(val) as FeatureValue }));
  };

  const analyzeUrl = async (raw: string) => {
    try {
      setAnalyzing(true);
      const response = await scanUrl(raw, model, threshold);
      setFeatures({ ...response.features });
      onScanComplete?.(response);
    } catch (err) {
      console.error("URL scan failed:", err);
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex gap-3">
        <button className="btn-secondary text-sm" onClick={() => setFeatures({ ...DEFAULT_FEATURES })}>
          Fill Legitimate Example
        </button>
        <button className="btn-secondary text-sm" onClick={() => setFeatures({ ...PHISHING_EXAMPLE })}>
          Fill Phishing Example
        </button>
        <div className="ml-auto flex items-center gap-2">
          <input
            className="input text-sm"
            placeholder="Paste URL to scan"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
          />
          <button
            className="btn-secondary text-sm"
            onClick={() => analyzeUrl(url)}
            disabled={!url || analyzing}
          >
            {analyzing ? 'Scanning...' : 'Scan URL'}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1 uppercase tracking-wide">Model</label>
          <select className="select" value={model} onChange={(e) => setModel(e.target.value)}>
            <option value="xgboost">XGBoost (Best Accuracy — 97.7%)</option>
            <option value="random_forest">Random Forest (97.4%)</option>
            <option value="xgboost_lowfpr">XGBoost Low FPR (FPR 0.8%)</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1 uppercase tracking-wide">
            Decision Threshold: <span className="text-brand font-bold">{threshold}</span>
          </label>
          <input
            type="range"
            min="0.1"
            max="0.9"
            step="0.05"
            value={threshold}
            onChange={(e) => setThreshold(Number(e.target.value))}
            className="w-full accent-brand"
          />
          <div className="flex justify-between text-xs text-gray-400 mt-0.5">
            <span>0.1 (catch more)</span>
            <span>0.9 (less FP)</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        {(Object.keys(FEATURE_LABELS) as (keyof FeatureInput)[]).map((key) => (
          <div key={key}>
            <label className="block text-xs text-gray-500 mb-1 truncate" title={FEATURE_LABELS[key]}>
              {FEATURE_LABELS[key]}
            </label>
            <select className="select text-xs" value={String(features[key])} onChange={(e) => setFeature(key, e.target.value)}>
              {VALUE_OPTS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        ))}
      </div>

      <button className="btn-primary w-full py-3 text-base" onClick={() => onSubmit(features, model, threshold)} disabled={loading}>
        {loading ? "Analyzing..." : "Run Phishing Detection"}
      </button>
    </div>
  );
}