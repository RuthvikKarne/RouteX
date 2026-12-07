"use client";

interface TopbarProps {
  title: string;
  subtitle?: string;
  online?: boolean;
}

export function Topbar({ title, subtitle, online = true }: TopbarProps) {
  return (
    <header className="flex h-14 items-center justify-between border-b border-[#272D45] bg-[#0B0E18]/80 px-6 pl-14 lg:pl-6">
      <div className="flex items-center gap-3">
        <h1 className="text-sm font-semibold text-[#F3F4F6]">{title}</h1>
        {subtitle && (
          <span className="hidden text-xs text-[#9298AC] sm:inline">
            / {subtitle}
          </span>
        )}
      </div>

      <div className="flex items-center gap-2 rounded-full border border-[#272D45] bg-[#101424] px-3 py-1 text-xs">
        <span
          className={`h-2 w-2 rounded-full ${
            online ? "bg-[#22C55E]" : "bg-[#EF4444]"
          }`}
        />
        <span className="text-[#9298AC]">
          {online ? "Gateway Online" : "Gateway Offline"}
        </span>
      </div>
    </header>
  );
}
