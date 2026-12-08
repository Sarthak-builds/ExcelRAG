import { type ReactNode, useEffect, useState } from "react";
import { ROUTES } from "../App";

function useTheme(): [string, () => void] {
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem("theme") ?? (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    } catch {
      return "light";
    }
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("theme", theme);
    } catch {
      /* storage can be blocked: the theme still works for this visit */
    }
  }, [theme]);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))];
}

export function Shell({ route, children }: { route: string; children: ReactNode }) {
  const [theme, toggle] = useTheme();
  return (
    <div className="min-h-screen md:grid md:grid-cols-[15rem_1fr]">
      <a href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }} className="sr-only focus:not-sr-only focus:absolute focus:z-10 focus:bg-paper focus:p-2">
        Skip to content
      </a>
      <nav aria-label="Pipeline" className="border-b md:border-b-0 md:border-r border-rule bg-paper-2 md:min-h-screen md:sticky md:top-0 md:self-start">
        <div className="px-5 pt-5 pb-3">
          <a href="#/" className="font-display text-2xl text-ink no-underline">ExcelRAG</a>
          <p className="text-sm text-ink-2 mt-1">Questions over Indian business spreadsheets, answered with the rows that prove it.</p>
        </div>
        <ul className="flex md:block gap-x-1 overflow-x-auto md:overflow-visible px-3 pb-3 m-0 list-none whitespace-nowrap">
          {ROUTES.map((r) => {
            const active = route === r.path;
            return (
              <li key={r.path}>
                <a
                  href={`#${r.path}`}
                  aria-current={active ? "page" : undefined}
                  className={`flex items-baseline gap-2 rounded-sm px-2 py-1.5 text-[15px] no-underline ${active ? "mark-row text-ink font-semibold" : "text-ink-2 hover:text-ink"}`}
                >
                  <span className="w-3 text-ink-3 text-xs">{r.step}</span>
                  {r.label}
                </a>
              </li>
            );
          })}
        </ul>
        <div className="px-5 pb-5">
          <button
            type="button"
            onClick={toggle}
            className="text-sm text-ink-2 underline underline-offset-2 hover:text-ink"
          >
            {theme === "dark" ? "Use light paper" : "Use dark paper"}
          </button>
        </div>
      </nav>
      <main id="main" tabIndex={-1} className="ledger px-5 py-8 md:px-10 min-w-0 outline-none">
        <div className="mx-auto max-w-6xl reveal">{children}</div>
      </main>
    </div>
  );
}
