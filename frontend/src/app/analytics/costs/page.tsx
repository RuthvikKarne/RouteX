"use client";

import { useQuery } from "@tanstack/react-query";
import { DashboardLayout } from "@/components/DashboardLayout";
import { MetricCard } from "@/components/ui";
import { api } from "@/lib/api";

export default function CostAnalyticsPage() {
  const { data } = useQuery({
    queryKey: ["overview"],
    queryFn: api.overview,
  });

  const total = Number(data?.total_cost_usd ?? 0);
  const count = data?.total_requests ?? 0;
  const avg = count > 0 ? total / count : 0;

  return (
    <DashboardLayout title="Cost Analytics" subtitle="Spend & Savings">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard
          label="Total Cost"
          value={`$${total.toFixed(6)}`}
          accent="purple"
        />
        <MetricCard
          label="Avg Cost / Request"
          value={`$${avg.toFixed(6)}`}
          accent="cyan"
        />
        <MetricCard
          label="Total Requests"
          value={String(count)}
          accent="green"
        />
      </div>
    </DashboardLayout>
  );
}
