// PhishGuard — Single URL Prediction Page
import { useState } from "react";
import { Shield } from "lucide-react";
import FeatureForm from "@/components/ui/FeatureForm";
import { DetectionBadge, ConfidenceGauge, FeaturePanel } from "@/components/ui/DetectionResult";
import { predict } from "@/lib/api";
import type { FeatureInput, PredictResponse, UrlScanResponse } from "@/types";

export default function PredictPage() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(features: FeatureInput, model: string, threshold: number) {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const response = await predict(features, model, threshold);
      setResult(response);
    } catch (exception: any) {
      setError(exception?.response?.data?.detail ?? "Prediction failed. Check API connection.");
    } finally {
      setLoading(false);
    }
  }

  function handleScanComplete(response: UrlScanResponse) {
    setError(null);
    setLoading(false);
    setResult({ request_id: response.request_id, timestamp: response.timestamp, result: response.result });
  }

  return (
    <div className="max-w-6xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Single URL Scanner</h1>
        <p className="text-gray-500 mt-1">Configure 26 URL features and run the phishing classifier.</p>
      </div>

      <div className="grid grid-cols-5 gap-6">
        <div className="col-span-3 card">
          <h2 className="text-base font-semibold text-gray-700 mb-4 flex items-center gap-2">
            <Shield size={18} className="text-brand" /> Feature Configuration
          </h2>
          <FeatureForm onSubmit={handleSubmit} onScanComplete={handleScanComplete} loading={loading} />
        </div>

        <div className="col-span-2 space-y-4">
          <div className="card">
            <h2 className="text-base font-semibold text-gray-700 mb-4">Detection Result</h2>
            {error && <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm mb-4">{error}</div>}
            {!result && !loading && !error && (
              <p className="text-gray-400 text-sm text-center py-8">Fill in the features and click<br />"Run Phishing Detection"</p>
            )}
            {(result || loading) && (
              <div className="space-y-6">
                <div className="flex flex-col items-center gap-4">
                  <DetectionBadge result={result?.result} loading={loading} />
                  {result && <ConfidenceGauge value={result.result.confidence} isPhishing={result.result.label_code === 0} />}
                </div>
                {result && <FeaturePanel topFeatures={result.result.top_features} />}
              </div>
            )}
          </div>

          {result && (
            <div className="card text-xs text-gray-500 space-y-1">
              <p><span className="font-semibold">Request ID:</span> <span className="font-mono">{result.request_id.slice(0, 18)}…</span></p>
              <p><span className="font-semibold">Model:</span> {result.result.model_version}</p>
              <p><span className="font-semibold">Threshold:</span> {result.result.threshold_used}</p>
              <p><span className="font-semibold">Latency:</span> {result.result.latency_ms} ms</p>
              <p><span className="font-semibold">Phishing Prob:</span> {(result.result.phishing_probability * 100).toFixed(2)}%</p>
              <p><span className="font-semibold">Timestamp:</span> {new Date(result.timestamp).toLocaleString()}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}