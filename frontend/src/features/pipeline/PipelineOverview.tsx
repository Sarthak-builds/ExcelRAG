import { useMemo, useState } from "react";
import { Badge, Code, Failed, Loading, Pick, Section, Stat } from "../../shared/ui";
import { useQuestions, useRetrieval, useSqlReference, useStatic } from "../../shared/recorded/demo";
import type { Hit, Question, RecordedQuestion } from "../../shared/recorded/types";

const ROUTE_TEXT: Record<string, string> = {
  LOOKUP: "Find the rows that hold the fact",
  AGGREGATE: "Calculate with SQL over the tables",
  HYBRID: "Both: rows and a calculation",
  OUT_OF_SCOPE: "Not about the spreadsheets",
};

function HitLine({ hit }: { hit: Hit }) {
  const first = hit.text.split("\n").find((l) => l.startsWith("Row")) ?? hit.text.slice(0, 120);
  return (
    <li className={`grid grid-cols-[2.2rem_1fr] gap-2 py-1.5 border-b border-line last:border-0 ${hit.gold ? "mark-row pl-2" : ""}`}>
      <span className="text-ink-3 text-sm">#{hit.rank}</span>
      <span className="min-w-0">
        <span className="text-xs text-ink-2">
          {hit.workbook} › {hit.sheet} › rows {hit.row_start}–{hit.row_end}
        </span>
        <span className="block truncate text-sm hi">{first}</span>
      </span>
    </li>
  );
}

function Stage({ n, title, children }: { n: number; title: string; children: React.ReactNode }) {
  return (
    <li className="grid grid-cols-[2rem_1fr] gap-3 border-t border-line py-4">
      <span className="font-semibold tracking-tight text-2xl text-ink-3 leading-none">{n}</span>
      <div className="min-w-0">
        <h3 className="text-xl mb-2">{title}</h3>
        {children}
      </div>
    </li>
  );
}

function Rank({ label, value }: { label: string; value: number | null | undefined }) {
  return (
    <div>
      <div className="font-semibold tracking-tight text-3xl leading-none">{value ? `#${value}` : "—"}</div>
      <div className="text-sm text-ink-2 mt-1">{label}</div>
    </div>
  );
}

function Trace({ q, rec }: { q: Question; rec: RecordedQuestion }) {
  const ref = useSqlReference();
  const sql = ref.data?.find((r) => r.id === q.id);
  const fused = rec.stages["fused"] ?? [];
  return (
    <ol className="list-none p-0 m-0">
      <Stage n={1} title="Route">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="mark">{rec.route.route}</Badge>
          <span className="text-sm text-ink-2">{ROUTE_TEXT[rec.route.route]}</span>
          <Badge>{rec.route.source}</Badge>
        </div>
        <p className="text-sm text-ink-2 mt-2">
          {rec.route.reason}. Codes found in the question:{" "}
          {rec.query.codes.length ? rec.query.codes.map((c) => <code key={c} className="mark px-1">{c}</code>) : "none"}.
        </p>
      </Stage>
      <Stage n={2} title="Search">
        <div className="flex flex-wrap gap-8 mb-3">
          <Rank label="Evidence rank, vector" value={rec.gold_rank["vector"]} />
          <Rank label="Evidence rank, BM25" value={rec.gold_rank["bm25"]} />
          <Rank label="Evidence rank, after fusion" value={rec.gold_rank["fused"]} />
        </div>
        <ul className="list-none p-0 m-0 bg-card border border-line rounded-md px-3">
          {fused.slice(0, 5).map((h) => (
            <HitLine key={h.rank} hit={h} />
          ))}
        </ul>
        <p className="text-sm text-ink-2 mt-2">
          Top 5 after reciprocal rank fusion. The highlighted row holds the labelled evidence.{" "}
          <a href="#/pipeline/search" className="underline underline-offset-2">See the three lists side by side</a>.
        </p>
      </Stage>
      {sql ? (
        <Stage n={3} title="SQL tool">
          <Code>{sql.sql}</Code>
          <p className="mt-2 text-sm">
            Result <b>{sql.result}</b> · ground truth <b>{sql.expected}</b>{" "}
            <Badge tone={sql.matches ? "ok" : "stop"}>{sql.matches ? "equal" : "different"}</Badge>
          </p>
          <p className="text-sm text-ink-2">Reference query written by hand. In live mode the model writes the SQL and the guard checks it.</p>
        </Stage>
      ) : null}
      <Stage n={sql ? 4 : 3} title="Rerank and answer">
        <p className="text-sm text-ink-2 max-w-prose">
          The cross-encoder and the answer model did not run in this recording (no API key, and the reranker needs more memory than this
          machine had). The labelled answer is{" "}
          <b className="text-ink">{q.expected_answer ?? "a decline: the data has no answer"}</b>.
        </p>
        <p className="text-sm mt-2">
          <a href="#/app/ask" className="underline underline-offset-2">The workspace</a> runs the whole pipeline when the API has a key.
        </p>
      </Stage>
      <Stage n={sql ? 5 : 4} title="Verify">
        <p className="text-sm text-ink-2 max-w-prose">
          Every number in the answer must appear in a source it cites. If not, the model answers once more, then the system declines.
        </p>
      </Stage>
    </ol>
  );
}

export function PipelineOverviewPage() {
  const questions = useQuestions();
  const retrieval = useRetrieval();
  const info = useStatic();
  const [id, setId] = useState("q001");
  const rec = useMemo(() => retrieval.data?.questions.find((r) => r.id === id), [retrieval.data, id]);
  const q = questions.data?.find((x) => x.id === id);
  const chunks = info.data ? Object.values(info.data.chunk_counts).reduce((a, b) => a + b, 0) : null;

  return (
    <div>
      <h1 className="text-4xl md:text-5xl max-w-3xl leading-[1.1] text-balance">A spreadsheet question, answered from the rows that prove it.</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Pick a question. Below is what the pipeline did with it, recorded from a real run on synthetic GST, inventory and ledger
        workbooks: the route, the three searches, and the SQL tool.
      </p>
      <div className="mb-8 mt-6 grid grid-cols-2 gap-x-6 gap-y-6 rounded-2xl border border-line bg-card px-6 py-5 sm:grid-cols-4">
        <Stat value={questions.data?.length ?? "…"} label="eval questions" />
        <Stat value={info.data?.workbooks.length ?? "…"} label="workbooks parsed" />
        <Stat value={chunks ?? "…"} label="row-groups indexed" />
        <Stat value="3" label="searches fused" />
      </div>
      <Section title="Follow one question">
        {questions.isLoading || retrieval.isLoading ? <Loading what="the recorded run" /> : null}
        {questions.error || retrieval.error ? <Failed error={questions.error ?? retrieval.error} /> : null}
        {questions.data ? (
          <Pick
            label="Question"
            value={id}
            onChange={setId}
            options={questions.data.map((x) => ({ value: x.id, label: `${x.id} · ${x.question}` }))}
          />
        ) : null}
        {q ? (
          <p className="mt-3 text-lg hi max-w-3xl">
            “{q.question}” <Badge>{q.category}</Badge> {q.traps.map((t) => <Badge key={t} tone="stop">{t}</Badge>)}
          </p>
        ) : null}
        {q && rec ? (
          <div className="mt-4 bg-card rounded-md">
            <Trace q={q} rec={rec} />
          </div>
        ) : null}
        {q && !rec && retrieval.data ? <p className="mt-4 text-ink-2">This question has no recorded search.</p> : null}
      </Section>
    </div>
  );
}
