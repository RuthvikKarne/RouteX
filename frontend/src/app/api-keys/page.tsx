"use client";

import { useState } from "react";
import { DashboardLayout } from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/ui";

interface KeyRow {
  id: string;
  name: string;
  masked: string;
  created: string;
  status: "Active" | "Revoked";
}

export default function ApiKeysPage() {
  const [keys, setKeys] = useState<KeyRow[]>([
    {
      id: "1",
      name: "Production",
      masked: "rx_live_************",
      created: "2026-12-07",
      status: "Active",
    },
  ]);
  const [name, setName] = useState("");

  const handleCreate = () => {
    if (!name.trim()) return;
    setKeys((prev) => [
      {
        id: String(Date.now()),
        name: name.trim(),
        masked: `rx_${Math.random().toString(36).slice(2, 6)}_************`,
        created: new Date().toISOString().slice(0, 10),
        status: "Active",
      },
      ...prev,
    ]);
    setName("");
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
            className="rounded-md bg-[#7957FF] px-4 py-2 text-xs font-semibold text-white hover:bg-[#6842FF]"
          >
            + Create API Key
          </button>
        </div>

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
              {keys.map((k) => (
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
                        onClick={() =>
                          setKeys((prev) =>
                            prev.map((x) =>
                              x.id === k.id ? { ...x, status: "Revoked" } : x
                            )
                          )
                        }
                        className="text-xs text-[#EF4444] hover:underline"
                      >
                        Revoke
                      </button>
                    )}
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
