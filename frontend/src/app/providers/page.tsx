"use client";

import { useQuery } from "@tanstack/react-query";
import { DashboardLayout } from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";

export default function ProvidersPage() {
  const { data = [] } = useQuery({
    queryKey: ["providers"],
    queryFn: api.providers,
  });

  return (
    <DashboardLayout title="Providers" subtitle="Gateway Adapters">
      <div className="space-y-3">
        {data.map((p) => (
          <div
            key={p.name}
            className="flex items-center justify-between rounded-lg border border-[#272D45] bg-[#101424] p-5"
          >
            <div>
              <div className="text-sm font-semibold capitalize text-[#F3F4F6]">
                {p.name}
              </div>
              <div className="mt-1 text-xs text-[#9298AC]">
                Models: {p.models_count} · Healthy: {p.healthy_models_count}
              </div>
            </div>
            <StatusBadge
              status={p.healthy_models_count > 0 ? "Connected" : "Degraded"}
              tone={p.healthy_models_count > 0 ? "success" : "warning"}
            />
          </div>
        ))}
      </div>
    </DashboardLayout>
  );
}
