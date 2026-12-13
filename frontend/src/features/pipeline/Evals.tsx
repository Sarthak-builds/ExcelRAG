import { Badge, Failed, Loading, Section, Stat } from "../../shared/ui";
import { useEval } from "../../shared/recorded/demo";
import type { Score } from "../../shared/recorded/types";

const COLORS: Record<string, string> = { A0: "var(--series-a0)", A1: "var(--series-a1)", A2: "var(--series-a2)", A3: "var(--ok)" };
const LABEL: Record<string, string> = {
  A0: "A0 fixed chunks, vector, no filters",
  A1: "A1 row-groups, vector",
  A2: "A2 + BM25 + fusion",
  A3: "A3 + rerank",
};

const mean = (xs: number[]) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null);
const scored = (s: Score[]) => s.filter((x) => x.scored);
const recall = (s: Score[]) => mean(scored(s).map((x) => x.recall ?? 0));
const coverage = (s: Score[]) => mean(scored(s).map((x) => (x.coverage ? 1 : 0)));
const mrr = (s: Score[]) => mean(scored(s).map((x) => x.mrr ?? 0));
const pct = (v: number | null) => (v === null ? "—" : v.toFixed(2));

function Bars({ runs }: { runs: { label: string; scores: Score[] }[] }) {
  const categories = [...new Set(runs.flatMap((r) => scored(r.scores).map((s) => s.category)))];
  const width = 720;
  const barH = 14;
  const groupH = runs.length * (barH + 3) + 16;
  return (
    <svg viewBox={`0 0 ${width} ${categories.length * groupH + 24}`} className="w-full max-w-3xl" role="img" aria-label="recall at 5 by category and ablation">
      {categories.map((cat, i) => (
        <g key={cat} transform={`translate(0 ${i * groupH + 20})`}>
          <text x="0" y="10" fontSize="13" fill="var(--ink-2)">{cat}</text>
          {runs.map((run, j) => {
            const value = mean(scored(run.scores).filter((s) => s.category === cat).map((s) => s.recall ?? 0)) ?? 0;
            return (
              <g key={run.label} transform={`translate(170 ${j * (barH + 3) - 4})`}>
                <rect width={Math.max(value, 0.004) * 480} height={barH} fill={COLORS[run.label]} rx="2" />
                <text x={value * 480 + 6} y="11" fontSize="12" fill="var(--ink)">{value.toFixed(2)}</text>
              </g>
            );
          })}
        </g>
      ))}
    </svg>
  );
}

function Matrix({ runs }: { runs: { label: string; scores: Score[] }[] }) {
  const ids = scored(runs[0]?.scores ?? []).map((s) => s.id);
  return (
    <div className="overflow-x-auto bg-card border border-line rounded-md">
      <table className="text-sm border-collapse">
        <thead>
          <tr className="text-left text-ink-2">
            <th className="p-2 font-medium">Question</th>
            <th className="p-2 font-medium">Category</th>
            {runs.map((r) => <th key={r.label} className="p-2 font-medium">{r.label}</th>)}
          </tr>
        </thead>
        <tbody>
          {ids.map((id) => {
            const cat = runs[0]?.scores.find((s) => s.id === id)?.category;
            return (
              <tr key={id} className="border-t border-line">
                <td className="p-2">{id}</td>
                <td className="p-2 text-ink-2">{cat}</td>
                {runs.map((r) => {
                  const v = r.scores.find((s) => s.id === id)?.recall ?? 0;
                  return (
                    <td key={r.label} className="p-2 text-center" style={{ background: `color-mix(in srgb, var(--mark) ${Math.round(v * 70)}%, transparent)` }}>
                      {v.toFixed(2)}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function EvalsPage() {
  const data = useEval();
  const runs = data.data?.runs ?? [];
  return (
    <div>
      <h1 className="text-4xl">What each layer adds, measured</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Every ablation ran on the same 30 labelled questions. A question counts as found when a returned row-group overlaps a labelled
        row. Numbers below come from the saved reports in <code>docs/eval-reports</code>.
      </p>
      {data.error ? <Failed error={data.error} /> : null}
      {data.isLoading ? <Loading what="eval reports" /> : null}
      {runs.length ? (
        <>
          <Section title="Summary" note="Mean over the scored questions (lookup, multi-row, semantic, stale, access, injection), top 5.">
            <div className="grid gap-4 xl:grid-cols-3">
              {runs.map((r) => (
                <div key={r.label} className="min-w-0 rounded-xl border border-line bg-card p-5">
                  <div className="mb-4 flex items-center gap-2"><span className="inline-block w-3 h-3 rounded-md" style={{ background: COLORS[r.label] }} /><b>{LABEL[r.label] ?? r.label}</b></div>
                  <div className="grid grid-cols-3 gap-4">
                    <Stat value={pct(recall(r.scores))} label="recall@5" />
                    <Stat value={pct(coverage(r.scores))} label="full coverage" />
                    <Stat value={pct(mrr(r.scores))} label="MRR" />
                  </div>
                </div>
              ))}
            </div>
            <p className="mt-3 text-sm text-ink-2 max-w-prose">
              <Badge tone="mark">finding</Badge> Row-groups alone (A1) did worse than fixed chunks (A0) on this small corpus. Adding BM25 and fusion (A2) was best.
              The reranker run (A3) needs more memory than the recording machine had.
            </p>
          </Section>
          <Section title="Recall by category"><Bars runs={runs} /></Section>
          <Section title="Question by question"><Matrix runs={runs} /></Section>
        </>
      ) : null}
    </div>
  );
}
