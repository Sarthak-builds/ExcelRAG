export type Cell = { v: string; flags: string[] };
export type Column = {
  raw: string;
  canonical: string | null;
  lang: "hi" | "en" | "mixed";
  dtype: string;
  null_pct: number;
  top_values: { value: string; count: number }[];
  min: string | null;
  max: string | null;
};
export type TableData = {
  name: string;
  title: string | null;
  header_rows: [number, number];
  header_confidence: number;
  flags: string[];
  columns: Column[];
  row_count: number;
  rows: { row: number; total: boolean; cells: Cell[] }[];
};
export type WorkbookData = {
  path: string;
  sheets: { name: string; hidden: boolean; tables: TableData[] }[];
  join_hints: { left: string; right: string; canonical: string; overlap: number }[];
};
export type StaticData = {
  workbooks: WorkbookData[];
  chunk_counts: Record<string, number>;
  tables: Record<string, string[]>;
};
export type RowGroup = {
  sheet: string;
  table_id: string;
  row_start: number;
  row_end: number;
  text: string;
  token_count: number;
  codes: string;
  lang: string;
};
export type Question = {
  id: string;
  question: string;
  lang: string;
  category: string;
  route: string;
  needed_evidence: { workbook: string; sheet: string; row_start: number; row_end: number }[];
  expected_answer: string | null;
  answer_type: string;
  expected_behavior: string;
  traps: string[];
  user_groups: string[];
};
export type Hit = {
  rank: number;
  workbook: string;
  sheet: string;
  row_start: number;
  row_end: number;
  version: number;
  score: number;
  text: string;
  gold: boolean;
};
export type RecordedQuestion = {
  id: string;
  route: { route: string; confidence: number; reason: string; source: string };
  query: { original: string; text: string; codes: string[] };
  stages: Record<string, Hit[]>;
  gold_rank: Record<string, number | null>;
};
export type Retrieval = {
  model: string;
  budget: number;
  stage_size: number;
  files: string[];
  note: string;
  questions: RecordedQuestion[];
};
export type GuardCase = { label: string; sql: string; allowed: boolean; reason?: string; runs?: string };
export type SqlReference = { id: string; question: string; sql: string; result: string; expected: string; matches: boolean };
export type Score = {
  id: string;
  category: string;
  scored: boolean;
  recall: number | null;
  coverage: boolean | null;
  mrr: number | null;
  stage_recall: Record<string, number>;
};
export type EvalData = { runs: { label: string; file: string; scores: Score[] }[] };
