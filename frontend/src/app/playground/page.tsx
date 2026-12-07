"use client";

import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/ui";
import { api, ChatCompletionResponse } from "@/lib/api";

export default function PlaygroundPage() {
  const [prompt, setPrompt] = useState(
    "Explain the principles of reinforcement learning and provide a simple Python example."
  );
  const [autoRoute, setAutoRoute] = useState(true);
  const [policyId, setPolicyId] = useState<"deterministic-default" | "adaptive-ucb1">("deterministic-default");
  const [provider, setProvider] = useState("nvidia");
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(512);
  const [tab, setTab] = useState<"response" | "routing" | "usage">("response");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ChatCompletionResponse | null>(null);

  const handleRun = async () => {
    setLoading(true);
    setError(null);
    try {
      const allowed = autoRoute ? undefined : [provider];
      const res = await api.completeChat(prompt, allowed, policyId);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout title="AI Playground" subtitle="Interactive Gateway">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-7">
          <div className="rounded-lg border border-[#272D45] bg-[#101424] p-4">
            <div className="mb-3 flex flex-wrap items-center gap-2">
              <button
                onClick={() => setAutoRoute(true)}
                className={`rounded-md px-3 py-1.5 text-xs font-medium ${
                  autoRoute
                    ? "bg-[#7957FF] text-white"
                    : "border border-[#272D45] bg-[#151A2D] text-[#9298AC]"
                }`}
              >
                Auto Routing
              </button>
              <button
                onClick={() => setAutoRoute(false)}
                className={`rounded-md px-3 py-1.5 text-xs font-medium ${
                  !autoRoute
                    ? "bg-[#7957FF] text-white"
                    : "border border-[#272D45] bg-[#151A2D] text-[#9298AC]"
                }`}
              >
                Manual Model
              </button>
              {autoRoute && (
                <select
                  value={policyId}
                  onChange={(e) => setPolicyId(e.target.value as "deterministic-default" | "adaptive-ucb1")}
                  className="rounded-md border border-[#272D45] bg-[#080A12] px-3 py-1.5 text-xs text-[#F3F4F6]"
                >
                  <option value="deterministic-default">Deterministic Policy</option>
                  <option value="adaptive-ucb1">Adaptive UCB1 Policy</option>
                </select>
              )}
              {!autoRoute && (
                <select
                  value={provider}
                  onChange={(e) => setProvider(e.target.value)}
                  className="rounded-md border border-[#272D45] bg-[#080A12] px-3 py-1.5 text-xs text-[#F3F4F6]"
                >
                  <option value="nvidia">NVIDIA NIM</option>
                  <option value="groq">Groq</option>
                  <option value="openai">OpenAI</option>
                  <option value="gemini">Gemini</option>
                  <option value="anthropic">Anthropic</option>
                </select>
              )}
            </div>

            <textarea
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              rows={6}
              className="w-full rounded-md border border-[#272D45] bg-[#080A12] p-3 text-xs text-[#F3F4F6] focus:border-[#7957FF] focus:outline-none"
            />

            <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-4 text-xs text-[#9298AC]">
                <label className="flex items-center gap-2">
                  Temp:
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="2"
                    value={temperature}
                    onChange={(e) => setTemperature(Number(e.target.value))}
                    className="w-16 rounded border border-[#272D45] bg-[#080A12] px-2 py-1 text-xs text-[#F3F4F6]"
                  />
                </label>
                <label className="flex items-center gap-2">
                  Max Tokens:
                  <input
                    type="number"
                    min="1"
                    value={maxTokens}
                    onChange={(e) => setMaxTokens(Number(e.target.value))}
                    className="w-20 rounded border border-[#272D45] bg-[#080A12] px-2 py-1 text-xs text-[#F3F4F6]"
                  />
                </label>
              </div>
              <button
                onClick={handleRun}
                disabled={loading}
                className="rounded-md bg-[#7957FF] px-4 py-2 text-xs font-semibold text-white shadow-[0_0_14px_rgba(121,87,255,0.4)] hover:bg-[#6842FF] disabled:opacity-50"
              >
                {loading ? "Running..." : "Run"}
              </button>
            </div>
            {error && (
              <div className="mt-3 rounded border border-[#EF4444]/40 bg-[#EF4444]/10 p-2.5 text-xs text-[#EF4444]">
                {error}
              </div>
            )}
          </div>

          <div className="rounded-lg border border-[#272D45] bg-[#101424] p-4">
            <div className="mb-3 flex gap-2 border-b border-[#272D45] pb-2">
              {(["response", "routing", "usage"] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`rounded px-2.5 py-1 text-xs capitalize ${
                    tab === t
                      ? "bg-[#7957FF]/20 text-[#A78BFA]"
                      : "text-[#9298AC]"
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
            {!result ? (
              <p className="text-xs text-[#9298AC]">
                Run a prompt to inspect the response, routing decision, and
                token usage.
              </p>
            ) : tab === "response" ? (
              <pre className="whitespace-pre-wrap text-xs leading-relaxed text-[#F3F4F6]">
                {result.content}
              </pre>
            ) : tab === "routing" ? (
              <div className="space-y-2 text-xs text-[#9298AC]">
                <div>
                  Selected:{" "}
                  <span className="text-[#36CFFF]">
                    {result.provider}/{result.model}
                  </span>
                </div>
                <div>
                  Task: {result.routing_decision.task_category} | Complexity:{" "}
                  {result.routing_decision.complexity_score}
                </div>
                <div>{result.routing_decision.explanation}</div>
              </div>
            ) : (
              <div className="space-y-1 text-xs text-[#9298AC]">
                <div>Input tokens: {result.usage.input_tokens}</div>
                <div>Output tokens: {result.usage.output_tokens}</div>
                <div>Total tokens: {result.usage.total_tokens}</div>
                <div>Estimated cost: ${result.estimated_cost_usd}</div>
                <div>Latency: {result.latency_ms.toFixed(1)} ms</div>
              </div>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-[#272D45] bg-[#101424] p-4 lg:col-span-5">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-[#9298AC]">
            Routing Result
          </h2>
          {result ? (
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-[#36CFFF]">
                  {result.provider}/{result.model}
                </span>
                <StatusBadge
                  status={result.fallback_used ? "Fallback" : "Primary"}
                  tone={result.fallback_used ? "warning" : "success"}
                />
              </div>
              <div className="text-[#9298AC]">
                {result.latency_ms.toFixed(0)} ms · {result.usage.total_tokens}{" "}
                tokens · ${result.estimated_cost_usd}
              </div>
              <p className="text-[#9298AC]">
                {result.routing_decision.explanation}
              </p>
            </div>
          ) : (
            <p className="text-xs text-[#9298AC]">No execution yet.</p>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}
