"use client";

import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/ui";
import { api, RoutingDecision } from "@/lib/api";

export default function RoutingExplorerPage() {
  const [prompt, setPrompt] = useState(
    "Write a Python function to find the longest substring without repeating characters."
  );
  const [decision, setDecision] = useState<RoutingDecision | null>(null);
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async () => {
    setLoading(true);
    try {
      const res = await api.previewRoute(prompt);
      setDecision(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout title="Routing Explorer" subtitle="Decision Inspector">
      <div className="space-y-6">
        <div className="flex flex-col gap-3 rounded-lg border border-[#272D45] bg-[#101424] p-4 sm:flex-row">
          <input
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="flex-1 rounded-md border border-[#272D45] bg-[#080A12] px-3 py-2 text-xs text-[#F3F4F6] focus:border-[#7957FF] focus:outline-none"
          />
          <button
            onClick={handleAnalyze}
            disabled={loading}
            className="rounded-md bg-[#7957FF] px-4 py-2 text-xs font-semibold text-white hover:bg-[#6842FF] disabled:opacity-50"
          >
            {loading ? "Analyzing..." : "Analyze"}
          </button>
        </div>

        {decision && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="rounded-lg border border-[#272D45] bg-[#101424] p-5 lg:col-span-6">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-[#F3F4F6]">
                  Routing Decision
                </h2>
                <StatusBadge status="Selected" tone="success" />
              </div>
              <div className="mt-4 space-y-2.5 text-xs">
                <div className="flex justify-between">
                  <span className="text-[#9298AC]">Model</span>
                  <span className="text-[#36CFFF]">
                    {decision.selected_provider}/{decision.selected_model}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#9298AC]">Task</span>
                  <span className="capitalize text-[#F3F4F6]">
                    {decision.task_category}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#9298AC]">Complexity</span>
                  <span className="text-[#F3F4F6]">
                    {decision.complexity_score}
                  </span>
                </div>
                <div className="pt-2 text-[#9298AC]">{decision.explanation}</div>
              </div>
            </div>

            <div className="rounded-lg border border-[#272D45] bg-[#101424] p-5 lg:col-span-6">
              <h2 className="mb-3 text-sm font-semibold text-[#F3F4F6]">
                Candidate Models
              </h2>
              <div className="space-y-2">
                {decision.candidate_scores.map((c) => (
                  <div
                    key={`${c.provider}:${c.model_id}`}
                    className="flex items-center justify-between rounded border border-[#272D45] bg-[#151A2D] px-3 py-2 text-xs"
                  >
                    <span className="text-[#F3F4F6]">
                      {c.provider}/{c.model_id}
                    </span>
                    <StatusBadge
                      status={c.final_score.toFixed(3)}
                      tone="purple"
                    />
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
