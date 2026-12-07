"use client";

import { useQuery } from "@tanstack/react-query";
import { DashboardLayout } from "@/components/DashboardLayout";
import { EmptyState, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";

export default function EvaluationsPage() {
  const { data = [] } = useQuery({
    queryKey: ["evaluations"],
    queryFn: api.evaluations,
  });

  return (
    <DashboardLayout title="Evaluation Center" subtitle="Quality & Correctness">
      {data.length === 0 ? (
        <EmptyState message="No evaluations recorded yet. Run evaluations via POST /api/v1/evaluations/run." />
      ) : (
        <div className="overflow-x-auto rounded-lg border border-[#272D45] bg-[#101424]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#272D45] text-[#9298AC]">
              <tr>
                <th className="px-4 py-3">Item ID</th>
                <th className="px-4 py-3">Quality Score</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#272D45]/60 tabular-nums">
              {data.map((ev, i) => (
                <tr key={`${ev.item_id}-${i}`}>
                  <td className="px-4 py-3 text-[#F3F4F6]">{ev.item_id}</td>
                  <td className="px-4 py-3 text-[#36CFFF]">
                    {(ev.quality_score * 100).toFixed(1)}%
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge
                      status={ev.passed ? "Completed" : "Failed"}
                      tone={ev.passed ? "success" : "error"}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </DashboardLayout>
  );
}
