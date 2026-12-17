import { useState } from "react";
import { cn } from "../../shared/cn";
import { useQuestions, useRetrieval, useSqlReference } from "../../shared/recorded/demo";
import type { Hit, Question, RecordedQuestion } from "../../shared/recorded/types";
import { Badge, Failed, Loading } from "../../shared/ui";
import { parseRowGroup } from "./sheetRows";

// Real recorded runs (public/demo): what search and SQL found for one question each.
const TABS = [
  ["q005", "Voucher lookup"],
  ["q006", "Hindi question"],
  ["q003", "Stock, in Hinglish"],
  ["q014", "A total, by SQL"],
] as const;

function Sheet({ hit, evidenceRow }: { hit: Hit; evidenceRow: number }) {
  const parsed = parseRowGroup(hit.text);
  // The recording cuts the last row short; a row with one cell left is not worth showing.
  const rows = parsed.rows.filter((r) => r.cells.filter(Boolean).length > 1);
  const { columns } = parsed;
  return (
    <div className="overflow-x-auto rounded-xl border border-line">
      <table className="w-full min-w-[34rem] border-collapse text-left text-[13px]">
        <thead>
          <tr className="bg-wash text-ink-2">
            <th scope="col" className="w-12 px-3 py-2 font-normal">Row</th>
            {columns.map((c) => <th key={c} scope="col" className="px-3 py-2 font-normal">{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const found = r.row === evidenceRow;
            return (
              <tr key={r.row} className={cn("border-t border-line", found && "mark-row evidence-sweep")}>
                <td className="px-3 py-2 font-mono text-ink-2">{r.row}</td>
                {r.cells.map((cell, i) => <td key={i} className={cn("hi px-3 py-2", found && "font-medium")}>{cell}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function RowsBody({ q, rec }: { q: Question; rec: RecordedQuestion }) {
  const fused = rec.stages["fused"] ?? [];
  const evidence = q.needed_evidence[0];
  const hit = fused.find((h) => h.gold) ?? fused[0];
  if (!hit || !evidence) return null;
  return (
    <>
      <p className="m-0 mb-2 text-xs text-ink-2">{hit.workbook} › {hit.sheet} › the rows search found (ranked #{hit.rank} after the three searches merged)</p>
      <Sheet hit={hit} evidenceRow={evidence.row_start} />
    </>
  );
}

function SqlBody({ sql, expected, matches }: { sql: string; expected: string; matches: boolean }) {
  return (
    <>
      <p className="m-0 mb-2 text-xs text-ink-2">The model wrote one SELECT. The database ran it. The model did no arithmetic.</p>
      <pre className="m-0 overflow-x-auto rounded-xl border border-line bg-wash px-4 py-3 text-[13px] leading-relaxed">{sql}</pre>
      <p className="m-0 mt-3 text-sm text-ink-2">
        Database result: <b className="font-mono text-ink">{expected}</b>, {matches ? "equal to" : "different from"} the labelled answer.
      </p>
    </>
  );
}

/** The product, working: pick a recorded question and see the rows the answer stands on. */
export function DemoWindow() {
  const questions = useQuestions();
  const retrieval = useRetrieval();
  const sqlRef = useSqlReference();
  const [picked, setPicked] = useState<string>(TABS[0][0]);
  if (questions.isLoading || retrieval.isLoading || sqlRef.isLoading) return <Loading what="recorded examples" />;
  const failure = questions.error ?? retrieval.error ?? sqlRef.error;
  if (failure) return <Failed error={failure} />;

  const q = questions.data?.find((x) => x.id === picked);
  const ref = sqlRef.data?.find((r) => r.id === picked);
  const rec = retrieval.data?.questions.find((r) => r.id === picked);
  return (
    <div className="mx-auto w-full max-w-4xl">
      <div role="tablist" aria-label="Recorded examples" className="mb-4 flex flex-wrap justify-center gap-2">
        {TABS.map(([id, label]) => (
          <button
            key={id}
            type="button"
            role="tab"
            id={`tab-${id}`}
            aria-selected={picked === id}
            aria-controls="demo-panel"
            onClick={() => setPicked(id)}
            className={cn(
              "rounded-full border px-4 py-1.5 text-sm font-medium",
              picked === id ? "border-ink bg-ink text-page" : "border-line text-ink-2 hover:border-ink-3 hover:text-ink",
            )}
          >
            {label}
          </button>
        ))}
      </div>
      <div role="tabpanel" id="demo-panel" aria-labelledby={`tab-${picked}`} className="rounded-3xl border border-line bg-card p-3 shadow-answer md:p-4">
        {q ? (
          <div className="rounded-2xl bg-page p-4 md:p-6">
            <div className="flex justify-end">
              <p className="hi m-0 max-w-[85%] rounded-2xl rounded-br-md bg-wash px-4 py-2.5 text-base">{q.question}</p>
            </div>
            <div className="mb-4 mt-5 flex flex-wrap items-center gap-2">
              <Badge tone="mark">{q.route}</Badge>
              {q.lang !== "en" ? <Badge>{q.lang === "hi" ? "Hindi" : "Hinglish"}</Badge> : null}
            </div>
            {ref ? <SqlBody sql={ref.sql} expected={ref.expected} matches={ref.matches} /> : rec ? <RowsBody q={q} rec={rec} /> : null}
            {!ref ? (
              <p className="m-0 mt-4 text-sm text-ink-2">Labelled answer: <b className="text-ink">{q.expected_answer}</b></p>
            ) : null}
          </div>
        ) : null}
      </div>
      <p className="mx-auto mt-4 max-w-2xl text-center text-sm text-ink-2">
        Real recorded runs on synthetic GST, inventory and ledger workbooks. The answer model did not run in these recordings, so the window shows what search and SQL found.
      </p>
    </div>
  );
}
