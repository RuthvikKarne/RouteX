"use client";

import { useEffect, useState } from "react";
import { SpotlightCard } from "@/components/SpotlightCard";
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

type Tab =
  | "overview"
  | "playground"
  | "models"
  | "requests"
  | "evaluations"
  | "policies";

const MODEL_COLORS = [
  "#3B82F6",
  "#10B981",
  "#F59E0B",
  "#EC4899",
  "#8B5CF6",
  "#06B6D4",
  "#EF4444",
  "#84CC16",
  "#F97316",
  "#6366F1",
  "#14B8A6",
  "#EAB308",
  "#D946EF",
  "#0EA5E9",
];

const NAV_ITEMS: { key: Tab; label: string }[] = [
  { key: "overview", label: "Overview" },
  { key: "playground", label: "Playground" },
  { key: "models", label: "Models" },
  { key: "requests", label: "Requests" },
  { key: "evaluations", label: "Evaluations" },
  { key: "policies", label: "Policies" },
];

export default function Home() {
  const [tab, setTab] = useState<Tab>("overview");
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [models, setModels] = useState<ModelSpec[]>([]);
  const [providers, setProviders] = useState<ProviderSummary[]>([]);
  const [requests, setRequests] = useState<RequestRecord[]>([]);
  const [evaluations, setEvaluations] = useState<EvaluationResult[]>([]);
  const [policies, setPolicies] = useState<RoutingPolicyInfo[]>([]);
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

  const [benchmark, setBenchmark] = useState<BenchmarkRunResponse | null>(null);
  const [runningBenchmark, setRunningBenchmark] = useState(false);
  const [hoveredModel, setHoveredModel] = useState<string | null>(null);
  const [overviewProvider, setOverviewProvider] = useState<string>("all");
  const [modelsProvider, setModelsProvider] = useState<string>("all");
  const [modelsSearch, setModelsSearch] = useState<string>("");
  const [benchProvider, setBenchProvider] = useState<string>("nvidia");
  const [selectedRequest, setSelectedRequest] = useState<string | null>(null);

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
        err instanceof Error ? err.message : "Backend unreachable"
      );
    }
  };

  useEffect(() => {
    void loadDashboard();
  }, []);

  const filteredOverviewModels =
    overviewProvider === "all"
      ? models
      : models.filter((m) => m.provider === overviewProvider);

  const filteredModels = models.filter((m) => {
    const matchesProv =
      modelsProvider === "all" || m.provider === modelsProvider;
    const q = modelsSearch.trim().toLowerCase();
    const matchesQuery =
      !q ||
      m.display_name.toLowerCase().includes(q) ||
      m.model_id.toLowerCase().includes(q);
    return matchesProv && matchesQuery;
  });

  const handleRunBenchmark = async () => {
    setRunningBenchmark(true);
    setBackendError(null);
    try {
      const firstModel = models.find((m) => m.provider === benchProvider);
      const res = await api.runBenchmark(benchProvider, firstModel?.model_id);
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
    <div className="flex min-h-screen bg-[#0B0D10] text-zinc-100">
      {/* Sidebar */}
      <aside className="flex w-56 shrink-0 flex-col border-r border-zinc-800/80 bg-[#0E1116]">
        <div className="border-b border-zinc-800/80 px-5 py-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold tracking-tight text-white">
              RouteX
            </span>
            <span className="rounded border border-zinc-700 bg-zinc-800/70 px-1.5 py-0.5 font-mono text-[10px] text-zinc-300">
              v0.1
            </span>
          </div>
          <p className="mt-1 text-xs text-zinc-500">LLM Gateway</p>
        </div>

        <nav className="flex-1 space-y-0.5 p-3">
          {NAV_ITEMS.map((item) => {
            const active = tab === item.key;
            return (
              <button
                key={item.key}
                onClick={() => setTab(item.key)}
                className={`flex w-full items-center rounded-md px-3 py-2 text-left text-sm transition-colors ${
                  active
                    ? "bg-zinc-800/90 font-medium text-white"
                    : "text-zinc-400 hover:bg-zinc-800/40 hover:text-zinc-200"
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="border-t border-zinc-800/80 px-4 py-3">
          <div className="flex items-center gap-2 text-xs">
            <span
              className={`h-2 w-2 rounded-full ${
                backendError ? "bg-amber-500" : "bg-emerald-500"
              }`}
            />
            <span className="text-zinc-400">
              {backendError ? "Gateway offline" : "Gateway connected"}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-zinc-800/80 px-8">
          <h1 className="text-sm font-medium text-zinc-200">
            {NAV_ITEMS.find((n) => n.key === tab)?.label}
          </h1>
          <button
            onClick={() => void loadDashboard()}
            className="rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1 text-xs text-zinc-300 hover:border-zinc-700 hover:text-white"
          >
            Refresh
          </button>
        </header>

        <main className="mx-auto w-full max-w-5xl flex-1 px-8 py-6">
          {backendError && (
            <div className="mb-6 rounded-md border border-amber-900/60 bg-amber-950/30 px-4 py-3 text-xs text-amber-200">
              {backendError}
            </div>
          )}

          {tab === "overview" && (
            <div className="space-y-6">
              <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                <Stat
                  label="Requests"
                  value={overview ? String(overview.total_requests) : "0"}
                />
                <Stat
                  label="Total Spend"
                  value={
                    overview
                      ? `$${Number(overview.total_cost_usd).toFixed(6)}`
                      : "$0.000000"
                  }
                />
                <Stat
                  label="Avg Latency"
                  value={overview ? `${overview.avg_latency_ms} ms` : "0 ms"}
                />
                <Stat
                  label="Success Rate"
                  value={
                    overview
                      ? `${(overview.success_rate * 100).toFixed(1)}%`
                      : "0.0%"
                  }
                />
              </div>

              <div className="rounded-md border border-zinc-800/80 bg-[#12151B] p-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-xs font-medium uppercase tracking-wider text-zinc-400">
                    All Models — Cost &amp; Latency Distribution
                  </h2>
                  <select
                    value={overviewProvider}
                    onChange={(e) => setOverviewProvider(e.target.value)}
                    className="rounded border border-zinc-800 bg-[#0B0D10] px-2.5 py-1 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                  >
                    <option value="all">All Providers ({models.length})</option>
                    {providers.map((p) => (
                      <option key={p.name} value={p.name}>
                        {p.name.toUpperCase()} ({p.models_count})
                      </option>
                    ))}
                  </select>
                </div>

                {filteredOverviewModels.length === 0 ? (
                  <p className="py-4 text-xs text-zinc-500">
                    No models match this filter.
                  </p>
                ) : (
                  <div className="flex flex-col items-center gap-6 sm:flex-row">
                    <div className="relative h-44 w-44 shrink-0">
                      <svg viewBox="0 0 100 100" className="h-full w-full -rotate-90">
                        {(() => {
                          const total = filteredOverviewModels.reduce(
                            (acc, m) => acc + m.expected_latency_ms,
                            0
                          );
                          let cumulative = 0;
                          const r = 38;
                          const circ = 2 * Math.PI * r;
                          return filteredOverviewModels.map((m, idx) => {
                            const key = `${m.provider}/${m.model_id}`;
                            const frac = m.expected_latency_ms / (total || 1);
                            const dash = frac * circ;
                            const offset = -cumulative * circ;
                            cumulative += frac;
                            const color =
                              MODEL_COLORS[idx % MODEL_COLORS.length];
                            const isHovered = hoveredModel === key;
                            const isDimmed =
                              hoveredModel !== null && !isHovered;
                            return (
                              <circle
                                key={key}
                                cx="50"
                                cy="50"
                                r={r}
                                fill="transparent"
                                stroke={color}
                                strokeWidth={isHovered ? 16 : 13}
                                strokeDasharray={`${dash} ${circ - dash}`}
                                strokeDashoffset={offset}
                                className="cursor-pointer transition-all duration-150"
                                style={{ opacity: isDimmed ? 0.2 : 1 }}
                                onMouseEnter={() => setHoveredModel(key)}
                                onMouseLeave={() => setHoveredModel(null)}
                              />
                            );
                          });
                        })()}
                      </svg>
                      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
                        {hoveredModel ? (
                          (() => {
                            const active = models.find(
                              (m) =>
                                `${m.provider}/${m.model_id}` === hoveredModel
                            );
                            return active ? (
                              <>
                                <span className="font-mono text-xs font-semibold text-white">
                                  {active.expected_latency_ms}ms
                                </span>
                                <span className="font-mono text-[10px] text-zinc-400">
                                  ${active.input_cost_per_1m}/1M
                                </span>
                              </>
                            ) : null;
                          })()
                        ) : (
                          <>
                            <span className="font-mono text-sm font-semibold text-white">
                              {filteredOverviewModels.length}
                            </span>
                            <span className="text-[10px] text-zinc-500">
                              Models
                            </span>
                          </>
                        )}
                      </div>
                    </div>

                    <div className="grid flex-1 grid-cols-1 gap-1.5 sm:grid-cols-2">
                      {filteredOverviewModels.map((m, idx) => {
                        const key = `${m.provider}/${m.model_id}`;
                        const color = MODEL_COLORS[idx % MODEL_COLORS.length];
                        const isHovered = hoveredModel === key;
                        const isDimmed = hoveredModel !== null && !isHovered;
                        return (
                          <div
                            key={key}
                            onMouseEnter={() => setHoveredModel(key)}
                            onMouseLeave={() => setHoveredModel(null)}
                            className={`flex cursor-pointer items-center justify-between rounded px-2 py-1 text-xs transition-opacity duration-150 ${
                              isDimmed ? "opacity-25" : "opacity-100"
                            } ${isHovered ? "bg-zinc-800/70" : ""}`}
                          >
                            <div className="flex items-center gap-2 truncate">
                              <span
                                className="h-2.5 w-2.5 shrink-0 rounded-full"
                                style={{ backgroundColor: color }}
                              />
                              <span className="truncate text-zinc-200">
                                {m.display_name}
                              </span>
                            </div>
                            <span className="ml-2 shrink-0 font-mono text-[11px] tabular-nums text-zinc-400">
                              ${m.input_cost_per_1m}
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>

              <div className="rounded-md border border-zinc-800/80 bg-[#12151B]">
                <div className="border-b border-zinc-800/80 px-4 py-3">
                  <h2 className="text-xs font-medium uppercase tracking-wider text-zinc-400">
                    Providers
                  </h2>
                </div>
                <div className="divide-y divide-zinc-800/60">
                  {providers.length === 0 ? (
                    <p className="px-4 py-6 text-xs text-zinc-500">
                      No providers registered.
                    </p>
                  ) : (
                    providers.map((p) => (
                      <div
                        key={p.name}
                        className="flex items-center justify-between px-4 py-3 text-sm"
                      >
                        <span className="font-medium capitalize text-zinc-200">
                          {p.name}
                        </span>
                        <span className="font-mono text-xs tabular-nums text-zinc-400">
                          {p.healthy_models_count}/{p.models_count} healthy
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}

          {tab === "playground" && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              <div className="space-y-4 lg:col-span-6">
                <div className="rounded-md border border-zinc-800/80 bg-[#12151B] p-4">
                  <label className="mb-2 block text-xs font-medium text-zinc-400">
                    Prompt
                  </label>
                  <textarea
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    rows={6}
                    className="w-full rounded border border-zinc-800 bg-[#0B0D10] p-3 text-sm text-zinc-100 placeholder-zinc-600 focus:border-zinc-600 focus:outline-none"
                    placeholder="Enter prompt..."
                  />
                  <div className="mt-3 flex flex-wrap items-center gap-2">
                    <select
                      value={providerFilter}
                      onChange={(e) => setProviderFilter(e.target.value)}
                      className="rounded border border-zinc-800 bg-[#0B0D10] px-2.5 py-1.5 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                    >
                      <option value="auto">Auto-Route</option>
                      <option value="nvidia">NVIDIA NIM</option>
                      <option value="groq">Groq</option>
                      <option value="openai">OpenAI</option>
                      <option value="gemini">Gemini</option>
                      <option value="anthropic">Anthropic</option>
                    </select>
                    <button
                      onClick={handlePreview}
                      disabled={loadingPlay}
                      className="rounded border border-zinc-700 bg-zinc-800 px-3 py-1.5 text-xs font-medium text-zinc-200 hover:bg-zinc-700 disabled:opacity-50"
                    >
                      Preview Route
                    </button>
                    <button
                      onClick={handleComplete}
                      disabled={loadingPlay}
                      className="rounded bg-blue-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-500 disabled:opacity-50"
                    >
                      {loadingPlay ? "Running..." : "Send"}
                    </button>
                  </div>
                  {playError && (
                    <div className="mt-3 rounded border border-rose-900/60 bg-rose-950/30 px-3 py-2 text-xs text-rose-200">
                      {playError}
                    </div>
                  )}
                </div>
              </div>

              <div className="space-y-4 lg:col-span-6">
                <div className="rounded-md border border-zinc-800/80 bg-[#12151B] p-4">
                  <div className="mb-3 text-xs font-medium uppercase tracking-wider text-zinc-400">
                    Routing Decision
                  </div>
                  {preview ? (
                    <div className="space-y-3">
                      <div className="flex items-baseline justify-between">
                        <span className="font-mono text-sm font-medium text-blue-400">
                          {preview.selected_provider}/{preview.selected_model}
                        </span>
                        <span className="font-mono text-xs text-zinc-400">
                          {preview.task_category} · {preview.complexity_score}
                        </span>
                      </div>
                      <p className="text-xs leading-relaxed text-zinc-400">
                        {preview.explanation}
                      </p>
                      <div className="space-y-1.5 pt-2">
                        {preview.candidate_scores.map((c) => (
                          <div
                            key={`${c.provider}:${c.model_id}`}
                            className="flex items-center justify-between text-xs"
                          >
                            <span className="font-mono text-zinc-300">
                              {c.provider}/{c.model_id}
                            </span>
                            <span className="font-mono tabular-nums text-zinc-400">
                              {c.final_score.toFixed(3)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-zinc-500">
                      Run Preview Route or Send to inspect candidate scores.
                    </p>
                  )}
                </div>

                {completion && (
                  <div className="rounded-md border border-zinc-800/80 bg-[#12151B] p-4">
                    <div className="mb-2 flex items-center justify-between text-xs text-zinc-400">
                      <span>Response</span>
                      <span className="font-mono tabular-nums">
                        {completion.usage.total_tokens} tok · $
                        {completion.estimated_cost_usd} ·{" "}
                        {completion.latency_ms.toFixed(0)} ms
                      </span>
                    </div>
                    <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-zinc-100">
                      {completion.content}
                    </pre>
                  </div>
                )}
              </div>
            </div>
          )}

          {tab === "models" && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-3">
                <input
                  type="text"
                  value={modelsSearch}
                  onChange={(e) => setModelsSearch(e.target.value)}
                  placeholder="Search models..."
                  className="w-64 rounded border border-zinc-800 bg-[#12151B] px-3 py-1.5 text-xs text-zinc-100 placeholder-zinc-500 focus:border-zinc-600 focus:outline-none"
                />
                <select
                  value={modelsProvider}
                  onChange={(e) => setModelsProvider(e.target.value)}
                  className="rounded border border-zinc-800 bg-[#12151B] px-2.5 py-1.5 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                >
                  <option value="all">All Providers</option>
                  {providers.map((p) => (
                    <option key={p.name} value={p.name}>
                      {p.name.toUpperCase()}
                    </option>
                  ))}
                </select>
              </div>
              <div className="overflow-x-auto rounded-md border border-zinc-800/80 bg-[#12151B]">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-zinc-800/80 text-zinc-400">
                    <tr>
                      <th className="px-4 py-3 font-medium">Model</th>
                      <th className="px-4 py-3 font-medium">Provider</th>
                      <th className="px-4 py-3 font-medium">Context</th>
                      <th className="px-4 py-3 font-medium">Input / 1M</th>
                      <th className="px-4 py-3 font-medium">Output / 1M</th>
                      <th className="px-4 py-3 font-medium">Latency</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/60 tabular-nums">
                    {filteredModels.map((m) => (
                    <tr key={`${m.provider}:${m.model_id}`}>
                      <td className="px-4 py-3 font-medium text-zinc-200">
                        {m.display_name}
                      </td>
                      <td className="px-4 py-3 capitalize text-zinc-400">
                        {m.provider}
                      </td>
                      <td className="px-4 py-3 font-mono text-zinc-300">
                        {m.context_window.toLocaleString()}
                      </td>
                      <td className="px-4 py-3 font-mono text-zinc-300">
                        ${m.input_cost_per_1m}
                      </td>
                      <td className="px-4 py-3 font-mono text-zinc-300">
                        ${m.output_cost_per_1m}
                      </td>
                      <td className="px-4 py-3 font-mono text-zinc-300">
                        {m.expected_latency_ms} ms
                      </td>
                    </tr>
                  ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {tab === "requests" && (
            <div className="overflow-x-auto rounded-md border border-zinc-800/80 bg-[#12151B]">
              {requests.length === 0 ? (
                <p className="px-4 py-6 text-xs text-zinc-500">
                  No requests recorded yet.
                </p>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-zinc-800/80 text-zinc-400">
                    <tr>
                      <th className="px-4 py-3 font-medium">ID</th>
                      <th className="px-4 py-3 font-medium">Model</th>
                      <th className="px-4 py-3 font-medium">Tokens</th>
                      <th className="px-4 py-3 font-medium">Cost</th>
                      <th className="px-4 py-3 font-medium">Latency</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/60 tabular-nums">
                    {requests.map((r) => {
                      const isExpanded = selectedRequest === r.request_id;
                      return (
                        <tr
                          key={r.request_id}
                          onClick={() =>
                            setSelectedRequest(isExpanded ? null : r.request_id)
                          }
                          className="cursor-pointer hover:bg-zinc-800/40"
                        >
                          <td className="px-4 py-3 font-mono text-zinc-400">
                            {r.request_id.slice(0, 8)}
                          </td>
                          <td className="px-4 py-3 font-mono text-zinc-200">
                            {r.provider}/{r.model}
                            {r.fallback_used && (
                              <span className="ml-2 rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[10px] text-amber-400">
                                fallback
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-3 font-mono text-zinc-300">
                            {r.input_tokens + r.output_tokens}
                          </td>
                          <td className="px-4 py-3 font-mono text-zinc-300">
                            ${r.estimated_cost_usd}
                          </td>
                          <td className="px-4 py-3 font-mono text-zinc-300">
                            {r.latency_ms.toFixed(0)} ms
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
            </div>
          )}

          {tab === "evaluations" && (
            <div className="space-y-6">
              <div className="rounded-md border border-zinc-800/80 bg-[#12151B] p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-sm font-medium text-zinc-200">
                      Benchmark Suite
                    </h2>
                    <p className="mt-0.5 text-xs text-zinc-500">
                      Static baseline vs rule-based routing on routex-core-eval
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={benchProvider}
                      onChange={(e) => setBenchProvider(e.target.value)}
                      className="rounded border border-zinc-800 bg-[#0B0D10] px-2.5 py-1.5 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                    >
                      {providers.map((p) => (
                        <option key={p.name} value={p.name}>
                          Baseline: {p.name.toUpperCase()}
                        </option>
                      ))}
                    </select>
                    <button
                      onClick={handleRunBenchmark}
                      disabled={runningBenchmark}
                      className="rounded bg-blue-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-500 disabled:opacity-50"
                    >
                      {runningBenchmark ? "Running..." : "Run Benchmark"}
                    </button>
                  </div>
                </div>
                {benchmark && (
                  <table className="mt-4 w-full text-left text-xs">
                    <thead className="border-b border-zinc-800/80 text-zinc-400">
                      <tr>
                        <th className="py-2 pr-4 font-medium">Policy</th>
                        <th className="py-2 pr-4 font-medium">Pass Rate</th>
                        <th className="py-2 pr-4 font-medium">Avg Quality</th>
                        <th className="py-2 pr-4 font-medium">Avg Latency</th>
                        <th className="py-2 font-medium">Total Cost</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-zinc-800/60 tabular-nums">
                      {[benchmark.baseline, benchmark.routed].map((row) => (
                        <tr key={row.policy_name}>
                          <td className="py-2.5 pr-4 font-mono text-zinc-200">
                            {row.policy_name}
                          </td>
                          <td className="py-2.5 pr-4 font-mono text-zinc-300">
                            {(row.pass_rate * 100).toFixed(1)}%
                          </td>
                          <td className="py-2.5 pr-4 font-mono text-zinc-300">
                            {(row.avg_quality_score * 100).toFixed(1)}%
                          </td>
                          <td className="py-2.5 pr-4 font-mono text-zinc-300">
                            {row.avg_latency_ms} ms
                          </td>
                          <td className="py-2.5 font-mono text-zinc-300">
                            ${row.total_cost_usd}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>

              <div className="rounded-md border border-zinc-800/80 bg-[#12151B] p-4">
                <h2 className="mb-3 text-xs font-medium uppercase tracking-wider text-zinc-400">
                  Evaluations
                </h2>
                {evaluations.length === 0 ? (
                  <p className="text-xs text-zinc-500">
                    No evaluations recorded yet.
                  </p>
                ) : (
                  <div className="divide-y divide-zinc-800/60">
                    {evaluations.map((ev, idx) => (
                      <div
                        key={`${ev.item_id}-${idx}`}
                        className="flex items-center justify-between py-2.5 text-xs"
                      >
                        <span className="font-mono text-zinc-200">
                          {ev.item_id}
                        </span>
                        <span className="font-mono tabular-nums text-zinc-400">
                          {(ev.quality_score * 100).toFixed(0)}%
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
            </div>
          )}

          {tab === "policies" && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                {policies.map((p) => {
                  const isDeterministic = p.mode === "deterministic";
                  return (
                    <div
                      key={`${p.policy_id}-${p.version}`}
                      className="rounded-md border border-zinc-800/80 bg-[#12151B] p-5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-sm font-medium text-zinc-100">
                          {p.policy_id}
                        </span>
                        <span
                          className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                            isDeterministic
                              ? "border border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
                              : "border border-blue-500/30 bg-blue-500/10 text-blue-400"
                          }`}
                        >
                          {p.mode}
                        </span>
                      </div>
                      <div className="mt-1 font-mono text-xs text-zinc-500">
                        Version {p.version}
                      </div>
                      <div className="mt-4 space-y-2 border-t border-zinc-800/80 pt-3 text-xs text-zinc-400">
                        {isDeterministic ? (
                          <>
                            <div className="flex justify-between">
                              <span>Quality Weight</span>
                              <span className="font-mono text-zinc-200">45%</span>
                            </div>
                            <div className="flex justify-between">
                              <span>Cost Efficiency Weight</span>
                              <span className="font-mono text-zinc-200">25%</span>
                            </div>
                            <div className="flex justify-between">
                              <span>Latency &amp; Reliability</span>
                              <span className="font-mono text-zinc-200">
                                15% / 15%
                              </span>
                            </div>
                          </>
                        ) : (
                          <>
                            <div className="flex justify-between">
                              <span>Algorithm</span>
                              <span className="font-mono text-zinc-200">
                                Contextual UCB1
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span>Min Quality Threshold</span>
                              <span className="font-mono text-zinc-200">
                                0.60
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span>Hard Constraints</span>
                              <span className="font-mono text-zinc-200">
                                Enforced Pre-Scoring
                              </span>
                            </div>
                          </>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <SpotlightCard className="p-5">
      <div className="text-xs font-medium uppercase tracking-wider text-zinc-400">
        {label}
      </div>
      <div className="mt-2 font-mono text-2xl font-semibold tracking-tight tabular-nums text-white">
        {value}
      </div>
    </SpotlightCard>
  );
}
