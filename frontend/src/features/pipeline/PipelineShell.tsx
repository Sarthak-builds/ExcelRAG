import type { ReactNode } from "react";
import { useTheme } from "../../shared/theme";
import { PIPELINE_ROUTES } from "../../routes";

/** The pipeline explainer: a spine with the stages in order. Everything inside reads recorded files. */
export function PipelineShell({ route, children }: { route: string; children: ReactNode }) {
  const [theme, toggle] = useTheme();
  return (
    <div className="min-h-screen bg-page md:grid md:grid-cols-[15rem_1fr]">
      <a href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }} className="sr-only focus:not-sr-only focus:absolute focus:z-10 focus:bg-card focus:p-2">
        Skip to content
      </a>
      <nav aria-label="Pipeline" className="border-b border-line bg-wash md:sticky md:top-0 md:min-h-screen md:self-start md:border-b-0 md:border-r">
        <div className="px-5 pb-3 pt-5">
          <a href="#/" className="text-lg font-semibold tracking-tight text-ink no-underline">ExcelRAG</a>
          <p className="mt-1 text-sm text-ink-2">How a question travels through the pipeline. Recorded runs, no API needed.</p>
        </div>
        <ul className="m-0 flex list-none gap-x-1 overflow-x-auto whitespace-nowrap px-3 pb-3 md:block md:overflow-visible">
          {PIPELINE_ROUTES.map((r) => {
            const active = route === r.path;
            return (
              <li key={r.path}>
                <a
                  href={`#${r.path}`}
                  aria-current={active ? "page" : undefined}
                  className={`flex items-baseline gap-2 rounded-md px-2 py-1.5 text-[15px] no-underline ${active ? "mark-tint font-semibold text-ink" : "text-ink-2 hover:text-ink"}`}
                >
                  <span className="w-3 text-xs text-ink-3">{r.step}</span>
                  {r.label}
                </a>
              </li>
            );
          })}
        </ul>
        <div className="flex flex-col gap-2 px-5 pb-5 text-sm">
          <a href="#/app/ask" className="text-ink underline underline-offset-2">← Back to the workspace</a>
          <button type="button" onClick={toggle} className="w-fit text-ink-2 underline underline-offset-2 hover:text-ink">
            {theme === "dark" ? "Light theme" : "Dark theme"}
          </button>
        </div>
      </nav>
      <main id="main" tabIndex={-1} className="min-w-0 px-5 py-8 outline-none md:px-10">
        <div className="mx-auto max-w-6xl">{children}</div>
      </main>
    </div>
  );
}
