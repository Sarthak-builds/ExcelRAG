import { useState } from "react";
import { Badge, Failed, Loading, Pick, Section } from "../../shared/ui";
import { useQuestions, useRetrieval } from "../../shared/recorded/demo";
import type { Hit } from "../../shared/recorded/types";

const ROW = 64;
const GAP = 64;

const keyOf = (h: Hit) => `${h.workbook}|${h.sheet}|${h.row_start}-${h.row_end}`;

function Column({ title, hits, note }: { title: string; hits: Hit[]; note: string }) {
  return (
    <div className="min-w-0">
      <h3 className="text-lg">{title}</h3>
      <p className="text-xs text-ink-2 mb-2">{note}</p>
      <ul className="list-none p-0 m-0">
        {hits.map((h) => (
          <li key={keyOf(h)} style={{ height: ROW }} className={`border-b border-line px-2 py-1 overflow-hidden bg-card ${h.gold ? "mark-row" : ""}`}>
            <div className="text-xs text-ink-2 truncate">
              #{h.rank} · {h.workbook.replace("v2/", "v2 · ")} › {h.sheet}
            </div>
            <div className="text-sm truncate">rows {h.row_start}–{h.row_end}</div>
            <div className="text-xs text-ink-3">score {h.score.toFixed(4)}</div>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Lines from a side list into the fused list: where each row-group moved. */
function Links({ side, fused, mirror }: { side: Hit[]; fused: Hit[]; mirror: boolean }) {
  const height = Math.max(side.length, fused.length) * ROW;
  const at = (i: number) => i * ROW + ROW / 2;
  return (
    <svg width={GAP} height={height} className="mt-[3.25rem] shrink-0" aria-hidden="true">
      {fused.map((f, to) => {
        const from = side.findIndex((s) => keyOf(s) === keyOf(f));
        if (from < 0) return null;
        const [x1, x2] = mirror ? [GAP, 0] : [0, GAP];
        return (
          <path
            key={keyOf(f)}
            d={`M${x1} ${at(from)} C${GAP / 2} ${at(from)}, ${GAP / 2} ${at(to)}, ${x2} ${at(to)}`}
            fill="none"
            stroke={f.gold ? "var(--mark)" : "var(--ink-3)"}
            strokeWidth={f.gold ? 3 : 1}
            opacity={f.gold ? 1 : 0.5}
          />
        );
      })}
    </svg>
  );
}

export function SearchPage() {
  const questions = useQuestions();
  const retrieval = useRetrieval();
  const [id, setId] = useState("q001");
  const rec = retrieval.data?.questions.find((r) => r.id === id);
  const q = questions.data?.find((x) => x.id === id);
  const vector = (rec?.stages["vector"] ?? []).slice(0, 8);
  const bm25 = (rec?.stages["bm25"] ?? []).slice(0, 8);
  const fused = (rec?.stages["fused"] ?? []).slice(0, 8);
  const note = (name: string) => (rec?.gold_rank[name] ? `evidence at #${rec.gold_rank[name]}` : "evidence not in the top 10");

  return (
    <div>
      <h1 className="text-4xl">Three lists become one</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Vector search finds meaning, BM25 finds exact words and codes. Reciprocal rank fusion merges their ranks, so neither score needs
        a common scale. The turmeric rows hold the labelled evidence.
      </p>
      <Section title="Pick a question">
        {retrieval.error ? <Failed error={retrieval.error} /> : null}
        {retrieval.isLoading ? <Loading what="the recorded run" /> : null}
        {questions.data ? (
          <Pick label="Question" value={id} onChange={setId} options={questions.data.map((x) => ({ value: x.id, label: `${x.id} · ${x.question}` }))} />
        ) : null}
        {q && rec ? (
          <p className="mt-3 text-sm text-ink-2">
            Search text: <code className="hi">{rec.query.text}</code> {rec.query.codes.map((c) => <Badge key={c} tone="mark">{c}</Badge>)}
          </p>
        ) : null}
      </Section>
      {rec ? (
        <div className="mt-6 overflow-x-auto">
          <div className="flex min-w-[56rem] gap-0">
            <div className="flex-1"><Column title="Vector" hits={vector} note={note("vector")} /></div>
            <Links side={vector} fused={fused} mirror={false} />
            <div className="flex-1"><Column title="After fusion" hits={fused} note={note("fused")} /></div>
            <Links side={bm25} fused={fused} mirror />
            <div className="flex-1"><Column title="BM25" hits={bm25} note={note("bm25")} /></div>
          </div>
        </div>
      ) : null}
      {retrieval.data ? <p className="mt-6 text-sm text-ink-2 max-w-prose">{retrieval.data.note}</p> : null}
    </div>
  );
}
