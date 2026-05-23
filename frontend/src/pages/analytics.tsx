// PhishGuard — Analytics Page
import { useQuery } from "@tanstack/react-query";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, Radar, CartesianGrid,
} from "recharts";
import { getMetrics, getTrend } from "@/lib/api";

export default function AnalyticsPage() {
  const { data: metrics } = useQuery({ queryKey: ["metrics"], queryFn: getMetrics });
  const { data: trend } = useQuery({ queryKey: ["trend30"], queryFn: () => getTrend(30) });

  const xgb = metrics?.models?.xgboost;
  const rf = metrics?.models?.random_forest;
  const lowfpr = metrics?.models?.xgboost_lowfpr;

  const comparisonData = [
    { metric: "Accuracy", XGBoost: xgb?.accuracy ?? 0, RandomForest: rf?.accuracy ?? 0, "XGB LowFPR": lowfpr?.accuracy ?? 0 },
    { metric: "Precision", XGBoost: xgb?.precision ?? 0, RandomForest: rf?.precision ?? 0, "XGB LowFPR": lowfpr?.precision ?? 0 },
    { metric: "Recall", XGBoost: xgb?.recall ?? 0, RandomForest: rf?.recall ?? 0, "XGB LowFPR": lowfpr?.recall ?? 0 },
    { metric: "F1", XGBoost: xgb?.f1 ?? 0, RandomForest: rf?.f1 ?? 0, "XGB LowFPR": lowfpr?.f1 ?? 0 },
    { metric: "AUC-ROC", XGBoost: xgb?.auc_roc ?? 0, RandomForest: rf?.auc_roc ?? 0, "XGB LowFPR": lowfpr?.auc_roc ?? 0 },
  ].map((row) => ({
    ...row,
    XGBoost: Number((row.XGBoost * 100).toFixed(2)),
    RandomForest: Number((row.RandomForest * 100).toFixed(2)),
    "XGB LowFPR": Number((row["XGB LowFPR"] * 100).toFixed(2)),
  }));

  const featureData = (metrics?.top_features ?? []).map((feature) => ({
    name: feature.name.replace(/_/g, " "),
    gain: Number((feature.gain * 100).toFixed(1)),
  }));

  const radarData = xgb
    ? [
        { metric: "Accuracy", value: xgb.accuracy * 100 },
        { metric: "Precision", value: xgb.precision * 100 },
        { metric: "Recall", value: xgb.recall * 100 },
        { metric: "F1", value: xgb.f1 * 100 },
        { metric: "AUC", value: xgb.auc_roc * 100 },
        { metric: "1-FPR", value: (1 - xgb.fpr) * 100 },
      ]
    : [];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analytics & Model Performance</h1>
        <p className="text-gray-500 mt-1">Benchmarking results across XGBoost and Random Forest on 2,211 test samples.</p>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-700 mb-4">Model Comparison</h2>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-xs font-semibold text-gray-500 uppercase border-b border-gray-100">
              {["Metric", "XGBoost (Best)", "Random Forest", "XGB Low FPR"].map((header) => (
                <th key={header} className="pb-3 pr-4 text-left">{header}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {[
              ["Accuracy", xgb?.accuracy, rf?.accuracy, lowfpr?.accuracy],
              ["Precision", xgb?.precision, rf?.precision, lowfpr?.precision],
              ["Recall", xgb?.recall, rf?.recall, lowfpr?.recall],
              ["F1 Score", xgb?.f1, rf?.f1, lowfpr?.f1],
              ["AUC-ROC", xgb?.auc_roc, rf?.auc_roc, lowfpr?.auc_roc],
              ["FPR", xgb?.fpr, rf?.fpr, lowfpr?.fpr],
            ].map(([label, a, b, c]) => (
              <tr key={String(label)} className="hover:bg-gray-50">
                <td className="py-2.5 pr-4 font-medium text-gray-700">{label}</td>
                {[a, b, c].map((value, index) => (
                  <td key={index} className={`py-2.5 pr-4 font-mono font-semibold ${label === "FPR" ? "text-red-600" : "text-brand"}`}>
                    {value !== undefined ? `${(Number(value) * 100).toFixed(2)}%` : "—"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div className="card">
          <h2 className="text-base font-semibold text-gray-700 mb-4">Performance Comparison (%)</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={comparisonData} margin={{ left: -10, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
              <YAxis domain={[88, 100]} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(value: number) => `${value}%`} />
              <Bar dataKey="XGBoost" fill="#185FA5" radius={[3, 3, 0, 0]} />
              <Bar dataKey="RandomForest" fill="#f97316" radius={[3, 3, 0, 0]} />
              <Bar dataKey="XGB LowFPR" fill="#ef4444" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h2 className="text-base font-semibold text-gray-700 mb-4">XGBoost — Radar Profile</h2>
          <ResponsiveContainer width="100%" height={260}>
            <RadarChart data={radarData}>
              <PolarGrid />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 12 }} />
              <Radar name="XGBoost" dataKey="value" stroke="#185FA5" fill="#185FA5" fillOpacity={0.25} />
              <Tooltip formatter={(value: number) => `${value.toFixed(2)}%`} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-700 mb-4">Feature Importance — XGBoost (Gain %)</h2>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={featureData} layout="vertical" margin={{ left: 100, right: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis type="number" tick={{ fontSize: 11 }} unit="%" />
            <YAxis dataKey="name" type="category" tick={{ fontSize: 11 }} width={100} />
            <Tooltip formatter={(value: number) => `${value}%`} />
            <Bar dataKey="gain" fill="#BA7517" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
        <p className="text-xs text-gray-400 mt-2">Top 3 features account for ~68% of total model gain: SSLfinal_State, URL_of_Anchor, Prefix_Suffix.</p>
      </div>

      {trend && trend.length > 0 && (
        <div className="card">
          <h2 className="text-base font-semibold text-gray-700 mb-4">Detection Volume — 30 Days</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={trend} margin={{ left: -10, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="day" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="phishing" name="Phishing" fill="#ef4444" stackId="a" />
              <Bar dataKey="total" name="Legitimate" fill="#10b981" stackId="a" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}