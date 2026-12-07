"use client";

import { useEffect } from "react";
import { driver } from "driver.js";
import "driver.js/dist/driver.css";

const TOUR_STORAGE_KEY = "routex_onboarding_tour_done";

export function startOnboardingTour() {
  const driverObj = driver({
    showProgress: true,
    animate: true,
    overlayColor: "rgba(8, 10, 18, 0.78)",
    steps: [
      {
        element: 'a[href="/settings"]',
        popover: {
          title: "1. Add your Provider API Keys",
          description:
            "Start in Settings to add your OpenAI, Gemini, Anthropic, Groq, or NVIDIA API keys so RouteX can route live requests.",
          side: "right",
          align: "start",
        },
      },
      {
        element: 'a[href="/dashboard"]',
        popover: {
          title: "2. Live Telemetry Overview",
          description:
            "Track total requests, cost, average latency, success rate, and model distribution in real time.",
          side: "right",
          align: "start",
        },
      },
      {
        element: 'a[href="/playground"]',
        popover: {
          title: "3. Test in the Playground",
          description:
            "Send prompts and inspect which model RouteX selects, why it won, and the exact cost and latency.",
          side: "right",
          align: "start",
        },
      },
      {
        element: 'a[href="/routing"]',
        popover: {
          title: "4. Routing Explorer",
          description:
            "Preview routing decisions, eligibility filtering, and scoring weights before sending live traffic.",
          side: "right",
          align: "start",
        },
      },
    ],
    onDestroyed: () => {
      try {
        localStorage.setItem(TOUR_STORAGE_KEY, "1");
      } catch {
        // ignore storage errors
      }
    },
  });

  driverObj.drive();
}

export function OnboardingTour() {
  useEffect(() => {
    try {
      if (localStorage.getItem(TOUR_STORAGE_KEY)) return;
    } catch {
      return;
    }
    const timer = setTimeout(() => {
      startOnboardingTour();
    }, 600);
    return () => clearTimeout(timer);
  }, []);

  return null;
}
