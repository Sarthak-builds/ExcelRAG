export type SheetRow = { row: number; cells: string[] };
export type SheetRows = { columns: string[]; rows: SheetRow[] };

/** Reads one recorded row-group (the text a search hit carries) back into a small table. */
export function parseRowGroup(text: string): SheetRows {
  const lines = text.split("\n");
  const header = lines.find((l) => l.startsWith("Columns:"));
  const columns = header ? header.slice("Columns:".length).split("|").map((c) => c.trim()) : [];
  const rows: SheetRow[] = [];
  for (const line of lines) {
    const m = /^Row (\d+): (.*)$/.exec(line);
    if (!m) continue;
    const byName = new Map<string, string>();
    for (const part of (m[2] ?? "").split(" | ")) {
      const at = part.indexOf(": ");
      if (at > 0) byName.set(part.slice(0, at).trim(), part.slice(at + 2).trim());
    }
    rows.push({ row: Number(m[1]), cells: columns.map((c) => byName.get(c) ?? "") });
  }
  return { columns, rows };
}
