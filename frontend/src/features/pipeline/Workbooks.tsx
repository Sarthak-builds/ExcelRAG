import { useState } from "react";
import { Badge, Failed, Loading, Pick, Section } from "../../shared/ui";
import { useStatic } from "../../shared/recorded/demo";
import type { TableData } from "../../shared/recorded/types";

const FLAG_TONE: Record<string, "mark" | "stop" | "plain"> = {
  merged: "plain",
  hidden: "stop",
  has_formula: "plain",
  invalid_gstin: "stop",
  date_ambiguous: "mark",
  display_approximated: "mark",
};

function Columns({ table }: { table: TableData }) {
  return (
    <div className="overflow-x-auto bg-card border border-line rounded-md">
      <table className="w-full text-sm border-collapse">
        <thead>
          <tr className="text-left text-ink-2 border-b border-line">
            <th className="p-2 font-medium">Header in the file</th>
            <th className="p-2 font-medium">Understood as</th>
            <th className="p-2 font-medium">Type</th>
            <th className="p-2 font-medium">Empty</th>
            <th className="p-2 font-medium">Common values</th>
          </tr>
        </thead>
        <tbody>
          {table.columns.map((c) => (
            <tr key={c.raw} className="border-b border-line last:border-0 align-top">
              <td className="p-2 hi">{c.raw}</td>
              <td className="p-2">{c.canonical ? <Badge tone="ok">{c.canonical}</Badge> : <span className="text-ink-3">not in the lexicon</span>}</td>
              <td className="p-2">{c.dtype}</td>
              <td className="p-2">{c.null_pct.toFixed(0)}%</td>
              <td className="p-2 text-ink-2">{c.top_values.slice(0, 3).map((v) => v.value).join(", ") || (c.min ? `${c.min} … ${c.max}` : "")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Grid({ table }: { table: TableData }) {
  return (
    <div className="overflow-x-auto bg-card border border-line rounded-md">
      <table className="w-full text-sm border-collapse">
        <thead>
          <tr className="text-left text-ink-2 border-b border-line">
            <th className="p-2 w-12 font-medium">Row</th>
            {table.columns.map((c) => (
              <th key={c.raw} className="p-2 font-medium hi whitespace-nowrap">{c.raw}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((r) => (
            <tr key={r.row} className={`border-b border-line last:border-0 ${r.total ? "font-semibold bg-wash" : ""}`}>
              <td className="p-2 text-ink-3">{r.row}</td>
              {r.cells.map((c, i) => (
                <td key={i} className={`p-2 whitespace-nowrap hi ${c.flags.length ? "mark" : ""}`} title={c.flags.join(", ")}>
                  {c.v}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="p-2 text-xs text-ink-2">First {table.rows.length} of {table.row_count} data rows. Underlined cells carry a flag (hover).</p>
    </div>
  );
}

export function WorkbooksPage() {
  const info = useStatic();
  const [key, setKey] = useState("GST_Sales_FY24-25.xlsx");
  const wb = info.data?.workbooks.find((w) => w.path === key);
  return (
    <div>
      <h1 className="text-4xl">Messy workbook in, typed tables out</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Merged cells, two-row headers, Hindi column names and ₹ amounts are read once, at upload. Each column keeps the header as
        written and the name the system understands.
      </p>
      {info.error ? <Failed error={info.error} /> : null}
      {info.isLoading ? <Loading what="workbooks" /> : null}
      {info.data ? (
        <div className="mt-6">
          <Pick label="Workbook" value={key} onChange={setKey} options={info.data.workbooks.map((w) => ({ value: w.path, label: w.path === "GST_Sales_FY24-25.xlsx" ? `${w.path} (older version)` : w.path }))} />
        </div>
      ) : null}
      {wb?.sheets.map((s) =>
        s.tables.map((t) => (
          <Section key={`${s.name}${t.name}`} title={s.name} note={<>{t.name}{s.hidden ? " · hidden sheet" : ""}</>}>
            <div className="flex flex-wrap gap-2 mb-3">
              <Badge>header confidence {(t.header_confidence * 100).toFixed(0)}%</Badge>
              {t.flags.map((f) => <Badge key={f} tone={FLAG_TONE[f] ?? "plain"}>{f}</Badge>)}
            </div>
            <Columns table={t} />
            <div className="h-4" />
            <Grid table={t} />
          </Section>
        )),
      )}
    </div>
  );
}
