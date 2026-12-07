"use client";

import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";

export default function SettingsPage() {
  const [orgName, setOrgName] = useState("RouteX");
  const [defaultPolicy, setDefaultPolicy] = useState("deterministic-default");
  const [saved, setSaved] = useState(false);

  return (
    <DashboardLayout title="Settings" subtitle="Workspace Configuration">
      <div className="max-w-3xl space-y-6 rounded-lg border border-[#272D45] bg-[#101424] p-6">
        <h2 className="text-sm font-semibold text-[#F3F4F6]">
          General Settings
        </h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs text-[#9298AC]">
              Organization Name
            </label>
            <input
              value={orgName}
              onChange={(e) => setOrgName(e.target.value)}
              className="w-full rounded border border-[#272D45] bg-[#080A12] px-3 py-2 text-xs text-[#F3F4F6]"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs text-[#9298AC]">
              Default Routing Policy
            </label>
            <select
              value={defaultPolicy}
              onChange={(e) => setDefaultPolicy(e.target.value)}
              className="w-full rounded border border-[#272D45] bg-[#080A12] px-3 py-2 text-xs text-[#F3F4F6]"
            >
              <option value="deterministic-default">
                Balanced (Quality + Cost)
              </option>
              <option value="adaptive-ucb1">Adaptive (UCB1)</option>
            </select>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setSaved(true)}
            className="rounded-md bg-[#7957FF] px-4 py-2 text-xs font-semibold text-white hover:bg-[#6842FF]"
          >
            Save Changes
          </button>
          {saved && (
            <span className="text-xs text-[#22C55E]">Settings saved.</span>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}
