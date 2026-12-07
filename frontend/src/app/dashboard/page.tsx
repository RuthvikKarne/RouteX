"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardLayout } from "@/components/DashboardLayout";
import { startOnboardingTour } from "@/components/OnboardingTour";
import { EmptyState, ErrorState, MetricCard } from "@/components/ui";
import { api } from "@/lib/api";

const COLORS = [
  "#7957FF",
  "#36CFFF",
  "#22C55E",
  "#F59E0B",
  "#A78BFA",
  "#EC4899",
  "#14B8A6",
  "#EF4444",
];

export default function DashboardPage() {
  const [hoveredModel, setHoveredModel] = useState<string | null>(null);
  const [providerFilter, setProviderFilter] = useState<string>("all");

  const overview = useQuery({ queryKey: ["overview"], queryFn: api.overview });
  const models = useQuery({ queryKey: ["models"], queryFn: api.models });
  const providers = useQuery({
    queryKey: ["providers"],
    queryFn: api.providers,
  });
  const requests = useQuery({ queryKey: ["requests"], queryFn: api.requests });

  const modelList = (models.data?.models ?? []).filter(
    (m) => providerFilter === "all" || m.provider === providerFilter
  );

  const pieData = modelList.map((m) => ({
    name: m.display_name,
    key: `${m.provider}/${m.model_id}`,
    value: m.expected_latency_ms,
    cost: m.input_cost_per_1m,
  }));

  const reqs = requests.data ?? [];
  const trendData = reqs
    .slice(0, 10)
    .reverse()
    .map((r, i) => ({
      name: `#${i + 1}`,
      latency: Math.round(r.latency_ms),
    }));

  return (
    <DashboardLayout
      title="Overview"
      subtitle="Live Telemetry"
      online={!overview.isError}
    >
      <div className="space-y-6">
        {overview.isError && (
          <ErrorState message="Backend unreachable on localhost:8000. Start FastAPI to view live telemetry." />
        )}

        {!overview.isLoading &&
          !overview.isError &&
          (overview.data?.total_requests ?? 0) === 0 && (
            <div className="flex flex-col justify-between gap-3 rounded-lg border border-[#7957FF]/40 bg-[#7957FF]/10 p-4 sm:flex-row sm:items-center">
              <div className="text-xs text-[#F3F4F6]">
                <span className="font-semibold">Get started:</span> Add your
                OpenAI, Gemini, Anthropic, Groq, or NVIDIA API keys in{" "}
                <Link
                  href="/settings"
                  className="font-semibold text-[#A78BFA] underline underline-offset-2 hover:text-white"
                >
                  Settings
                </Link>{" "}
                before sending requests in the Playground.
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <button
                  type="button"
                  onClick={startOnboardingTour}
                  className="rounded border border-[#272D45] bg-[#101424] px-3 py-1.5 text-xs font-medium text-[#F3F4F6] hover:bg-[#151A2D]"
                >
                  Take Tour
                </button>
                <Link
                  href="/settings"
                  className="rounded bg-[#7957FF] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#6842FF]"
                >
                  Add API Keys
                </Link>
              </div>
            </div>
          )}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <MetricCard
            label="Total Requests"
            value={
              overview.isLoading
                ? "—"
                : String(overview.data?.total_requests ?? 0)
            }
            accent="purple"
          />
          <MetricCard
            label="Total Cost"
            value={
              overview.isLoading
                ? "—"
                : `$${Number(overview.data?.total_cost_usd ?? 0).toFixed(6)}`
            }
            accent="cyan"
          />
          <MetricCard
            label="Avg. Latency"
            value={
              overview.isLoading
                ? "—"
                : `${Math.round(overview.data?.avg_latency_ms ?? 0)} ms`
            }
            accent="amber"
          />
          <MetricCard
            label="Success Rate"
            value={
              overview.isLoading
                ? "—"
                : `${((overview.data?.success_rate ?? 0) * 100).toFixed(1)}%`
            }
            accent="green"
          />
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="rounded-lg border border-[#272D45] bg-[#101424] p-5 lg:col-span-7">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-[#9298AC]">
                Recent Request Latency (ms)
              </h2>
              {trendData.length > 0 && (
                <span className="text-[11px] tabular-nums text-[#9298AC]">
                  Last {trendData.length} requests
                </span>
              )}
            </div>
            {requests.isLoading ? (
              <div className="h-56 w-full animate-pulse rounded bg-[#151A2D]" />
            ) : trendData.length === 0 ? (
              <EmptyState message="No requests recorded yet. Send a prompt in the Playground." />
            ) : (
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={trendData}
                    margin={{ top: 4, right: 8, left: -16, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient id="latencyFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#7957FF" stopOpacity={0.35} />
                        <stop offset="100%" stopColor="#7957FF" stopOpacity={0.02} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid
                      stroke="#272D45"
                      strokeDasharray="3 3"
                      vertical={false}
                    />
                    <XAxis
                      dataKey="name"
                      stroke="#9298AC"
                      fontSize={11}
                      tickLine={false}
                      axisLine={false}
                    />
                    <YAxis
                      stroke="#9298AC"
                      fontSize={11}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#151A2D",
                        border: "1px solid #272D45",
                        borderRadius: "6px",
                        fontSize: "12px",
                        color: "#F3F4F6",
                      }}
                      formatter={(value) => [`${value ?? 0} ms`, "Latency"]}
                    />
                    <Area
                      type="monotone"
                      dataKey="latency"
                      stroke="#7957FF"
                      strokeWidth={2}
                      fill="url(#latencyFill)"
                      activeDot={{ r: 4, fill: "#7957FF", stroke: "#F3F4F6" }}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="rounded-lg border border-[#272D45] bg-[#101424] p-5 lg:col-span-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-[#9298AC]">
                Model Distribution
              </h2>
              <select
                aria-label="Filter models by provider"
                value={providerFilter}
                onChange={(e) => setProviderFilter(e.target.value)}
                className="rounded border border-[#272D45] bg-[#080A12] px-2.5 py-1 text-xs text-[#F3F4F6] transition-colors hover:border-[#3B4366] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#7957FF]/60"
              >
                <option value="all">All Providers</option>
                {(providers.data ?? []).map((p) => (
                  <option key={p.name} value={p.name}>
                    {p.name.toUpperCase()}
                  </option>
                ))}
              </select>
            </div>
            {models.isLoading ? (
              <div className="h-44 w-full animate-pulse rounded bg-[#151A2D]" />
            ) : pieData.length === 0 ? (
              <EmptyState message="No models match the selected provider." />
            ) : (
              <div className="flex flex-col items-center gap-4 sm:flex-row">
                <div className="h-44 w-44 shrink-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={pieData}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={45}
                        outerRadius={70}
                        paddingAngle={2}
                        stroke="none"
                        onMouseLeave={() => setHoveredModel(null)}
                      >
                        {pieData.map((entry, idx) => {
                          const isHovered = hoveredModel === entry.key;
                          const isDimmed = hoveredModel !== null && !isHovered;
                          return (
                            <Cell
                              key={entry.key}
                              fill={COLORS[idx % COLORS.length]}
                              fillOpacity={isDimmed ? 0.2 : 1}
                              onMouseEnter={() => setHoveredModel(entry.key)}
                            />
                          );
                        })}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#151A2D",
                          border: "1px solid #272D45",
                          borderRadius: "6px",
                          fontSize: "11px",
                          color: "#F3F4F6",
                        }}
                        formatter={(value) => [`${value ?? 0} ms`, "Expected Latency"]}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="max-h-44 w-full flex-1 space-y-1 overflow-y-auto pr-1">
                  {pieData.map((entry, idx) => {
                    const isHovered = hoveredModel === entry.key;
                    const isDimmed = hoveredModel !== null && !isHovered;
                    return (
                      <div
                        key={entry.key}
                        onMouseEnter={() => setHoveredModel(entry.key)}
                        onMouseLeave={() => setHoveredModel(null)}
                        className={`flex cursor-pointer items-center justify-between rounded px-2 py-1 text-[11px] transition-all ${
                          isDimmed ? "opacity-25" : "opacity-100"
                        } ${isHovered ? "bg-[#151A2D]" : "hover:bg-[#151A2D]/60"}`}
                      >
                        <span className="flex items-center gap-2 truncate">
                          <span
                            className="h-2 w-2 shrink-0 rounded-full"
                            style={{
                              backgroundColor: COLORS[idx % COLORS.length],
                            }}
                          />
                          <span className="truncate text-[#F3F4F6]">
                            {entry.name}
                          </span>
                        </span>
                        <span className="ml-2 font-mono tabular-nums text-[#9298AC]">
                          ${entry.cost}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
