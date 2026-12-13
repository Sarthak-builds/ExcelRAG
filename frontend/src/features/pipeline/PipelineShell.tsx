import { ArrowLeft } from "lucide-react";
import type { ReactNode } from "react";
import { ThemeToggle } from "../../shared/ThemeToggle";
import { PIPELINE_ROUTES } from "../../routes";

/** The pipeline explainer: a spine with the stages in order. Everything inside reads recorded files. */
export function PipelineShell({ route, children }: { route: string; children: ReactNode }) {
  return (
    <div className="min-h-screen bg-page">
      <a href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }} className="sr-only focus:not-sr-only focus:absolute focus:z-30 focus:bg-card focus:p-2">
        Skip to content
      </a>
      <header className="sticky top-0 z-20 flex h-14 items-center gap-1 border-b border-line bg-wash px-3 md:px-5">
        <a
          href="#/app/ask"
          aria-label="Back to the workspace"
          title="Back to the workspace"
          className="inline-flex size-9 items-center justify-center rounded-full text-ink-2 no-underline hover:text-ink"
        >
          <ArrowLeft aria-hidden className="size-[18px]" />
        </a>
        <a href="#/" className="text-lg font-semibold tracking-tight text-ink no-underline">ExcelRAG</a>
        <ThemeToggle className="ml-auto" />
      </header>
      <div className="md:grid md:grid-cols-[15rem_1fr]">
        <nav aria-label="Pipeline" className="border-b border-line bg-wash md:sticky md:top-14 md:h-[calc(100vh-3.5rem)] md:self-start md:overflow-y-auto md:border-b-0 md:border-r">
          <p className="m-0 hidden px-5 pb-4 pt-5 text-sm leading-relaxed text-ink-2 md:block">
            How a question travels through the pipeline. Recorded runs, no API needed.
          </p>
          <ul className="m-0 flex list-none gap-1 overflow-x-auto px-3 py-2 [scrollbar-width:none] md:block md:space-y-0.5 md:overflow-visible md:pb-6 md:pt-0">
            {PIPELINE_ROUTES.map((r) => {
              const active = route === r.path;
              return (
                <li key={r.path} className="shrink-0">
                  <a
                    href={`#${r.path}`}
                    aria-current={active ? "page" : undefined}
                    className={`flex items-baseline gap-2.5 whitespace-nowrap rounded-lg border border-transparent px-3 py-2 text-[15px] no-underline ${active ? "mark-tint font-semibold text-ink" : "text-ink-2 hover:text-ink"}`}
                  >
                    {r.step ? <span className="w-3 text-xs text-ink-3">{r.step}</span> : <span aria-hidden className="hidden w-3 md:block" />}
                    {r.label}
                  </a>
                </li>
              );
            })}
          </ul>
        </nav>
        <main id="main" tabIndex={-1} className="min-w-0 px-5 py-8 outline-none md:px-10 md:py-10">
          <div className="mx-auto max-w-6xl">{children}</div>
        </main>
      </div>
    </div>
  );
}
