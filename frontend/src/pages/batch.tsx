// PhishGuard — Batch Scan Page (URL paste/upload)
import { useState } from "react";
import { Upload, Download, AlertCircle } from "lucide-react";
import { batchPredict, scanUrl } from "@/lib/api";
import type { FeatureInput, PredictionResult, UrlScanResponse } from "@/types";

interface BatchRow {
  index: number;
  url?: string;
  result?: PredictionResult;
  error?: string;
}

function parseInput(text: string): { mode: "urls"; urls: string[] } | { mode: "features"; rows: FeatureInput[] } {
  const lines = text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  if (lines.length === 0) {
    throw new Error("Paste URLs or CSV data first");
  }

  const firstLine = lines[0];
  const featureHeaders = [
    "having_IP_Address",
    "URL_Length",
    "Shortining_Service",
    "having_At_Symbol",
    "double_slash_redirecting",
    "Prefix_Suffix",
    "having_Sub_Domain",
    "SSLfinal_State",
    "Domain_registeration_length",
    "Favicon",
    "port",
    "HTTPS_token",
    "Request_URL",
    "URL_of_Anchor",
    "Links_in_tags",
    "SFH",
    "Submitting_to_email",
    "Abnormal_URL",
    "Redirect",
    "age_of_domain",
    "DNSRecord",
    "web_traffic",
    "Page_Rank",
    "Google_Index",
    "Links_pointing_to_page",
    "Statistical_report",
  ];

  if (!firstLine.includes(",") && lines.every((line) => /^https?:\/\//i.test(line))) {
    return { mode: "urls", urls: lines };
  }

  if (lines.length < 2) {
    throw new Error("CSV must have a header row and at least one data row");
  }

  const headers = firstLine.split(",").map((header) => header.trim());
  const isFeatureCsv = featureHeaders.every((header) => headers.includes(header));
  if (!isFeatureCsv) {
    throw new Error("Paste one URL per line, or use a full feature CSV with the expected headers");
  }

  const rows = lines.slice(1).map((line) => {
    const values = line.split(",").map((value) => parseInt(value.trim(), 10) as -1 | 0 | 1);
    const row: Record<string, number> = {};
    headers.forEach((header, index) => {
      row[header] = values[index] ?? 0;
    });
    return row as unknown as FeatureInput;
  });

  return { mode: "features", rows };
}

function exportCSV(results: BatchRow[]) {
  const header = "index,label,confidence,phishing_probability,latency_ms";
  const rows = results
    .filter((row) => row.result)
    .map((row) => `${row.index},${row.result!.label},${row.result!.confidence},${row.result!.phishing_probability},${row.result!.latency_ms}`);
  const csv = [header, ...rows].join("\n");
  const blob = new Blob([csv], { type: "text/csv" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "phishguard_results.csv";
  anchor.click();
}

export default function BatchPage() {
  const [csvText, setCsvText] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<BatchRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<{ total: number; phishing: number; legit: number } | null>(null);

  async function handleRun() {
    setError(null);
    setResults([]);
    setSummary(null);
    try {
      const parsed = parseInput(csvText);
      const totalItems = parsed.mode === "urls" ? parsed.urls.length : parsed.rows.length;
      if (totalItems > 1000) {
        throw new Error("Max 1000 rows per batch");
      }
      setLoading(true);
      if (parsed.mode === "urls") {
        const settled = await Promise.allSettled(parsed.urls.map((url) => scanUrl(url)));
        const rows: BatchRow[] = settled.map((entry, index) => {
          if (entry.status === "fulfilled") {
            const response = entry.value as UrlScanResponse;
            return { index: index + 1, url: parsed.urls[index], result: response.result };
          }
          return { index: index + 1, url: parsed.urls[index], error: entry.reason?.message ?? "Scan failed" };
        });
        const phishing = rows.filter((row) => row.result?.label === "Phishing").length;
        const legit = rows.filter((row) => row.result?.label === "Legitimate").length;
        setResults(rows);
        setSummary({ total: rows.length, phishing, legit });
      } else {
        const response = await batchPredict(parsed.rows.map((feature) => ({ features: feature })));
        const rows: BatchRow[] = response.results.map((result, index) => ({ index: index + 1, result }));
        setResults(rows);
        setSummary({ total: response.total, phishing: response.phishing_count, legit: response.legitimate_count });
      }
    } catch (exception: any) {
      setError(exception?.message ?? "Batch scan failed");
    } finally {
      setLoading(false);
    }
  }

  const SAMPLE_CSV = `having_IP_Address,URL_Length,Shortining_Service,having_At_Symbol,double_slash_redirecting,Prefix_Suffix,having_Sub_Domain,SSLfinal_State,Domain_registeration_length,Favicon,port,HTTPS_token,Request_URL,URL_of_Anchor,Links_in_tags,SFH,Submitting_to_email,Abnormal_URL,Redirect,age_of_domain,DNSRecord,web_traffic,Page_Rank,Google_Index,Links_pointing_to_page,Statistical_report
-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,0,-1,-1,-1,-1,-1,0,-1
1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,0,1`;

  const SAMPLE_URLS = `https://example.com
https://www.wikipedia.org
https://www.google.com`;

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Batch URL Scanner</h1>
        <p className="text-gray-500 mt-1">Paste one URL per line, or use a feature CSV if you already have encoded rows.</p>
      </div>

      <div className="card space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-gray-700 flex items-center gap-2">
            <Upload size={18} className="text-brand" /> URL Input
          </h2>
          <button className="btn-secondary text-xs" onClick={() => setCsvText(SAMPLE_URLS)}>
            Load Sample URLs
          </button>
        </div>
        <textarea className="input font-mono text-xs h-40 resize-y" placeholder="Paste URLs here, one per line…" value={csvText} onChange={(event) => setCsvText(event.target.value)} />
        <div className="flex gap-3">
          <button className="btn-primary flex-1" onClick={handleRun} disabled={loading || !csvText.trim()}>
            {loading ? "Scanning…" : "Run Batch Scan"}
          </button>
          {results.length > 0 && (
            <button className="btn-secondary flex items-center gap-2" onClick={() => exportCSV(results)}>
              <Download size={16} /> Export CSV
            </button>
          )}
        </div>
        {error && (
          <div className="flex items-center gap-2 bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">
            <AlertCircle size={16} /> {error}
          </div>
        )}
      </div>

      {summary && (
        <div className="grid grid-cols-3 gap-4">
          {[
            { label: "Total Scanned", value: summary.total, cls: "text-brand" },
            { label: "Phishing", value: summary.phishing, cls: "text-red-600" },
            { label: "Legitimate", value: summary.legit, cls: "text-green-600" },
          ].map((item) => (
            <div key={item.label} className="card text-center">
              <p className={`text-3xl font-bold ${item.cls}`}>{item.value}</p>
              <p className="text-sm text-gray-500 mt-1">{item.label}</p>
            </div>
          ))}
        </div>
      )}

      {results.length > 0 && (
        <div className="card overflow-x-auto">
          <h2 className="text-base font-semibold text-gray-700 mb-4">Results</h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs font-semibold text-gray-500 uppercase border-b border-gray-100">
                <th className="pb-3 pr-4">#</th>
                <th className="pb-3 pr-4">URL</th>
                <th className="pb-3 pr-4">Label</th>
                <th className="pb-3 pr-4">Confidence</th>
                <th className="pb-3 pr-4">Phishing Prob</th>
                <th className="pb-3">Latency (ms)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {results.map((row) => (
                <tr key={row.index} className="hover:bg-gray-50">
                  <td className="py-2 pr-4 text-gray-400">{row.index}</td>
                  <td className="py-2 pr-4 max-w-xl truncate text-gray-500">{row.url ?? "—"}</td>
                  <td className="py-2 pr-4">
                    {row.result && <span className={row.result.label === "Phishing" ? "badge-phishing" : "badge-legitimate"}>{row.result.label}</span>}
                    {row.error && <span className="text-red-500 text-xs">{row.error}</span>}
                  </td>
                  <td className="py-2 pr-4 font-semibold">{row.result ? `${(row.result.confidence * 100).toFixed(1)}%` : "—"}</td>
                  <td className="py-2 pr-4">{row.result ? `${(row.result.phishing_probability * 100).toFixed(2)}%` : "—"}</td>
                  <td className="py-2">{row.result?.latency_ms?.toFixed(1) ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}