// PhishGuard — Feedback Page
import { useState } from "react";
import { MessageSquare, Send } from "lucide-react";
import { submitFeedback } from "@/lib/api";

export default function FeedbackPage() {
  const [predictionId, setPredictionId] = useState("");
  const [analystLabel, setAnalystLabel] = useState<"Phishing" | "Legitimate">("Legitimate");
  const [reason, setReason] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit() {
    setLoading(true);
    setStatus(null);
    try {
      const response = await submitFeedback(predictionId, analystLabel, reason || undefined);
      setStatus(`Saved feedback ${response.feedback_id}`);
    } catch (exception: any) {
      setStatus(exception?.response?.data?.detail ?? "Feedback submission failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analyst Feedback</h1>
        <p className="text-gray-500 mt-1">Record corrections for retraining and review.</p>
      </div>

      <div className="card space-y-4">
        <div className="flex items-center gap-2 text-gray-700 font-semibold">
          <MessageSquare size={18} className="text-brand" /> Submit feedback
        </div>
        <div className="space-y-3">
          <div>
            <label className="block text-xs font-semibold text-gray-500 mb-1 uppercase tracking-wide">Prediction ID</label>
            <input className="input" value={predictionId} onChange={(event) => setPredictionId(event.target.value)} placeholder="Paste the request or prediction ID" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 mb-1 uppercase tracking-wide">Analyst Label</label>
            <select className="select" value={analystLabel} onChange={(event) => setAnalystLabel(event.target.value as "Phishing" | "Legitimate")}>
              <option value="Legitimate">Legitimate</option>
              <option value="Phishing">Phishing</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 mb-1 uppercase tracking-wide">Reason</label>
            <textarea className="input min-h-28 resize-y" value={reason} onChange={(event) => setReason(event.target.value)} placeholder="Optional explanation for the correction" />
          </div>
        </div>
        <button className="btn-primary inline-flex items-center gap-2" disabled={loading || !predictionId.trim()} onClick={handleSubmit}>
          <Send size={16} /> {loading ? "Saving..." : "Submit Feedback"}
        </button>
        {status && <p className="text-sm text-gray-600">{status}</p>}
      </div>
    </div>
  );
}