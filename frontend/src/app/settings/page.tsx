"use client";

import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "https://routex-backend-anlr.onrender.com";

const PROVIDERS = [
  { id: "openai", label: "OpenAI", placeholder: "sk-..." },
  { id: "gemini", label: "Google Gemini", placeholder: "AIza..." },
  { id: "anthropic", label: "Anthropic", placeholder: "sk-ant-..." },
  { id: "groq", label: "Groq", placeholder: "gsk_..." },
  { id: "nvidia", label: "NVIDIA NIM", placeholder: "nvapi-..." },
];

export default function SettingsPage() {
  const [orgName, setOrgName] = useState("RouteX");
  const [defaultPolicy, setDefaultPolicy] = useState("deterministic-default");
  const [saved, setSaved] = useState(false);
  const [keys, setKeys] = useState<Record<string, string>>({});
  const [keyStatus, setKeyStatus] = useState<string | null>(null);
  const [savingKeys, setSavingKeys] = useState(false);

  async function handleSaveKeys(e: React.FormEvent) {
    e.preventDefault();
    setSavingKeys(true);
    setKeyStatus(null);
    try {
      const entries = Object.entries(keys).filter(([, v]) => v.trim().length > 0);
      if (entries.length === 0) {
        setKeyStatus("Enter at least one API key to save.");
        return;
      }
      await Promise.all(
        entries.map(([provider, api_key]) =>
          fetch(`${API_BASE}/api/v1/providers/keys`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ provider, api_key }),
          }).then((res) => {
            if (!res.ok) throw new Error(`Failed for ${provider}`);
          })
        )
      );
      setKeyStatus("Provider API keys saved on server.");
      setKeys({});
    } catch {
      setKeyStatus("Failed to save keys. Check backend connection.");
    } finally {
      setSavingKeys(false);
    }
  }

  return (
    <DashboardLayout title="Settings" subtitle="Workspace Configuration">
      <div className="space-y-6">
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

        <form
          onSubmit={handleSaveKeys}
          className="max-w-3xl space-y-5 rounded-lg border border-[#272D45] bg-[#101424] p-6"
        >
          <div>
            <h2 className="text-sm font-semibold text-[#F3F4F6]">
              Provider API Keys
            </h2>
            <p className="mt-1 text-xs text-[#9298AC]">
              Keys are sent to your RouteX backend and kept server-side.
            </p>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {PROVIDERS.map((p) => (
              <div key={p.id}>
                <label className="mb-1.5 block text-xs text-[#9298AC]">
                  {p.label}
                </label>
                <input
                  type="password"
                  autoComplete="off"
                  placeholder={p.placeholder}
                  value={keys[p.id] ?? ""}
                  onChange={(e) =>
                    setKeys((prev) => ({ ...prev, [p.id]: e.target.value }))
                  }
                  className="w-full rounded border border-[#272D45] bg-[#080A12] px-3 py-2 text-xs text-[#F3F4F6] placeholder:text-[#9298AC]/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#7957FF]/60"
                />
              </div>
            ))}
          </div>
          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={savingKeys}
              className="rounded-md bg-[#7957FF] px-4 py-2 text-xs font-semibold text-white hover:bg-[#6842FF] disabled:opacity-50"
            >
              {savingKeys ? "Saving..." : "Save API Keys"}
            </button>
            {keyStatus && (
              <span className="text-xs text-[#22C55E]">{keyStatus}</span>
            )}
          </div>
        </form>
      </div>
    </DashboardLayout>
  );
}
