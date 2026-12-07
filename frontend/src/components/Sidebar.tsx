"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  Boxes,
  Clock,
  Compass,
  Cpu,
  DollarSign,
  FlaskConical,
  GitBranch,
  KeyRound,
  LayoutDashboard,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  Terminal,
  X,
} from "lucide-react";
import { useState } from "react";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/playground", label: "Playground", icon: Terminal },
  { href: "/routing", label: "Routing Explorer", icon: Compass },
  { href: "/requests", label: "Requests", icon: Clock },
  { href: "/models", label: "Models", icon: Boxes },
  { href: "/providers", label: "Providers", icon: Cpu },
  { href: "/analytics/costs", label: "Cost Analytics", icon: DollarSign },
  { href: "/analytics/latency", label: "Latency Analytics", icon: Activity },
  { href: "/evaluations", label: "Evaluations", icon: FlaskConical },
  { href: "/benchmarks", label: "Benchmarks", icon: BarChart3 },
  { href: "/adaptive-routing", label: "Adaptive Routing", icon: GitBranch },
  { href: "/api-keys", label: "API Keys", icon: KeyRound },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const navContent = (
    <div className="flex h-full flex-col bg-[#0B0E18] border-r border-[#272D45]">
      <div className="flex h-14 items-center justify-between border-b border-[#272D45] px-4">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-md bg-[#7957FF] text-xs font-bold text-white shadow-[0_0_14px_rgba(121,87,255,0.45)]">
            RX
          </div>
          {!collapsed && (
            <span className="text-sm font-bold tracking-tight text-[#F3F4F6]">
              RouteX
            </span>
          )}
        </Link>
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="hidden rounded p-1 text-[#9298AC] hover:bg-[#151A2D] hover:text-[#F3F4F6] lg:block"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="rounded p-1 text-[#9298AC] hover:text-[#F3F4F6] lg:hidden"
        >
          <X size={18} />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-2.5">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              title={collapsed ? item.label : undefined}
              className={`flex items-center gap-3 rounded-md px-3 py-2 text-xs font-medium transition-all ${
                active
                  ? "border border-[#7957FF]/50 bg-[#7957FF]/15 text-[#F3F4F6] shadow-[0_0_12px_rgba(121,87,255,0.2)]"
                  : "border border-transparent text-[#9298AC] hover:bg-[#151A2D] hover:text-[#F3F4F6]"
              }`}
            >
              <Icon
                size={16}
                className={active ? "text-[#A78BFA]" : "text-[#9298AC]"}
              />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </Link>
          );
        })}
      </nav>
    </div>
  );

  return (
    <>
      <button
        onClick={() => setMobileOpen(true)}
        className="fixed left-3 top-3 z-40 rounded-md border border-[#272D45] bg-[#101424] p-2 text-[#F3F4F6] lg:hidden"
        aria-label="Open navigation"
      >
        <Menu size={18} />
      </button>

      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 transition-all duration-200 lg:static ${
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        } ${collapsed ? "w-16" : "w-56"}`}
      >
        {navContent}
      </aside>
    </>
  );
}
