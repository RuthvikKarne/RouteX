"use client";

import { OnboardingTour } from "@/components/OnboardingTour";
import { Sidebar } from "@/components/Sidebar";
import { Topbar } from "@/components/Topbar";

interface DashboardLayoutProps {
  title: string;
  subtitle?: string;
  online?: boolean;
  children: React.ReactNode;
}

export function DashboardLayout({
  title,
  subtitle,
  online = true,
  children,
}: DashboardLayoutProps) {
  return (
    <div className="flex min-h-screen bg-[#080A12] text-[#F3F4F6]">
      <OnboardingTour />
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar title={title} subtitle={subtitle} online={online} />
        <main className="mx-auto w-full max-w-7xl flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
