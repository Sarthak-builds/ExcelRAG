import type { ReactNode } from "react";
import { ThemeToggle } from "../../shared/ThemeToggle";
import { WORKSPACE_ROUTES } from "../../routes";

/** The live workspace: a top bar and a page of cards. Everything inside calls the API. */
export function WorkspaceShell({ route, children }: { route: string; children: ReactNode }) {
  return (
    <div className="min-h-screen bg-page">
      <a href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }} className="sr-only focus:not-sr-only focus:absolute focus:z-10 focus:bg-card focus:p-2">
        Skip to content
      </a>
      <header className="sticky top-0 z-10 px-4 pt-4">
        <div className="mx-auto flex max-w-3xl items-center gap-x-4 rounded-full border border-line bg-wash py-2 pl-5 pr-2">
          <a href="#/" className="text-base font-semibold tracking-tight text-ink no-underline">ExcelRAG</a>
          <nav aria-label="Workspace" className="flex gap-1">
            {WORKSPACE_ROUTES.map((r) => (
              <a
                key={r.path}
                href={`#${r.path}`}
                aria-current={route === r.path ? "page" : undefined}
                className={`rounded-full px-3.5 py-1.5 text-sm no-underline ${route === r.path ? "bg-card font-medium text-ink" : "text-ink-2 hover:text-ink"}`}
              >
                {r.label}
              </a>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-1 text-sm">
            <a href="#/pipeline" className="hidden whitespace-nowrap rounded-full px-3 py-1.5 text-ink-2 no-underline hover:text-ink sm:block">How it works</a>
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main id="main" tabIndex={-1} className="mx-auto max-w-5xl px-5 py-10 outline-none md:px-8">
        {children}
      </main>
    </div>
  );
}
