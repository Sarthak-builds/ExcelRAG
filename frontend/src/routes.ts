// The screens, in two areas that never share a shell (design.md): the live workspace calls the API;
// the pipeline explainer reads only recorded files. `/documentation` is a real path (vercel.json).
export const DOCUMENTATION_PATH = "/documentation";

export const WORKSPACE_ROUTES = [
  { path: "/app/ask", label: "Ask" },
  { path: "/app/files", label: "Files" },
] as const;

export const PIPELINE_ROUTES = [
  { path: "/pipeline", label: "Overview", step: "" },
  { path: "/pipeline/workbooks", label: "Workbooks", step: "1" },
  { path: "/pipeline/row-groups", label: "Row-groups", step: "2" },
  { path: "/pipeline/search", label: "Search", step: "3" },
  { path: "/pipeline/sql", label: "SQL tool", step: "4" },
  { path: "/pipeline/evals", label: "Evals", step: "5" },
  { path: "/pipeline/raw", label: "Raw files", step: "" },
] as const;

export type Area = "landing" | "workspace" | "pipeline";

export function areaOf(path: string): Area {
  if (WORKSPACE_ROUTES.some((r) => r.path === path)) return "workspace";
  if (PIPELINE_ROUTES.some((r) => r.path === path)) return "pipeline";
  return "landing";
}

/** Every hash link a page may use: the documentation test checks its links against this list. */
export const KNOWN_HASHES: string[] = [
  "#/",
  ...WORKSPACE_ROUTES.map((r) => `#${r.path}`),
  ...PIPELINE_ROUTES.map((r) => `#${r.path}`),
];
