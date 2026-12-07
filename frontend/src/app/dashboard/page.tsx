"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  Area,
  AreaChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardLayout } from "@/components/DashboardLayout";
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

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <MetricCard
            label="Total Requests"
            value={String(overview.data?.total_requests ?? 0)}
            accent="purple"
          />
          <MetricCard
            label="Total Cost"
            value={`$${Number(overview.data?.total_cost_usd ?? 0).toFixed(6)}`}
            accent="cyan"
          />
          <MetricCard
            label="Avg. Latency"
            value={`${overview.data?.avg_latency_ms ?? 0} ms`}
            accent="amber"
          />
          <MetricCard
            label="Success Rate"
            value={`${((overview.data?.success_rate ?? 0) * 100).toFixed(1)}%`}
            accent="green"
          />
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="rounded-lg border border-[#272D45] bg-[#101424] p-4 lg:col-span-7">
            <h2 className="mb-4 text-xs font-semibold uppercase tracking-wider text-[#9298AC]">
              Recent Request Latency (ms)
            </h2>
            {trendData.length === 0 ? (
              <EmptyState message="No requests recorded yet. Send a prompt in the Playground." />
            ) : (
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trendData}>
                    <XAxis dataKey="name" stroke="#9298AC" fontSize={11} />
                    <YAxis stroke="#9298AC" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#151A2D",
                        border: "1px solid #272D45",
                        fontSize: "12px",
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="latency"
                      stroke="#7957FF"
                      fill="#7957FF"
                      fillOpacity={0.2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="rounded-lg border border-[#272D45] bg-[#101424] p-4 lg:col-span-5">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-[#9298AC]">
                Model Distribution
              </h2>
              <select
                value={providerFilter}
                onChange={(e) => setProviderFilter(e.target.value)}
                className="rounded border border-[#272D45] bg-[#080A12] px-2 py-1 text-xs text-[#F3F4F6]"
              >
                <option value="all">All Providers</option>
                {(providers.data ?? []).map((p) => (
                  <option key={p.name} value={p.name}>
                    {p.name.toUpperCase()}
                  </option>
                ))}
              </select>
            </div>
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
                        fontSize: "11px",
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="max-h-44 flex-1 space-y-1 overflow-y-auto pr-1">
                {pieData.map((entry, idx) => {
                  const isHovered = hoveredModel === entry.key;
                  const isDimmed = hoveredModel !== null && !isHovered;
                  return (
                    <div
                      key={entry.key}
                      onMouseEnter={() => setHoveredModel(entry.key)}
                      onMouseLeave={() => setHoveredModel(null)}
                      className={`flex cursor-pointer items-center justify-between rounded px-2 py-1 text-[11px] transition-opacity ${
                        isDimmed ? "opacity-25" : "opacity-100"
                      } ${isHovered ? "bg-[#151A2D]" : ""}`}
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
                      <span className="ml-2 font-mono text-[#9298AC]">
                        ${entry.cost}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
