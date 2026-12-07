"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";

export default function ModelsPage() {
  const [search, setSearch] = useState("");
  const [provider, setProvider] = useState("all");
  const { data } = useQuery({ queryKey: ["models"], queryFn: api.models });

  const models = (data?.models ?? []).filter((m) => {
    const matchProv = provider === "all" || m.provider === provider;
    const q = search.toLowerCase();
    const matchQ =
      !q ||
      m.display_name.toLowerCase().includes(q) ||
      m.model_id.toLowerCase().includes(q);
    return matchProv && matchQ;
  });

  return (
    <DashboardLayout title="Model Registry" subtitle="Capabilities & Pricing">
      <div className="space-y-4">
        <div className="flex flex-wrap gap-3">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search models..."
            className="w-64 rounded-md border border-[#272D45] bg-[#101424] px-3 py-2 text-xs text-[#F3F4F6] placeholder-[#9298AC]"
          />
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
            className="rounded-md border border-[#272D45] bg-[#101424] px-3 py-2 text-xs text-[#F3F4F6]"
          >
            <option value="all">All Providers</option>
            <option value="nvidia">NVIDIA</option>
            <option value="groq">Groq</option>
            <option value="openai">OpenAI</option>
            <option value="gemini">Gemini</option>
            <option value="anthropic">Anthropic</option>
          </select>
        </div>

        <div className="overflow-x-auto rounded-lg border border-[#272D45] bg-[#101424]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#272D45] text-[#9298AC]">
              <tr>
                <th className="px-4 py-3">Model</th>
                <th className="px-4 py-3">Provider</th>
                <th className="px-4 py-3">Context</th>
                <th className="px-4 py-3">Input $/1M</th>
                <th className="px-4 py-3">Output $/1M</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#272D45]/60 tabular-nums">
              {models.map((m) => (
                <tr key={`${m.provider}:${m.model_id}`} className="hover:bg-[#151A2D]">
                  <td className="px-4 py-3 font-medium text-[#F3F4F6]">
                    {m.display_name}
                  </td>
                  <td className="px-4 py-3 capitalize text-[#9298AC]">
                    {m.provider}
                  </td>
                  <td className="px-4 py-3 text-[#F3F4F6]">
                    {m.context_window.toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-[#36CFFF]">
                    ${m.input_cost_per_1m}
                  </td>
                  <td className="px-4 py-3 text-[#36CFFF]">
                    ${m.output_cost_per_1m}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge
                      status={m.enabled ? "Enabled" : "Disabled"}
                      tone={m.enabled ? "success" : "error"}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </DashboardLayout>
  );
}
