import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Code, Failed, Loading, Section } from "../../shared/ui";
import { useStatic } from "../../shared/recorded/demo";

type Entry = { path: string; what: string };

function entries(files: string[], tables: Record<string, string[]>): { stage: string; items: Entry[] }[] {
  const flat = (k: string) => k.replace("/", "__");
  return [
    { stage: "Ingest: parsed workbooks", items: files.map((f) => ({ path: `raw/ingest/${flat(f)}.json`, what: `${f}: sheets, tables, headers as written and as understood, first rows with flags` })) },
    { stage: "Chunk: row-groups", items: files.map((f) => ({ path: `raw/chunks/${flat(f)}.json`, what: `${f}: every row-group with its contextual header, token count and codes` })) },
    {
      stage: "Tables: snapshots for the SQL tool",
      items: files.flatMap((f) => (tables[f] ?? []).map((v) => ({ path: `raw/tables/${flat(f)}__${v}.csv`, what: `${v}: typed values, totals row left out, with the Excel row number in _row` }))),
    },
    {
      stage: "SQL tool",
      items: [
        { path: "raw/guard.json", what: "13 statements and the verdict of the SQL guard" },
        { path: "raw/sql_reference.json", what: "reference queries, their results and the ground truth" },
      ],
    },
    {
      stage: "Search and eval",
      items: [
        { path: "retrieval.json", what: "per question: route, search text, the vector, BM25 and fused lists with scores" },
        { path: "eval.json", what: "saved eval scores of A0, A1, A2 per question" },
        { path: "questions.json", what: "the 30 labelled eval questions with the evidence rows" },
        { path: "static.json", what: "summary the first screen reads" },
      ],
    },
  ];
}

function Preview({ path }: { path: string }) {
  const q = useQuery({
    queryKey: ["raw", path],
    queryFn: async () => (await fetch(`/demo/${path}`).then((r) => r.text())).slice(0, 2500),
    staleTime: Infinity,
  });
  if (q.isLoading) return <Loading what="the file" />;
  if (q.error) return <Failed error={q.error} />;
  return <Code>{q.data}</Code>;
}

export function RawPage() {
  const info = useStatic();
  const [open, setOpen] = useState<string | null>(null);
  const files = info.data ? info.data.workbooks.map((w) => w.path) : [];
  return (
    <div>
      <h1 className="text-4xl">The files behind each screen</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Every stage wrote plain files. The screens read these files, so the demo runs without a server. Rebuild them with <code>make demo-data</code>.
      </p>
      {info.error ? <Failed error={info.error} /> : null}
      {info.data
        ? entries(files, info.data.tables).map((g) => (
            <Section key={g.stage} title={g.stage}>
              <ul className="list-none p-0 m-0 bg-card border border-line rounded-md">
                {g.items.map((e) => (
                  <li key={e.path} className="border-b border-line last:border-0">
                    <div className="flex flex-wrap items-baseline gap-x-4 px-3 py-2">
                      <button type="button" onClick={() => setOpen(open === e.path ? null : e.path)} className="text-left underline underline-offset-2" aria-expanded={open === e.path}>
                        {e.path}
                      </button>
                      <span className="text-sm text-ink-2 flex-1 min-w-48">{e.what}</span>
                      <a href={`/demo/${e.path}`} download className="text-sm underline underline-offset-2">Download</a>
                    </div>
                    {open === e.path ? <div className="px-3 pb-3"><Preview path={e.path} /></div> : null}
                  </li>
                ))}
              </ul>
            </Section>
          ))
        : null}
    </div>
  );
}
