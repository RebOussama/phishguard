// PhishGuard — Stat Card Component
import clsx from "clsx";
import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string | number;
  sub?: string;
  icon: LucideIcon;
  color?: "brand" | "red" | "green" | "yellow";
  trend?: number;
}

const colorMap = {
  brand: { bg: "bg-blue-50", icon: "text-brand", border: "border-blue-100" },
  red: { bg: "bg-red-50", icon: "text-red-600", border: "border-red-100" },
  green: { bg: "bg-green-50", icon: "text-green-600", border: "border-green-100" },
  yellow: { bg: "bg-yellow-50", icon: "text-yellow-600", border: "border-yellow-100" },
};

export default function StatCard({ title, value, sub, icon: Icon, color = "brand", trend }: StatCardProps) {
  const c = colorMap[color];
  return (
    <div className={clsx("card border", c.border)}>
      <div className="flex items-start justify-between mb-3">
        <div className={clsx("p-2 rounded-lg", c.bg)}>
          <Icon size={20} className={c.icon} />
        </div>
        {trend !== undefined && (
          <span className={clsx("text-xs font-semibold", trend >= 0 ? "text-red-500" : "text-green-500")}>{trend >= 0 ? "▲" : "▼"} {Math.abs(trend)}%</span>
        )}
      </div>
      <p className="text-2xl font-bold text-gray-900">{value}</p>
      <p className="text-sm font-medium text-gray-500 mt-0.5">{title}</p>
      {sub && <p className="text-xs text-gray-400 mt-1">{sub}</p>}
    </div>
  );
}