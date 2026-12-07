"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/ui";
import { API_BASE } from "@/lib/api";

interface KeyRow {
  id: string;
  name: string;
  masked: string;
  created: string;
  status: "Active" | "Revoked";
}

export default function ApiKeysPage() {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [newRawKey, setNewRawKey] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

  const { data: keys = [], isLoading } = useQuery<KeyRow[]>({
    queryKey: ["api-keys"],
    queryFn: async () => {
      const res = await fetch(`${API_BASE}/api-keys`);
      if (!res.ok) throw new Error("Failed to load API keys");
      return res.json();
    },
  });

  const handleCreate = async () => {
    if (!name.trim() || creating) return;
    setCreating(true);
    try {
      const res = await fetch(`${API_BASE}/api-keys`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name.trim() }),
      });
      if (res.ok) {
        const created = await res.json();
        setNewRawKey(created.raw_key ?? null);
        setName("");
        await queryClient.invalidateQueries({ queryKey: ["api-keys"] });
      }
    } finally {
      setCreating(false);
    }
  };

  const handleRevoke = async (id: string) => {
    const res = await fetch(`${API_BASE}/api-keys/${id}/revoke`, {
      method: "POST",
    });
    if (res.ok) {
      await queryClient.invalidateQueries({ queryKey: ["api-keys"] });
    }
  };

  return (
    <DashboardLayout title="API Keys" subtitle="Access Tokens">
      <div className="space-y-4">
        <div className="flex gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="New key name..."
            className="w-64 rounded-md border border-[#272D45] bg-[#101424] px-3 py-2 text-xs text-[#F3F4F6]"
          />
          <button
            onClick={handleCreate}
            disabled={creating}
            className="rounded-md bg-[#7957FF] px-4 py-2 text-xs font-semibold text-white hover:bg-[#6842FF] disabled:opacity-50"
          >
            {creating ? "Creating..." : "+ Create API Key"}
          </button>
        </div>

        {newRawKey && (
          <div className="flex items-center justify-between gap-3 rounded-lg border border-[#22C55E]/40 bg-[#22C55E]/10 p-3 text-xs text-[#F3F4F6]">
            <div>
              <span className="font-semibold text-[#22C55E]">
                Copy your new API key now
              </span>{" "}
              (it will not be shown again):{" "}
              <code className="ml-1 rounded bg-[#080A12] px-2 py-0.5 font-mono text-[#36CFFF]">
                {newRawKey}
              </code>
            </div>
            <button
              onClick={() => setNewRawKey(null)}
              className="text-[#9298AC] hover:text-white"
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="overflow-x-auto rounded-lg border border-[#272D45] bg-[#101424]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#272D45] text-[#9298AC]">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Key (Masked)</th>
                <th className="px-4 py-3">Created</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#272D45]/60">
              {isLoading ? (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-[#9298AC]">
                    Loading API keys...
                  </td>
                </tr>
              ) : keys.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-[#9298AC]">
                    No API keys created yet.
                  </td>
                </tr>
              ) : (
                keys.map((k) => (
                <tr key={k.id}>
                  <td className="px-4 py-3 text-[#F3F4F6]">{k.name}</td>
                  <td className="px-4 py-3 text-[#9298AC]">{k.masked}</td>
                  <td className="px-4 py-3 text-[#9298AC]">{k.created}</td>
                  <td className="px-4 py-3">
                    <StatusBadge
                      status={k.status}
                      tone={k.status === "Active" ? "success" : "error"}
                    />
                  </td>
                  <td className="px-4 py-3">
                    {k.status === "Active" && (
                      <button
                        onClick={() => handleRevoke(k.id)}
                        className="text-xs text-[#EF4444] hover:underline"
                      >
                        Revoke
                      </button>
                    )}
                  </td>
                </tr>
              ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </DashboardLayout>
  );
}
