import { describe, expect, it } from "vitest";
import { PIPELINE_ROUTES, WORKSPACE_ROUTES, areaOf } from "./routes";

describe("routes", () => {
  it("puts the landing page at the root and sends unknown paths there", () => {
    expect(areaOf("/")).toBe("landing");
    expect(areaOf("/nowhere")).toBe("landing");
  });

  it("keeps the live workspace and the pipeline explainer apart", () => {
    expect(areaOf("/app/ask")).toBe("workspace");
    expect(areaOf("/app/files")).toBe("workspace");
    expect(areaOf("/pipeline")).toBe("pipeline");
    expect(areaOf("/pipeline/search")).toBe("pipeline");
  });

  it("gives every route to one area only", () => {
    const workspace: string[] = WORKSPACE_ROUTES.map((r) => r.path);
    const pipeline: string[] = PIPELINE_ROUTES.map((r) => r.path);
    expect(workspace.filter((p) => pipeline.includes(p))).toEqual([]);
    expect(workspace.every((p) => areaOf(p) === "workspace")).toBe(true);
    expect(pipeline.every((p) => areaOf(p) === "pipeline")).toBe(true);
  });
});
