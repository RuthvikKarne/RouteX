"use client";

export function MetricCard({
  label,
  value,
  delta,
  accent = "purple",
}: {
  label: string;
  value: string;
  delta?: string;
  accent?: "purple" | "cyan" | "green" | "amber";
}) {
  const accentColor = {
    purple: "border-t-[#7957FF]",
    cyan: "border-t-[#36CFFF]",
    green: "border-t-[#22C55E]",
    amber: "border-t-[#F59E0B]",
  }[accent];

  return (
    <div
      className={`rounded-lg border border-[#272D45] border-t-2 ${accentColor} bg-[#101424] p-4 transition-colors hover:bg-[#151A2D]`}
    >
      <div className="text-xs font-medium text-[#9298AC]">{label}</div>
      <div className="mt-2 text-2xl font-bold tabular-nums text-[#F3F4F6]">
        {value}
      </div>
      {delta && <div className="mt-1 text-xs text-[#22C55E]">{delta}</div>}
    </div>
  );
}

export function StatusBadge({
  status,
  tone = "neutral",
}: {
  status: string;
  tone?: "success" | "warning" | "error" | "purple" | "neutral";
}) {
  const styles = {
    success: "border-[#22C55E]/40 bg-[#22C55E]/10 text-[#22C55E]",
    warning: "border-[#F59E0B]/40 bg-[#F59E0B]/10 text-[#F59E0B]",
    error: "border-[#EF4444]/40 bg-[#EF4444]/10 text-[#EF4444]",
    purple: "border-[#7957FF]/40 bg-[#7957FF]/15 text-[#A78BFA]",
    neutral: "border-[#272D45] bg-[#151A2D] text-[#9298AC]",
  }[tone];

  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 text-[11px] font-medium ${styles}`}
    >
      {status}
    </span>
  );
}

export function EmptyState({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-dashed border-[#272D45] bg-[#101424] p-8 text-center text-xs text-[#9298AC]">
      {message}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-[#EF4444]/40 bg-[#EF4444]/10 p-4 text-xs text-[#EF4444]">
      {message}
    </div>
  );
}
