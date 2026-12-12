import { useState } from "react";
import { Badge, Failed, Loading, Pick, Section } from "../../shared/ui";
import { useChunks, useStatic } from "../../shared/recorded/demo";

export function RowGroupsPage() {
  const info = useStatic();
  const [file, setFile] = useState("GST_Sales_FY24-25.xlsx");
  const chunks = useChunks(file);
  const [open, setOpen] = useState(0);
  const biggest = Math.max(1, ...(chunks.data ?? []).map((c) => c.token_count));
  return (
    <div>
      <h1 className="text-4xl">Each piece keeps its header</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        A table is cut into groups of neighbouring rows. Every group starts with where it comes from and the column names, so a number
        is never alone. One row overlaps with the next group.
      </p>
      {info.data ? (
        <div className="mt-6">
          <Pick label="Workbook" value={file} onChange={(v) => { setFile(v); setOpen(0); }} options={info.data.workbooks.map((w) => ({ value: w.path, label: `${w.path} · ${info.data?.chunk_counts[w.path] ?? "?"} groups` }))} />
        </div>
      ) : null}
      {chunks.error ? <Failed error={chunks.error} /> : null}
      {chunks.isLoading ? <Loading what="row-groups" /> : null}
      {chunks.data ? (
        <Section title={`${chunks.data.length} row-groups`} note="Bars show size in tokens of the embedding model; the budget is 400.">
          <ul className="list-none p-0 m-0 bg-card border border-line rounded-md">
            {chunks.data.map((c, i) => (
              <li key={`${c.sheet}${c.row_start}${i}`} className="border-b border-line last:border-0">
                <button type="button" onClick={() => setOpen(i)} className="w-full text-left px-3 py-2 grid grid-cols-[8rem_1fr_4rem] gap-3 items-center hover:bg-wash" aria-expanded={open === i}>
                  <span className="text-sm">{c.sheet} · rows {c.row_start}–{c.row_end}</span>
                  <span className="h-2 bg-wash rounded-md overflow-hidden"><span className="block h-full bg-ink" style={{ width: `${(c.token_count / biggest) * 100}%` }} /></span>
                  <span className="text-sm text-ink-2 text-right">{c.token_count} tok</span>
                </button>
                {open === i ? (
                  <div className="px-3 pb-3">
                    <div className="flex flex-wrap gap-2 mb-2"><Badge>{c.lang}</Badge>{c.codes.split(" ").slice(0, 6).filter(Boolean).map((code) => <Badge key={code} tone="mark">{code}</Badge>)}</div>
                    <pre className="overflow-x-auto bg-wash border border-line rounded-md p-3 text-[13px] leading-relaxed whitespace-pre-wrap hi">
                      {c.text.split("\n").map((line, n) => (
                        <span key={n} className={n < 3 ? "text-ink-2" : ""}>{line}{"\n"}</span>
                      ))}
                    </pre>
                  </div>
                ) : null}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}
    </div>
  );
}
