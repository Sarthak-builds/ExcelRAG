import { useEffect, useState } from "react";

/** What the toggle button is called for a screen reader: the theme it switches to. */
export function themeToggleLabel(theme: string): string {
  return theme === "dark" ? "Switch to light theme" : "Switch to dark theme";
}

/** Light or dark, remembered per browser. Storage can be blocked: the theme still works for the visit. */
export function useTheme(): [string, () => void] {
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem("theme") ?? "dark";
    } catch {
      return "dark";
    }
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("theme", theme);
    } catch {
      /* ignored on purpose */
    }
  }, [theme]);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))];
}
