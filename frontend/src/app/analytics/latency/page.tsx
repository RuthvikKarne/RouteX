"use client";

import { useQuery } from "@tanstack/react-query";
import { DashboardLayout } from "@/components/DashboardLayout";
import { MetricCard } from "@/components/ui";
import { api } from "@/lib/api";

export default function LatencyAnalyticsPage() {
  const { data } = useQuery({
    queryKey: ["overview"],
    queryFn: api.overview,
  });

  return (
    <DashboardLayout title="Latency Analytics" subtitle="Performance">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard
          label="Avg Latency"
          value={`${data?.avg_latency_ms ?? 0} ms`}
          accent="cyan"
        />
        <MetricCard
          label="Success Rate"
          value={`${((data?.success_rate ?? 0) * 100).toFixed(1)}%`}
          accent="green"
        />
        <MetricCard
          label="Fallback Rate"
          value={`${((data?.fallback_rate ?? 0) * 100).toFixed(1)}%`}
          accent="amber"
        />
      </div>
    </DashboardLayout>
  );
}
