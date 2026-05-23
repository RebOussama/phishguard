// PhishGuard — Detection Result Badge + Confidence Gauge
import { ShieldAlert, ShieldCheck, Loader2 } from "lucide-react";
import type { PredictionResult } from "@/types";

interface Props {
  result?: PredictionResult | null;
  loading?: boolean;
}

export function DetectionBadge({ result, loading }: Props) {
  if (loading) {
    return (
      <div className="flex items-center gap-2 px-4 py-2 rounded-full bg-gray-100 text-gray-500 font-semibold text-sm w-fit">
        <Loader2 size={16} className="animate-spin" />
        Analyzing...
      </div>
    );
  }

  if (!result) {
    return null;
  }

  const isPhishing = result.label_code === 0;
  return (
    <div className={isPhishing ? "badge-phishing" : "badge-legitimate"}>
      {isPhishing ? <ShieldAlert size={16} /> : <ShieldCheck size={16} />}
      {result.label}
      <span className="ml-1 opacity-70">{(result.confidence * 100).toFixed(1)}%</span>
    </div>
  );
}

export function ConfidenceGauge({ value, isPhishing }: { value: number; isPhishing: boolean }) {
  const pct = Math.round(value * 100);
  const radius = 52;
  const circ = 2 * Math.PI * radius;
  const dash = (pct / 100) * circ;
  const color = isPhishing ? "#991b1b" : "#065f46";

  return (
    <div className="flex flex-col items-center gap-2">
      <svg width="120" height="120" viewBox="0 0 120 120">
        <circle cx="60" cy="60" r={radius} fill="none" stroke="#e5e7eb" strokeWidth="10" />
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeDasharray={`${dash} ${circ}`}
          strokeLinecap="round"
          transform="rotate(-90 60 60)"
          style={{ transition: "stroke-dasharray 0.6s ease" }}
        />
        <text x="60" y="65" textAnchor="middle" fontSize="22" fontWeight="700" fill={color}>
          {pct}%
        </text>
      </svg>
      <p className="text-xs text-gray-500 font-medium">
        {isPhishing ? "Phishing Probability" : "Legitimate Confidence"}
      </p>
    </div>
  );
}

export function FeaturePanel({ topFeatures }: { topFeatures: Record<string, number> }) {
  const labels: Record<string, string> = {
    SSLfinal_State: "SSL Certificate",
    URL_of_Anchor: "Anchor URLs",
    Prefix_Suffix: "Domain Prefix/Suffix",
    SFH: "Server Form Handler",
    web_traffic: "Web Traffic Rank",
  };

  const riskLabel: Record<number, { text: string; cls: string }> = {
    [-1]: { text: "Risky", cls: "text-red-600 bg-red-50" },
    [0]: { text: "Suspicious", cls: "text-yellow-600 bg-yellow-50" },
    [1]: { text: "Safe", cls: "text-green-600 bg-green-50" },
  };

  return (
    <div className="space-y-2">
      <p className="text-sm font-semibold text-gray-700 mb-3">Top Feature Signals</p>
      {Object.entries(topFeatures).map(([key, val]) => {
        const risk = riskLabel[val as -1 | 0 | 1];
        return (
          <div key={key} className="flex items-center justify-between py-1.5 border-b border-gray-100 last:border-0">
            <span className="text-sm text-gray-600">{labels[key] ?? key}</span>
            <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${risk.cls}`}>{risk.text}</span>
          </div>
        );
      })}
    </div>
  );
}