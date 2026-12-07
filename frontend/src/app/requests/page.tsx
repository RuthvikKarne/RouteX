"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";
import { EmptyState, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";

export default function RequestsPage() {
  const [search, setSearch] = useState("");
  const { data = [] } = useQuery({
    queryKey: ["requests"],
    queryFn: api.requests,
  });

  const filtered = data.filter(
    (r) =>
      !search ||
      r.request_id.toLowerCase().includes(search.toLowerCase()) ||
      r.model.toLowerCase().includes(search.toLowerCase()) ||
      r.provider.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <DashboardLayout title="Request History" subtitle="Audit Trail">
      <div className="space-y-4">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by request ID, provider, or model..."
          className="w-full max-w-md rounded-md border border-[#272D45] bg-[#101424] px-3 py-2 text-xs text-[#F3F4F6] placeholder-[#9298AC] focus:border-[#7957FF] focus:outline-none"
        />

        {filtered.length === 0 ? (
          <EmptyState message="No requests recorded yet." />
        ) : (
          <div className="overflow-x-auto rounded-lg border border-[#272D45] bg-[#101424]">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#272D45] text-[#9298AC]">
                <tr>
                  <th className="px-4 py-3">Request ID</th>
                  <th className="px-4 py-3">Model</th>
                  <th className="px-4 py-3">Tokens</th>
                  <th className="px-4 py-3">Cost</th>
                  <th className="px-4 py-3">Latency</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#272D45]/60 tabular-nums">
                {filtered.map((r) => (
                  <tr key={r.request_id} className="hover:bg-[#151A2D]">
                    <td className="px-4 py-3 text-[#9298AC]">
                      {r.request_id.slice(0, 8)}
                    </td>
                    <td className="px-4 py-3 text-[#F3F4F6]">
                      {r.provider}/{r.model}
                    </td>
                    <td className="px-4 py-3 text-[#F3F4F6]">
                      {r.input_tokens + r.output_tokens}
                    </td>
                    <td className="px-4 py-3 text-[#36CFFF]">
                      ${r.estimated_cost_usd}
                    </td>
                    <td className="px-4 py-3 text-[#F3F4F6]">
                      {r.latency_ms.toFixed(0)} ms
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge
                        status={r.status}
                        tone={r.status === "success" ? "success" : "error"}
                      />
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
