import { useEffect } from "react";
import { FLOW, STAGES } from "../lib/docs";

/** The whole life of a file and a question, from upload to a checked answer. Reached only by the
 *  address /documentation: it is not in the app menu, and search engines are told not to list it. */
export function DocumentationPage() {
  useEffect(() => {
    document.title = "How ExcelRAG works";
    const meta = document.createElement("meta");
    meta.name = "robots";
    meta.content = "noindex";
    document.head.appendChild(meta);
    return () => meta.remove();
  }, []);

  return (
    <div className="min-h-screen bg-page px-5 py-8 md:px-10">
      <div className="mx-auto max-w-6xl md:grid md:grid-cols-[14rem_1fr] md:gap-10">
        <nav aria-label="On this page" className="md:sticky md:top-8 md:self-start mb-8 md:mb-0 print:hidden">
          <a href="/#/" className="font-semibold tracking-tight text-2xl text-ink no-underline">ExcelRAG</a>
          <p className="text-sm text-ink-2 mt-1">How it works, from file to answer.</p>
          <ol className="mt-4 p-0 list-none text-[15px]">
            {STAGES.map((stage, index) => (
              <li key={stage.id}>
                <a href={`#${stage.id}`} className="flex gap-2 py-1 text-ink-2 hover:text-ink no-underline">
                  <span className="w-5 text-ink-3 text-sm tabular-nums">{index + 1}</span>
                  {stage.title}
                </a>
              </li>
            ))}
          </ol>
          <a href="/#/app/ask" className="mt-4 inline-block text-sm underline underline-offset-2">Open the workspace</a>
        </nav>

        <main className="min-w-0">
          <h1 className="text-4xl">How ExcelRAG works</h1>
          <p className="mt-3 max-w-2xl text-ink-2">
            A person uploads a spreadsheet and asks a question. The system answers with the rows that prove it, or says it
            does not know. This page follows one file and one question through every stage.
          </p>

          <ol aria-label="The flow in one line" className="mt-6 flex flex-wrap items-center gap-x-2 gap-y-2 p-0 list-none">
            {FLOW.map((name, index) => (
              <li key={name} className="flex items-center gap-2">
                <span className="rounded-md border border-line bg-card px-2 py-1 text-sm">{name}</span>
                {index < FLOW.length - 1 ? <span aria-hidden="true" className="text-ink-3">›</span> : null}
              </li>
            ))}
          </ol>

          {STAGES.map((stage, index) => (
            <section key={stage.id} id={stage.id} className="mt-12 border-t border-line pt-6 scroll-mt-6">
              <div className="flex items-baseline gap-3">
                <span className="font-semibold tracking-tight text-3xl text-ink-3 tabular-nums">{index + 1}</span>
                <h2 className="text-3xl">{stage.title}</h2>
              </div>
              <p className="mt-2 max-w-prose text-lg text-ink-2">{stage.summary}</p>
              <ul className="mt-4 max-w-prose pl-5 space-y-2">
                {stage.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ul>
              <dl className="mt-4 grid gap-y-1 gap-x-4 text-sm sm:grid-cols-[6rem_1fr]">
                <dt className="text-ink-2">Code</dt>
                <dd className="m-0 flex flex-wrap gap-x-3 gap-y-1">
                  {stage.code.map((path) => (
                    <code key={path} className="text-[13px]">{path}</code>
                  ))}
                </dd>
                {stage.adr ? (
                  <>
                    <dt className="text-ink-2">Decision</dt>
                    <dd className="m-0">{stage.adr}</dd>
                  </>
                ) : null}
                {stage.see ? (
                  <>
                    <dt className="text-ink-2">See it</dt>
                    <dd className="m-0"><a href={`/${stage.see.href}`}>{stage.see.label}</a></dd>
                  </>
                ) : null}
              </dl>
            </section>
          ))}
        </main>
      </div>
    </div>
  );
}
