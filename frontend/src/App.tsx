import { useEffect, useState } from "react";
import { PipelineShell } from "./components/shells/PipelineShell";
import { WorkspaceShell } from "./components/shells/WorkspaceShell";
import { DocumentationPage } from "./pages/Documentation";
import { EvalsPage } from "./pages/Evals";
import { LandingPage } from "./pages/Landing";
import { PipelineOverviewPage } from "./pages/PipelineOverview";
import { RawPage } from "./pages/Raw";
import { RowGroupsPage } from "./pages/RowGroups";
import { SearchPage } from "./pages/Search";
import { SqlPage } from "./pages/Sql";
import { WorkbooksPage } from "./pages/Workbooks";
import { AskPage } from "./pages/workspace/Ask";
import { FilesPage } from "./pages/workspace/Files";
import { DOCUMENTATION_PATH, areaOf } from "./routes";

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

const WORKSPACE_PAGES: Record<string, JSX.Element> = {
  "/app/ask": <AskPage />,
  "/app/files": <FilesPage />,
};

const PIPELINE_PAGES: Record<string, JSX.Element> = {
  "/pipeline": <PipelineOverviewPage />,
  "/pipeline/workbooks": <WorkbooksPage />,
  "/pipeline/row-groups": <RowGroupsPage />,
  "/pipeline/search": <SearchPage />,
  "/pipeline/sql": <SqlPage />,
  "/pipeline/evals": <EvalsPage />,
  "/pipeline/raw": <RawPage />,
};

export function App() {
  const route = useRoute();
  if (route === DOCUMENTATION_PATH) return <DocumentationPage />;
  const area = areaOf(route);
  if (area === "workspace") return <WorkspaceShell route={route}>{WORKSPACE_PAGES[route]}</WorkspaceShell>;
  if (area === "pipeline") return <PipelineShell route={route}>{PIPELINE_PAGES[route]}</PipelineShell>;
  return <LandingPage />;
}
