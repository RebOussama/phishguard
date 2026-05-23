// PhishGuard — Sidebar Navigation Layout
import Link from "next/link";
import { useRouter } from "next/router";
import { Shield, BarChart2, Search, List, MessageSquare, Settings, Activity } from "lucide-react";
import clsx from "clsx";

const NAV = [
  { href: "/", label: "Dashboard", icon: BarChart2 },
  { href: "/predict", label: "Scan URL", icon: Search },
  { href: "/batch", label: "Batch Scan", icon: List },
  { href: "/analytics", label: "Analytics", icon: Activity },
  { href: "/feedback", label: "Feedback", icon: MessageSquare },
  { href: "/admin", label: "Admin", icon: Settings },
];

export default function Layout({ children }: { children: React.ReactNode }) {
  const { pathname } = useRouter();

  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      <aside className="w-60 bg-navy flex flex-col flex-shrink-0">
        <div className="flex items-center gap-3 px-6 py-5 border-b border-white/10">
          <Shield className="text-white" size={24} />
          <div>
            <p className="text-white font-bold text-lg leading-none">PhishGuard</p>
            <p className="text-blue-300 text-xs mt-0.5">Detection Platform</p>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active = pathname === href || (href !== "/" && pathname.startsWith(href));
            return (
              <Link
                key={href}
                href={href}
                className={clsx(
                  "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors",
                  active ? "bg-white/15 text-white" : "text-blue-200 hover:bg-white/10 hover:text-white"
                )}
              >
                <Icon size={18} />
                {label}
              </Link>
            );
          })}
        </nav>

        <div className="px-4 pb-5">
          <div className="bg-white/10 rounded-xl p-3">
            <p className="text-blue-200 text-xs font-medium mb-1">Active Model</p>
            <p className="text-white text-sm font-bold">XGBoost v1.0</p>
            <p className="text-green-300 text-xs mt-0.5">ACC 97.7% · AUC 0.9976</p>
          </div>
        </div>
      </aside>

      <main className="flex-1 overflow-auto">
        <div className="p-8">{children}</div>
      </main>
    </div>
  );
}