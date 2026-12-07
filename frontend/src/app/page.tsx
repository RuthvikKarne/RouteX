"use client";

import { useEffect, useState } from "react";
import {
  api,
  AnalyticsOverview,
  BenchmarkRunResponse,
  ChatCompletionResponse,
  EvaluationResult,
  ModelSpec,
  ProviderSummary,
  RequestRecord,
  RoutingDecision,
  RoutingPolicyInfo,
} from "@/lib/api";

type Tab = "overview" | "playground" | "models" | "requests" | "evaluations" | "policies";

export default function Home() {
  const [tab, setTab] = useState<Tab>("overview");
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [models, setModels] = useState<ModelSpec[]>([]);
  const [providers, setProviders] = useState<ProviderSummary[]>([]);
  const [requests, setRequests] = useState<RequestRecord[]>([]);
  const [evaluations, setEvaluations] = useState<EvaluationResult[]>([]);
  const [policies, setPolicies] = useState<RoutingPolicyInfo[]>([]);
  const [benchmark, setBenchmark] = useState<BenchmarkRunResponse | null>(null);
  const [runningBenchmark, setRunningBenchmark] = useState(false);
  const [backendError, setBackendError] = useState<string | null>(null);

  const [prompt, setPrompt] = useState(
    "Write a Python function to validate a JSON schema."
  );
  const [providerFilter, setProviderFilter] = useState<string>("auto");
  const [preview, setPreview] = useState<RoutingDecision | null>(null);
  const [completion, setCompletion] = useState<ChatCompletionResponse | null>(
    null
  );
  const [loadingPlay, setLoadingPlay] = useState(false);
  const [playError, setPlayError] = useState<string | null>(null);

  const loadDashboard = async () => {
    try {
      setBackendError(null);
      const [ov, mod, prov, reqs, evals, pols] = await Promise.all([
        api.overview(),
        api.models(),
        api.providers(),
        api.requests(),
        api.evaluations(),
        api.policies(),
      ]);
      setOverview(ov);
      setModels(mod.models);
      setProviders(prov);
      setRequests(reqs);
      setEvaluations(evals);
      setPolicies(pols);
    } catch (err) {
      setBackendError(
        err instanceof Error ? err.message : "Failed to reach RouteX backend"
      );
    }
  };

  useEffect(() => {
    void loadDashboard();
  }, []);

  const handleRunBenchmark = async () => {
    setRunningBenchmark(true);
    setBackendError(null);
    try {
      const res = await api.runBenchmark();
      setBenchmark(res);
    } catch (err) {
      setBackendError(
        err instanceof Error ? err.message : "Benchmark run failed"
      );
    } finally {
      setRunningBenchmark(false);
    }
  };

  const handlePreview = async () => {
    setLoadingPlay(true);
    setPlayError(null);
    try {
      const allowed = providerFilter === "auto" ? undefined : [providerFilter];
      const res = await api.previewRoute(prompt, allowed);
      setPreview(res);
    } catch (err) {
      setPlayError(err instanceof Error ? err.message : "Preview failed");
    } finally {
      setLoadingPlay(false);
    }
  };

  const handleComplete = async () => {
    setLoadingPlay(true);
    setPlayError(null);
    try {
      const allowed = providerFilter === "auto" ? undefined : [providerFilter];
      const res = await api.completeChat(prompt, allowed);
      setCompletion(res);
      setPreview(res.routing_decision);
      await loadDashboard();
    } catch (err) {
      setPlayError(err instanceof Error ? err.message : "Completion failed");
    } finally {
      setLoadingPlay(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/70 px-6 py-4">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-white">
              RouteX
            </h1>
            <p className="text-xs text-slate-400">
              Adaptive LLM Gateway &amp; LLMOps Control Plane
            </p>
          </div>
          <nav className="flex gap-2">
            {(
              [
                ["overview", "Overview"],
                ["playground", "AI Playground"],
                ["models", "Models & Providers"],
                ["requests", "Request History"],
                ["evaluations", "Evaluations"],
                ["policies", "Policies"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                onClick={() => setTab(key)}
                className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                  tab === key
                    ? "bg-sky-600 text-white"
                    : "text-slate-300 hover:bg-slate-800"
                }`}
              >
                {label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-8">
        {backendError && (
          <div className="mb-6 rounded-lg border border-amber-800/60 bg-amber-950/40 p-4 text-sm text-amber-200">
            Backend unreachable ({backendError}). Start FastAPI on{" "}
            <code className="text-amber-100">localhost:8000</code> to view live
            telemetry.
          </div>
        )}

        {tab === "overview" && (
          <section className="space-y-6">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <MetricCard
                label="Total Requests"
                value={overview ? String(overview.total_requests) : "—"}
              />
              <MetricCard
                label="Total LLM Cost"
                value={
                  overview
                    ? `$${Number(overview.total_cost_usd).toFixed(6)}`
                    : "—"
                }
              />
              <MetricCard
                label="Avg Latency"
                value={overview ? `${overview.avg_latency_ms} ms` : "—"}
              />
              <MetricCard
                label="Success Rate"
                value={
                  overview
                    ? `${(overview.success_rate * 100).toFixed(1)}%`
                    : "—"
                }
              />
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-5">
              <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
                Provider Health
              </h2>
              {providers.length === 0 ? (
                <p className="text-sm text-slate-500">No providers loaded.</p>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  {providers.map((p) => (
                    <div
                      key={p.name}
                      className="rounded-md border border-slate-800 bg-slate-950/60 p-3"
                    >
                      <div className="font-medium capitalize text-white">
                        {p.name}
                      </div>
                      <div className="text-xs text-slate-400">
                        {p.healthy_models_count} / {p.models_count} models
                        healthy
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        )}

        {tab === "playground" && (
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="space-y-4 rounded-lg border border-slate-800 bg-slate-900/50 p-5">
              <h2 className="text-base font-semibold text-white">
                AI Playground
              </h2>
              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                rows={5}
                className="w-full rounded-md border border-slate-700 bg-slate-950 p-3 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
                placeholder="Enter your prompt..."
              />
              <div className="flex flex-wrap items-center gap-3">
                <select
                  value={providerFilter}
                  onChange={(e) => setProviderFilter(e.target.value)}
                  className="rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
                >
                  <option value="auto">Auto-Route (All Providers)</option>
                  <option value="openai">OpenAI Only</option>
                  <option value="gemini">Gemini Only</option>
                  <option value="anthropic">Anthropic Only</option>
                </select>
                <button
                  onClick={handlePreview}
                  disabled={loadingPlay}
                  className="rounded-md border border-slate-700 bg-slate-800 px-4 py-2 text-sm font-medium text-slate-200 hover:bg-slate-700 disabled:opacity-50"
                >
                  Preview Route
                </button>
                <button
                  onClick={handleComplete}
                  disabled={loadingPlay}
                  className="rounded-md bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-500 disabled:opacity-50"
                >
                  {loadingPlay ? "Running..." : "Send Completion"}
                </button>
              </div>
              {playError && (
                <div className="rounded-md border border-rose-800 bg-rose-950/40 p-3 text-xs text-rose-200">
                  {playError}
                </div>
              )}
            </div>

            <div className="space-y-4 rounded-lg border border-slate-800 bg-slate-900/50 p-5">
              <h2 className="text-base font-semibold text-white">
                Routing Decision &amp; Response
              </h2>
              {preview ? (
                <div className="space-y-3 text-sm">
                  <div className="rounded-md border border-slate-800 bg-slate-950/60 p-3">
                    <div className="font-medium text-sky-400">
                      {preview.selected_provider} / {preview.selected_model}
                    </div>
                    <div className="mt-1 text-xs text-slate-400">
                      Task: {preview.task_category} | Complexity:{" "}
                      {preview.complexity_score} | Policy: {preview.policy_id}@
                      {preview.policy_version}
                    </div>
                    <p className="mt-2 text-xs text-slate-300">
                      {preview.explanation}
                    </p>
                  </div>
                  {completion && (
                    <div className="rounded-md border border-slate-800 bg-slate-950/60 p-3">
                      <div className="mb-1 text-xs text-slate-400">
                        Tokens: {completion.usage.total_tokens} | Cost: $
                        {completion.estimated_cost_usd} | Latency:{" "}
                        {completion.latency_ms.toFixed(1)} ms | Fallback:{" "}
                        {completion.fallback_used ? "Yes" : "No"}
                      </div>
                      <pre className="whitespace-pre-wrap text-xs text-slate-100">
                        {completion.content}
                      </pre>
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-sm text-slate-500">
                  Click &ldquo;Preview Route&rdquo; or &ldquo;Send
                  Completion&rdquo; to inspect routing decisions.
                </p>
              )}
            </div>
          </section>
        )}

        {tab === "models" && (
          <section className="rounded-lg border border-slate-800 bg-slate-900/50 p-5">
            <h2 className="mb-4 text-base font-semibold text-white">
              Model Registry
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="py-2 pr-4">Model</th>
                    <th className="py-2 pr-4">Provider</th>
                    <th className="py-2 pr-4">Context</th>
                    <th className="py-2 pr-4">Input $/1M</th>
                    <th className="py-2 pr-4">Output $/1M</th>
                    <th className="py-2">Latency</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {models.map((m) => (
                    <tr key={`${m.provider}:${m.model_id}`}>
                      <td className="py-2.5 pr-4 font-medium text-white">
                        {m.display_name}
                      </td>
                      <td className="py-2.5 pr-4 capitalize text-slate-300">
                        {m.provider}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-300">
                        {m.context_window.toLocaleString()}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-300">
                        ${m.input_cost_per_1m}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-300">
                        ${m.output_cost_per_1m}
                      </td>
                      <td className="py-2.5 text-slate-300">
                        {m.expected_latency_ms} ms
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {tab === "requests" && (
          <section className="rounded-lg border border-slate-800 bg-slate-900/50 p-5">
            <h2 className="mb-4 text-base font-semibold text-white">
              Request History
            </h2>
            {requests.length === 0 ? (
              <p className="text-sm text-slate-500">
                No requests recorded yet. Submit one in the AI Playground.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                    <tr>
                      <th className="py-2 pr-4">Request ID</th>
                      <th className="py-2 pr-4">Provider / Model</th>
                      <th className="py-2 pr-4">Tokens</th>
                      <th className="py-2 pr-4">Cost</th>
                      <th className="py-2">Latency</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {requests.map((r) => (
                      <tr key={r.request_id}>
                        <td className="py-2.5 pr-4 font-mono text-xs text-slate-300">
                          {r.request_id.slice(0, 8)}...
                        </td>
                        <td className="py-2.5 pr-4 text-white">
                          {r.provider} / {r.model}
                        </td>
                        <td className="py-2.5 pr-4 text-slate-300">
                          {r.input_tokens + r.output_tokens}
                        </td>
                        <td className="py-2.5 pr-4 text-slate-300">
                          ${r.estimated_cost_usd}
                        </td>
                        <td className="py-2.5 text-slate-300">
                          {r.latency_ms.toFixed(1)} ms
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        )}

        {tab === "evaluations" && (
          <section className="space-y-6">
            <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-5">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h2 className="text-base font-semibold text-white">
                    Benchmark Comparison
                  </h2>
                  <p className="text-xs text-slate-400">
                    Compare static baseline vs rule-based routing on{" "}
                    <code>routex-core-eval</code>
                  </p>
                </div>
                <button
                  onClick={handleRunBenchmark}
                  disabled={runningBenchmark}
                  className="rounded-md bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-500 disabled:opacity-50"
                >
                  {runningBenchmark ? "Running..." : "Run Benchmark"}
                </button>
              </div>
              {benchmark && (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                      <tr>
                        <th className="py-2 pr-4">Policy</th>
                        <th className="py-2 pr-4">Pass Rate</th>
                        <th className="py-2 pr-4">Avg Quality</th>
                        <th className="py-2 pr-4">Avg Latency</th>
                        <th className="py-2">Total Cost</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {[benchmark.baseline, benchmark.routed].map((row) => (
                        <tr key={row.policy_name}>
                          <td className="py-2.5 pr-4 font-medium text-white">
                            {row.policy_name}
                          </td>
                          <td className="py-2.5 pr-4 text-slate-300">
                            {(row.pass_rate * 100).toFixed(1)}%
                          </td>
                          <td className="py-2.5 pr-4 text-slate-300">
                            {(row.avg_quality_score * 100).toFixed(1)}%
                          </td>
                          <td className="py-2.5 pr-4 text-slate-300">
                            {row.avg_latency_ms} ms
                          </td>
                          <td className="py-2.5 text-slate-300">
                            ${row.total_cost_usd}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-5">
              <h2 className="mb-4 text-base font-semibold text-white">
                Evaluation Center
              </h2>
            {evaluations.length === 0 ? (
              <p className="text-sm text-slate-500">
                No evaluations recorded yet. Run evaluations via{" "}
                <code>POST /api/v1/evaluations/run</code>.
              </p>
            ) : (
              <div className="space-y-2">
                {evaluations.map((ev, idx) => (
                  <div
                    key={`${ev.item_id}-${idx}`}
                    className="flex items-center justify-between rounded-md border border-slate-800 bg-slate-950/60 p-3 text-sm"
                  >
                    <span className="font-mono text-slate-200">{ev.item_id}</span>
                    <span className="text-slate-300">
                      Score: {(ev.quality_score * 100).toFixed(0)}%
                    </span>
                    <span
                      className={
                        ev.passed ? "text-emerald-400" : "text-rose-400"
                      }
                    >
                      {ev.passed ? "PASS" : "FAIL"}
                    </span>
                  </div>
                ))}
              </div>
            )}
            </div>
          </section>
        )}

        {tab === "policies" && (
          <section className="rounded-lg border border-slate-800 bg-slate-900/50 p-5">
            <h2 className="mb-4 text-base font-semibold text-white">
              Routing Policies
            </h2>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {policies.map((p) => (
                <div
                  key={`${p.policy_id}-${p.version}`}
                  className="rounded-md border border-slate-800 bg-slate-950/60 p-4"
                >
                  <div className="font-medium text-white">{p.policy_id}</div>
                  <div className="mt-1 text-xs text-slate-400">
                    Version: {p.version} | Mode: {p.mode}
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-4">
      <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
        {label}
      </div>
      <div className="mt-2 text-2xl font-semibold text-white">{value}</div>
    </div>
  );
}
