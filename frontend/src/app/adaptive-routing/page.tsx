"use client";

import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/ui";

export default function AdaptiveRoutingPage() {
  const [enabled, setEnabled] = useState(true);
  const [algorithm, setAlgorithm] = useState("ucb1");
  const [exploration, setExploration] = useState(0.1);

  return (
    <DashboardLayout title="Adaptive Routing" subtitle="Contextual Bandit">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="space-y-4 rounded-lg border border-[#272D45] bg-[#101424] p-5">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-[#F3F4F6]">
              Enable Adaptive Routing
            </span>
            <button
              onClick={() => setEnabled(!enabled)}
              className={`rounded-full px-3 py-1 text-xs font-medium ${
                enabled
                  ? "bg-[#7957FF] text-white"
                  : "border border-[#272D45] bg-[#151A2D] text-[#9298AC]"
              }`}
            >
              {enabled ? "Enabled" : "Disabled"}
            </button>
          </div>
          <div className="space-y-2 text-xs">
            <label className="block text-[#9298AC]">Algorithm</label>
            <select
              value={algorithm}
              onChange={(e) => setAlgorithm(e.target.value)}
              className="w-full rounded border border-[#272D45] bg-[#080A12] px-3 py-2 text-[#F3F4F6]"
            >
              <option value="ucb1">UCB1 (Upper Confidence Bound)</option>
              <option value="thompson">Thompson Sampling</option>
            </select>
          </div>
          <div className="space-y-2 text-xs">
            <label className="block text-[#9298AC]">
              Exploration Rate: {exploration}
            </label>
            <input
              type="range"
              min="0"
              max="0.5"
              step="0.05"
              value={exploration}
              onChange={(e) => setExploration(Number(e.target.value))}
              className="w-full accent-[#7957FF]"
            />
          </div>
        </div>

        <div className="rounded-lg border border-[#272D45] bg-[#101424] p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#F3F4F6]">
              Policy Version
            </h2>
            <StatusBadge status="adaptive-v1 (Active)" tone="purple" />
          </div>
          <p className="mt-3 text-xs leading-relaxed text-[#9298AC]">
            Hard eligibility constraints are always enforced before bandit
            scoring. Outputs below the minimum quality threshold (0.60) receive
            zero reward.
          </p>
        </div>
      </div>
    </DashboardLayout>
  );
}
