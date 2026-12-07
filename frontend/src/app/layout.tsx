import type { Metadata } from "next";
import { QueryProvider } from "@/components/QueryProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "RouteX — Intelligent LLM Routing & LLMOps",
  description:
    "Intelligent LLM Routing for Better Quality, Lower Cost and Higher Reliability",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="antialiased bg-[#080A12] text-[#F3F4F6]">
        <QueryProvider>{children}</QueryProvider>
      </body>
    </html>
  );
}
