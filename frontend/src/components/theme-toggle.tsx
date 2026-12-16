"use client";

import { useSyncExternalStore } from "react";
import { Moon, Sun } from "lucide-react";

import { THEME_KEY as KEY } from "@/lib/theme-boot";

export type Theme = "light" | "night";

function current(): Theme { return document.documentElement.dataset.theme === "light" ? "light" : "night"; }
function subscribe(listener: () => void) {
  window.addEventListener("flowops:theme", listener);
  return () => window.removeEventListener("flowops:theme", listener);
}

function apply(theme: Theme) {
  const root = document.documentElement;
  root.classList.add("theme-switching");
  if (theme === "light") root.dataset.theme = "light"; else delete root.dataset.theme;
  try { localStorage.setItem(KEY, theme); } catch { /* private mode: still switches for this visit */ }
  window.dispatchEvent(new Event("flowops:theme"));
  window.setTimeout(() => root.classList.remove("theme-switching"), 250);
}

export function ThemeToggle() {
  const theme = useSyncExternalStore(subscribe, current, () => "night" as Theme);
  return <div className="theme-toggle" role="group" aria-label="Colour theme">
    <button type="button" aria-pressed={theme === "light"} onClick={() => apply("light")} title="Light mode"><Sun size={14}/><span>Light</span></button>
    <button type="button" aria-pressed={theme === "night"} onClick={() => apply("night")} title="Night mode"><Moon size={14}/><span>Night</span></button>
  </div>;
}
