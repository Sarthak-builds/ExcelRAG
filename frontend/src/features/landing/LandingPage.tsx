import { Card } from "../../shared/kit/card";
import { Badge, Failed, Loading } from "../../shared/ui";
import { useQuestions, useRetrieval, useSqlReference } from "../../shared/recorded/demo";
import { ThemeToggle } from "../../shared/ThemeToggle";
import type { Hit, Question, RecordedQuestion } from "../../shared/recorded/types";
import { WaitlistSection } from "./WaitlistSection";

// The gallery is real recorded runs (public/demo): the question, and what the pipeline found.
// The first card is the focal moment: its evidence row is highlighted by one sweep.
const GALLERY = ["q005", "q003", "q006", "q014", "q007"] as const;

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

function evidenceLine(hit: Hit | undefined, codes: string[]): string {
  if (!hit) return "";
  // A row-group holds several rows: show the one that names the code from the question.
  const rows = hit.text.split("\n").filter((l) => l.startsWith("Row"));
  return rows.find((l) => codes.some((c) => l.includes(c))) ?? rows[0] ?? hit.text.slice(0, 160);
}

function CardShell({ q, route, first, children }: { q: Question; route: string; first: boolean; children: React.ReactNode }) {
  return (
    <li className="w-80 shrink-0 snap-start sm:w-96">
      <Card className={`h-full rounded-3xl ${first ? "shadow-answer" : ""}`}>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="mark">{route}</Badge>
          {q.lang !== "en" ? <Badge>{q.lang === "hi" ? "Hindi" : "Hinglish"}</Badge> : null}
        </div>
        <p className="hi mb-0 mt-4 text-xl font-medium leading-snug">“{q.question}”</p>
        {children}
      </Card>
    </li>
  );
}

function RowsCard({ q, rec, first }: { q: Question; rec: RecordedQuestion; first: boolean }) {
  const fused = rec.stages["fused"] ?? [];
  const hit = fused.find((h) => h.gold) ?? fused[0];
  return (
    <CardShell q={q} route={rec.route.route} first={first}>
      <div className={`mt-5 rounded-xl px-3 py-2.5 ${first ? "evidence-sweep" : "bg-mark-wash"}`}>
        <p className="m-0 text-xs text-ink-2">{hit?.workbook} › {hit?.sheet} › rows {hit?.row_start}–{hit?.row_end}</p>
        <p className="hi m-0 mt-1 break-words font-mono text-[13px] leading-snug">{evidenceLine(hit, rec.query.codes)}</p>
      </div>
      <p className="mb-0 mt-3 text-sm text-ink-2">
        Evidence ranked #{hit?.rank} after the three searches were merged. Labelled answer: <b className="text-ink">{q.expected_answer}</b>
      </p>
    </CardShell>
  );
}

function SqlCard({ q, sql, result, expected, matches }: { q: Question; sql: string; result: string; expected: string; matches: boolean }) {
  return (
    <CardShell q={q} route={q.route} first={false}>
      <pre className="mb-0 mt-5 overflow-x-auto rounded-xl bg-wash px-3 py-2.5 text-[13px] leading-snug">{sql}</pre>
      <p className="mb-0 mt-3 text-sm text-ink-2">
        The database returned <b className="text-ink">{expected}</b>, {matches ? "equal to" : "different from"} the labelled answer. The model never does the arithmetic.
        <span className="sr-only"> Raw result {result}.</span>
      </p>
    </CardShell>
  );
}

function Gallery() {
  const questions = useQuestions();
  const retrieval = useRetrieval();
  const sqlRef = useSqlReference();
  if (questions.isLoading || retrieval.isLoading || sqlRef.isLoading) return <Loading what="recorded examples" />;
  if (questions.error || retrieval.error || sqlRef.error) return <Failed error={questions.error ?? retrieval.error ?? sqlRef.error} />;
  return (
    <ul className="relative m-0 flex w-full list-none snap-x gap-5 overflow-x-auto pb-4" aria-label="Recorded examples">
      {GALLERY.map((id, i) => {
        const q = questions.data?.find((x) => x.id === id);
        if (!q) return null;
        const ref = sqlRef.data?.find((r) => r.id === id);
        if (ref) return <SqlCard key={id} q={q} sql={ref.sql} result={ref.result} expected={ref.expected} matches={ref.matches} />;
        const rec = retrieval.data?.questions.find((r) => r.id === id);
        return rec ? <RowsCard key={id} q={q} rec={rec} first={i === 0} /> : null;
      })}
    </ul>
  );
}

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

        <section className="mx-auto flex max-w-5xl flex-col items-center px-2 pb-16 pt-20 text-center md:pt-28">
          <Badge tone="mark" className="px-3 py-1 text-sm">Every answer cites its rows</Badge>
          <h1 className="display mt-6">Ask your spreadsheets. See the rows that prove it.</h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-ink-2">
            Questions about GST invoices, stock lists and ledgers, in English or Hindi. When the files do not hold the answer, ExcelRAG says so and stops.
          </p>
          <div className="mt-9 flex flex-wrap justify-center gap-3">
            <a href="#/app/ask" className="rounded-full bg-ink px-6 py-3 font-medium text-page no-underline hover:bg-ink-2">Open the workspace</a>
            <a href="#/pipeline" className="rounded-full border border-line px-6 py-3 font-medium text-ink no-underline hover:border-ink-3">See how it works</a>
          </div>
        </section>

        <section aria-labelledby="gallery" className="pb-24">
          <h2 id="gallery" className="sr-only">Recorded examples</h2>
          <Gallery />
          <p className="mx-auto mt-4 max-w-2xl text-center text-sm text-ink-2">
            Real recorded runs on synthetic GST, inventory and ledger workbooks. The answer model did not run in these recordings, so the cards show what search and SQL found.
          </p>
        </section>

        <section aria-labelledby="steps" className="mx-auto grid max-w-5xl gap-10 border-t border-line py-20 lg:grid-cols-[20rem_minmax(0,1fr)] lg:gap-16">
          <div className="lg:sticky lg:top-28 lg:self-start">
            <Badge tone="mark">How it works</Badge>
            <h2 id="steps" className="mt-4 text-4xl font-medium leading-tight tracking-tight">From a file to a cited answer</h2>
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

        <section aria-labelledby="faq" className="mx-auto max-w-3xl border-t border-line py-20">
          <div className="text-center">
            <Badge tone="mark">FAQ</Badge>
            <h2 id="faq" className="mt-4 text-4xl font-medium leading-tight tracking-tight">Questions people ask</h2>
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
            <Badge tone="mark" className="px-3 py-1 text-sm">Try it now</Badge>
            <h2 id="ready" className="mt-5 text-4xl font-medium tracking-tight md:text-5xl">Ready to ask?</h2>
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

        <footer className="border-t border-line py-8 text-sm text-ink-2">
          Built and tested on synthetic workbooks only. No customer data.
        </footer>
      </div>
    </div>
  );
}
