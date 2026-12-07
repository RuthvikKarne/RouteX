import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RouteX — Adaptive LLM Gateway",
  description: "Adaptive LLM Gateway and LLMOps Control Plane",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="antialiased">{children}</body>
    </html>
  );
}
