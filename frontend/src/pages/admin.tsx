// PhishGuard — Admin Page
import { useState } from "react";
import { Shield, RefreshCcw } from "lucide-react";
import { triggerRetrain } from "@/lib/api";

export default function AdminPage() {
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleRetrain() {
    setLoading(true);
    setStatus(null);
    try {
      const response = await triggerRetrain();
      setStatus(`Queued job ${response.job_id}`);
    } catch (exception: any) {
      setStatus(exception?.response?.data?.detail ?? "Retrain request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Admin Console</h1>
        <p className="text-gray-500 mt-1">Trigger retraining and manage production controls.</p>
      </div>

      <div className="card space-y-4">
        <div className="flex items-center gap-2 text-gray-700 font-semibold">
          <Shield size={18} className="text-brand" /> Model Operations
        </div>
        <p className="text-sm text-gray-600">Retraining will queue a background job on the API. The endpoint accepts the admin API key.</p>
        <button className="btn-primary inline-flex items-center gap-2" onClick={handleRetrain} disabled={loading}>
          <RefreshCcw size={16} className={loading ? "animate-spin" : ""} /> {loading ? "Queuing..." : "Trigger Retrain"}
        </button>
        {status && <p className="text-sm text-gray-600">{status}</p>}
      </div>
    </div>
  );
}