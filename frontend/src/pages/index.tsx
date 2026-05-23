// PhishGuard — Dashboard Page
import { useQuery } from "@tanstack/react-query";
import { ShieldAlert, ShieldCheck, Activity, Zap } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from "recharts";
import StatCard from "@/components/ui/StatCard";
import { getStats, getTrend, getRecent } from "@/lib/api";
import type { RecentPrediction } from "@/types";

export default function DashboardPage() {
  const { data: stats } = useQuery({ queryKey: ["stats"], queryFn: getStats });
  const { data: trend } = useQuery({ queryKey: ["trend"], queryFn: () => getTrend(7) });
  const { data: recent } = useQuery({ queryKey: ["recent"], queryFn: () => getRecent(10) });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Security Dashboard</h1>
        <p className="text-gray-500 mt-1">Real-time phishing detection analytics</p>
      </div>

      <div className="grid grid-cols-4 gap-5">
        <StatCard title="Total Scans" value={stats?.total_predictions.toLocaleString() ?? "—"} icon={Activity} color="brand" sub="All time" />
        <StatCard title="Phishing Detected" value={stats?.phishing_detected.toLocaleString() ?? "—"} icon={ShieldAlert} color="red" sub={stats ? `${(stats.phishing_rate * 100).toFixed(1)}% of total` : ""} />
        <StatCard title="Legitimate URLs" value={stats?.legitimate_detected.toLocaleString() ?? "—"} icon={ShieldCheck} color="green" />
        <StatCard title="Avg Latency" value={stats ? `${stats.avg_latency_ms.toFixed(1)} ms` : "—"} icon={Zap} color="yellow" sub="Per prediction" />
      </div>

      <div className="card">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">Detection Trend — Last 7 Days</h2>
        {trend && trend.length > 0 ? (
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={trend} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="day" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="phishing" name="Phishing" fill="#ef4444" radius={[4, 4, 0, 0]} />
              <Bar dataKey="total" name="Total" fill="#185FA5" radius={[4, 4, 0, 0]} opacity={0.4} />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-40 flex items-center justify-center text-gray-400 text-sm">No trend data yet — run some predictions first</div>
        )}
      </div>

      <div className="card">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">Recent Predictions</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs font-semibold text-gray-500 uppercase tracking-wide border-b border-gray-100">
                <th className="pb-3 pr-4">ID</th>
                <th className="pb-3 pr-4">Result</th>
                <th className="pb-3 pr-4">Confidence</th>
                <th className="pb-3 pr-4">Model</th>
                <th className="pb-3 pr-4">Latency</th>
                <th className="pb-3">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {recent && recent.length > 0 ? recent.map((prediction: RecentPrediction) => (
                <tr key={prediction.id} className="hover:bg-gray-50 transition-colors">
                  <td className="py-2.5 pr-4 font-mono text-xs text-gray-400">{prediction.id.slice(0, 8)}…</td>
                  <td className="py-2.5 pr-4">
                    <span className={prediction.label === "Phishing" ? "badge-phishing" : "badge-legitimate"}>{prediction.label}</span>
                  </td>
                  <td className="py-2.5 pr-4 font-semibold">{(prediction.confidence * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pr-4 text-gray-500">{prediction.model_name}</td>
                  <td className="py-2.5 pr-4 text-gray-500">{prediction.latency_ms?.toFixed(1)} ms</td>
                  <td className="py-2.5 text-gray-400">{new Date(prediction.created_at).toLocaleTimeString()}</td>
                </tr>
              )) : (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-gray-400">No predictions yet</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}