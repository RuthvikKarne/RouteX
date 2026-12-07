import Link from "next/link";
import { ArrowRight, Cpu, GitBranch, ShieldCheck, Zap } from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#080A12] text-[#F3F4F6]">
      <header className="border-b border-[#272D45] bg-[#0B0E18]/80 px-6 py-4">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-[#7957FF] text-xs font-bold text-white shadow-[0_0_14px_rgba(121,87,255,0.45)]">
              RX
            </div>
            <span className="text-sm font-bold">RouteX</span>
          </div>
          <nav className="hidden items-center gap-6 text-xs text-[#9298AC] sm:flex">
            <Link href="/dashboard" className="hover:text-[#F3F4F6]">
              Overview
            </Link>
            <Link href="/playground" className="hover:text-[#F3F4F6]">
              Playground
            </Link>
            <Link href="/benchmarks" className="hover:text-[#F3F4F6]">
              Benchmarks
            </Link>
          </nav>
          <Link
            href="/dashboard"
            className="rounded-md bg-[#7957FF] px-4 py-2 text-xs font-semibold text-white shadow-[0_0_16px_rgba(121,87,255,0.4)] hover:bg-[#6842FF]"
          >
            Get Started
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-20">
        <div className="max-w-3xl space-y-6">
          <span className="inline-block rounded-full border border-[#7957FF]/40 bg-[#7957FF]/10 px-3 py-1 text-xs text-[#A78BFA]">
            AI Model Routing &amp; LLMOps Platform
          </span>
          <h1 className="text-3xl font-bold leading-tight tracking-tight text-[#F3F4F6] sm:text-5xl">
            Intelligent LLM Routing for Better Quality, Lower Cost and Higher
            Reliability
          </h1>
          <p className="text-sm leading-relaxed text-[#9298AC] sm:text-base">
            Automatically select the best AI model for every request based on
            task classification, prompt complexity, hard budget constraints,
            latency, and live provider reliability.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-md bg-[#7957FF] px-5 py-2.5 text-xs font-semibold text-white shadow-[0_0_20px_rgba(121,87,255,0.45)] hover:bg-[#6842FF]"
            >
              Get Started <ArrowRight size={14} />
            </Link>
            <Link
              href="/playground"
              className="inline-flex items-center gap-2 rounded-md border border-[#272D45] bg-[#101424] px-5 py-2.5 text-xs font-semibold text-[#F3F4F6] hover:bg-[#151A2D]"
            >
              View Demo
            </Link>
          </div>
        </div>

        <div className="mt-16 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: GitBranch,
              title: "Deterministic & Adaptive",
              desc: "Rule-based hard constraints + contextual UCB1 bandit routing.",
            },
            {
              icon: Zap,
              title: "Bounded Fallbacks",
              desc: "Circuit breakers, exponential backoff, and automatic failover.",
            },
            {
              icon: Cpu,
              title: "Multi-Provider Gateway",
              desc: "OpenAI, Anthropic, Gemini, NVIDIA NIM, and Groq behind one API.",
            },
            {
              icon: ShieldCheck,
              title: "Guardrails & Costing",
              desc: "PII/injection scanning and Decimal-precision cost accounting.",
            },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div
                key={f.title}
                className="rounded-lg border border-[#272D45] bg-[#101424] p-5"
              >
                <Icon size={18} className="text-[#A78BFA]" />
                <h2 className="mt-3 text-sm font-semibold text-[#F3F4F6]">
                  {f.title}
                </h2>
                <p className="mt-1.5 text-xs leading-relaxed text-[#9298AC]">
                  {f.desc}
                </p>
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
