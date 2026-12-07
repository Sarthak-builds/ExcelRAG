import { useEffect, useState } from "react";
import { Shell } from "./components/Shell";
import { AskPage } from "./pages/Ask";
import { DocumentationPage } from "./pages/Documentation";
import { EvalsPage } from "./pages/Evals";
import { HomePage } from "./pages/Home";
import { RawPage } from "./pages/Raw";
import { RowGroupsPage } from "./pages/RowGroups";
import { SearchPage } from "./pages/Search";
import { SqlPage } from "./pages/Sql";
import { UploadPage } from "./pages/Upload";
import { WorkbooksPage } from "./pages/Workbooks";

export const ROUTES = [
  { path: "/", label: "Pipeline", step: "" },
  { path: "/workbooks", label: "Workbooks", step: "1" },
  { path: "/row-groups", label: "Row-groups", step: "2" },
  { path: "/search", label: "Search", step: "3" },
  { path: "/sql", label: "SQL tool", step: "4" },
  { path: "/evals", label: "Evals", step: "5" },
  { path: "/upload", label: "Upload", step: "" },
  { path: "/ask", label: "Ask live", step: "" },
  { path: "/raw", label: "Raw files", step: "" },
] as const;

/** `/documentation` is a real path (see vercel.json) and is not in ROUTES: only people who know
 *  the address reach it. Every other screen is a hash route. */
export const DOCUMENTATION_PATH = "/documentation";

function useRoute(): string {
  const read = () =>
    window.location.pathname === DOCUMENTATION_PATH ? DOCUMENTATION_PATH : window.location.hash.replace(/^#/, "") || "/";
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const onChange = () => setRoute(read());
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}

export function App() {
  const route = useRoute();
  if (route === DOCUMENTATION_PATH) return <DocumentationPage />;
  const page = {
    "/": <HomePage />,
    "/workbooks": <WorkbooksPage />,
    "/row-groups": <RowGroupsPage />,
    "/search": <SearchPage />,
    "/sql": <SqlPage />,
    "/evals": <EvalsPage />,
    "/upload": <UploadPage />,
    "/ask": <AskPage />,
    "/raw": <RawPage />,
  }[route] ?? <HomePage />;
  return <Shell route={route}>{page}</Shell>;
}
