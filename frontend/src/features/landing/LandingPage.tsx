import { DottedGlow } from "../../shared/DottedGlow";
import { ThemeToggle } from "../../shared/ThemeToggle";
import { CellBand } from "./CellBand";
import { DemoWindow } from "./DemoWindow";
import { Guarantees } from "./Guarantees";
import { WaitlistSection } from "./WaitlistSection";

const STEPS = [
  ["Read the sheet", "Finds the header, merged cells, totals and notes. Every row keeps its Excel row number."],
  ["Split into row-groups", "A few rows at a time, each with its header, so a number never loses its label."],
  ["Search three ways", "Keywords, meaning, and a merge of both by rank, so an exact invoice number and a vague question both work."],
  ["Calculate with SQL", "Totals and counts come from the database. The model never does the arithmetic."],
  ["Answer, or decline", "Every number must appear in a cited source. If the rows do not hold the answer, the system says so."],
] as const;

const FAQ = [
  ["What if the files do not hold the answer?", "The system says so and gives no answer. A decline is a result, not an error."],
  ["Who can see my rows?", "Only people in the access groups you set when you upload. The check runs inside the search itself, so a restricted row never reaches the model."],
  ["Which files and languages work?", "Excel .xlsx files. Ask in English, Hindi, or a mix of both."],
  ["Where do the numbers come from?", "Totals and counts are calculated by SQL on your tables. Every number in an answer must appear in a source the answer cites."],
] as const;

export function LandingPage() {
  return (
    <div className="min-h-screen overflow-x-clip bg-page px-5 md:px-10">
      <div className="mx-auto max-w-6xl">
        <header className="sticky top-0 z-10 pt-4">
          <div className="mx-auto flex max-w-2xl items-center gap-x-3 rounded-full border border-line bg-wash py-2 pl-5 pr-2">
            <span className="text-base font-semibold tracking-tight">ExcelRAG</span>
            <nav aria-label="Main" className="ml-auto flex items-center gap-1 text-sm">
              <a href="#/pipeline" className="hidden rounded-full px-3 py-1.5 text-ink-2 no-underline hover:text-ink sm:block">How it works</a>
              <a href="#waitlist" className="hidden rounded-full px-3 py-1.5 text-ink-2 no-underline hover:text-ink sm:block">Join waitlist</a>
              <a href="#/app/ask" className="rounded-full bg-ink px-4 py-1.5 font-medium text-page no-underline hover:bg-ink-2">Open workspace</a>
              <ThemeToggle />
            </nav>
          </div>
        </header>

        <div className="relative">
          {/* Dots fade out toward the bottom, so the demo window below sits on a calm page. */}
          <DottedGlow className="pointer-events-none [mask-image:radial-gradient(ellipse_75%_80%_at_50%_30%,#000_0%,transparent_100%)]" />
        <section className="relative mx-auto flex max-w-5xl flex-col items-center px-2 pb-12 pt-14 text-center md:pt-20">
          <h1 className="display max-w-4xl">Ask your spreadsheets. Get the row that proves it.</h1>
          <p className="mt-5 max-w-xl text-lg leading-relaxed text-ink-2">
            Questions about GST invoices, stock lists and ledgers, in English or Hindi. When the files do not hold the answer, ExcelRAG says so and stops.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <a href="#/app/ask" className="rounded-full bg-ink px-6 py-3 font-medium text-page no-underline hover:bg-ink-2">Open the workspace</a>
            <a href="#/pipeline" className="rounded-full border border-line px-6 py-3 font-medium text-ink no-underline hover:border-ink-3">See how it works</a>
          </div>
        </section>
        </div>

        <section aria-label="Recorded examples" className="pb-24">
          <DemoWindow />
        </section>

        <Guarantees />

        <section aria-labelledby="steps" className="mx-auto grid max-w-5xl gap-10 border-t border-dotted border-line py-20 lg:grid-cols-[20rem_minmax(0,1fr)] lg:gap-16">
          <div className="lg:sticky lg:top-28 lg:self-start">
            <h2 id="steps" className="text-4xl font-medium leading-tight tracking-tight">From a file to a cited answer</h2>
            <p className="mt-4 max-w-xs text-ink-2">Five steps. Each one keeps the Excel row number, so you can always check the source.</p>
          </div>
          <ol className="relative m-0 list-none p-0">
            {STEPS.map(([title, text], i) => (
              <li key={title} className="relative flex gap-5 pb-8 last:pb-0">
                {i < STEPS.length - 1 ? <span aria-hidden className="absolute left-5 top-11 h-[calc(100%-2.75rem)] w-px bg-line" /> : null}
                <span className="z-[1] flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-line bg-wash text-base font-medium">{i + 1}</span>
                <div className="min-w-0 flex-1 rounded-2xl border border-line bg-card px-5 py-4">
                  <h3 className="text-xl font-medium">{title}</h3>
                  <p className="m-0 mt-1.5 max-w-xl text-ink-2">{text}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>

        <section aria-labelledby="faq" className="mx-auto max-w-3xl border-t border-dotted border-line py-20">
          <div className="text-center">
            <h2 id="faq" className="text-4xl font-medium leading-tight tracking-tight">Questions people ask</h2>
          </div>
          <div className="mt-10 space-y-3">
            {FAQ.map(([question, answer]) => (
              <details key={question} className="group rounded-2xl border border-line bg-card px-5 py-4 open:bg-wash hover:border-ink-3">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-lg font-medium [&::-webkit-details-marker]:hidden">
                  {question}
                  <span aria-hidden className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-line text-ink-2 group-open:hidden">+</span>
                  <span aria-hidden className="hidden h-7 w-7 shrink-0 items-center justify-center rounded-full border border-line text-ink-2 group-open:flex">−</span>
                </summary>
                <p className="m-0 mt-3 max-w-xl text-ink-2">{answer}</p>
              </details>
            ))}
          </div>
        </section>

        <WaitlistSection />

        <section aria-labelledby="ready" className="pb-24 pt-8">
          <div className="mx-auto max-w-4xl rounded-3xl border border-line bg-wash px-6 py-16 text-center md:px-16 md:py-20">
            <h2 id="ready" className="text-4xl font-medium tracking-tight md:text-5xl">Ready to ask?</h2>
            <p className="mx-auto mt-4 max-w-md text-lg text-ink-2">Upload a workbook, then ask in your own words. Every answer shows the rows behind it.</p>
            <div className="mt-9 flex flex-wrap justify-center gap-3">
              <a href="#/app/files" className="rounded-full bg-ink px-7 py-3 font-medium text-page no-underline hover:bg-ink-2">Upload a workbook</a>
              <a href="#/app/ask" className="rounded-full border border-line bg-card px-7 py-3 font-medium text-ink no-underline hover:border-ink-3">Go to Ask</a>
            </div>
            <ul className="m-0 mt-10 flex list-none flex-wrap justify-center gap-x-6 gap-y-2 p-0 text-sm text-ink-2">
              <li>Excel .xlsx files</li>
              <li>English, Hindi or both</li>
              <li>Declines when the rows hold no answer</li>
            </ul>
          </div>
        </section>

      </div>

      <footer className="-mx-5 md:-mx-10">
        <CellBand />
        <div className="border-t border-line bg-wash px-5 py-8 text-sm text-ink-2 md:px-10">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3">
            <span className="font-medium text-ink">ExcelRAG</span>
            <span>Built and tested on synthetic workbooks only. No customer data.</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
