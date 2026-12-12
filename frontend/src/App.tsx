import { useEffect, useState } from "react";
import { PipelineShell } from "./features/pipeline/PipelineShell";
import { WorkspaceShell } from "./features/workspace/WorkspaceShell";
import { DocumentationPage } from "./features/documentation/DocumentationPage";
import { EvalsPage } from "./features/pipeline/Evals";
import { LandingPage } from "./features/landing/LandingPage";
import { PipelineOverviewPage } from "./features/pipeline/PipelineOverview";
import { RawPage } from "./features/pipeline/Raw";
import { RowGroupsPage } from "./features/pipeline/RowGroups";
import { SearchPage } from "./features/pipeline/Search";
import { SqlPage } from "./features/pipeline/Sql";
import { WorkbooksPage } from "./features/pipeline/Workbooks";
import { AskPage } from "./features/workspace/ask/AskPage";
import { FilesPage } from "./features/workspace/files/FilesPage";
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
