"use client";

import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";
import { EmptyState, ErrorState } from "@/components/ui";
import { api, BenchmarkRunResponse } from "@/lib/api";

export default function BenchmarksPage() {
  const [provider, setProvider] = useState("nvidia");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BenchmarkRunResponse | null>(null);

  const handleRun = async () => {
    setRunning(true);
    setError(null);
    try {
      const modelsRes = await api.models();
      const first = modelsRes.models.find((m) => m.provider === provider);
      const res = await api.runBenchmark(provider, first?.model_id);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Benchmark failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <DashboardLayout title="Benchmark Center" subtitle="Policy Comparison">
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#272D45] bg-[#101424] p-4">
          <div className="text-xs text-[#9298AC]">
            Compare static, deterministic, and adaptive routing on{" "}
            <span className="text-[#F3F4F6]">routex-core-eval</span>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="rounded border border-[#272D45] bg-[#080A12] px-3 py-1.5 text-xs text-[#F3F4F6]"
            >
              <option value="nvidia">Baseline: NVIDIA</option>
              <option value="groq">Baseline: Groq</option>
              <option value="openai">Baseline: OpenAI</option>
              <option value="gemini">Baseline: Gemini</option>
              <option value="anthropic">Baseline: Anthropic</option>
            </select>
            <button
              onClick={handleRun}
              disabled={running}
              className="rounded-md bg-[#7957FF] px-4 py-1.5 text-xs font-semibold text-white hover:bg-[#6842FF] disabled:opacity-50"
            >
              {running ? "Running..." : "Run Benchmark"}
            </button>
          </div>
        </div>

        {error && <ErrorState message={error} />}

        {!result ? (
          <EmptyState message="Click Run Benchmark to compare policies." />
        ) : (
          <div className="overflow-x-auto rounded-lg border border-[#272D45] bg-[#101424]">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#272D45] text-[#9298AC]">
                <tr>
                  <th className="px-4 py-3">Strategy</th>
                  <th className="px-4 py-3">Pass Rate</th>
                  <th className="px-4 py-3">Avg Quality</th>
                  <th className="px-4 py-3">Avg Latency</th>
                  <th className="px-4 py-3">Total Cost</th>
                  <th className="px-4 py-3">Success / Pricing</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#272D45]/60 tabular-nums">
                {[result.baseline, result.routed, ...(result.adaptive ? [result.adaptive] : [])].map((row) => (
                  <tr key={row.policy_name}>
                    <td className="px-4 py-3 text-[#F3F4F6]">
                      {row.policy_name}
                    </td>
                    <td className="px-4 py-3 text-[#22C55E]">
                      {(row.pass_rate * 100).toFixed(1)}%
                    </td>
                    <td className="px-4 py-3 text-[#36CFFF]">
                      {(row.avg_quality_score * 100).toFixed(1)}%
                    </td>
                    <td className="px-4 py-3 text-[#F3F4F6]">
                      {row.avg_latency_ms} ms
                    </td>
                    <td className="px-4 py-3 text-[#F3F4F6]">
                      ${row.total_cost_usd}
                    </td>
                    <td className="px-4 py-3 text-[#9298AC]">
                      {row.successful_requests ?? row.sample_size - row.failures}/{row.sample_size} · {((row.pricing_coverage ?? 0) * 100).toFixed(0)}% priced
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
