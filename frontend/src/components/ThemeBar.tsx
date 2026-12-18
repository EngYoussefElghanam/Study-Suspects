"use client";

import { useEffect, useState } from "react";
import { FocusClock } from "./FocusClock";
import Link from "next/link";
import { Moon, Sun, Search } from "lucide-react";

type Theme = "light" | "dark";
const key = "study-suspects-theme";

export function ThemeBar() {
  const [theme, setTheme] = useState<Theme | null>(null);
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => {
      let saved: string | null = null;
      try {
        saved = localStorage.getItem(key);
      } catch {
        /* storage may be blocked */
      }
      const next = saved === "light" || saved === "dark" ? saved : media.matches ? "dark" : "light";
      document.documentElement.dataset.theme = next;
      setTheme(next);
    };
    sync();
    media.addEventListener("change", sync);
    window.addEventListener("storage", sync);
    return () => {
      media.removeEventListener("change", sync);
      window.removeEventListener("storage", sync);
    };
  }, []);
  function toggle() {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    try {
      localStorage.setItem(key, next);
    } catch {
      /* theme still works for this session */
    }
    document.documentElement.dataset.theme = next;
    setTheme(next);
  }
  return (
    <header className="ss-topbar">
      <div className="ss-topbar-inner">
        <Link href="/" className="ss-brand" aria-label="Study Suspects workspace">
          <span className="ss-brand-icon">
            <Search size={22} strokeWidth={3} aria-hidden="true" />
          </span>
          <span>
            Study <strong>Suspects</strong>
          </span>
        </Link>
        <div className="flex items-center gap-2">
          <FocusClock />
          <button
            type="button"
            onClick={toggle}
            className="ss-theme-button"
            aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
          >
            {theme === "dark" ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
            <span>{theme === "dark" ? "Light mode" : "Dark mode"}</span>
          </button>
        </div>
      </div>
    </header>
  );
}
