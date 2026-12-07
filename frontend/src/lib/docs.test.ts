import { describe, expect, it } from "vitest";
import { FLOW, STAGES } from "./docs";

describe("documentation content", () => {
  it("gives every stage a unique id the contents list can link to", () => {
    const ids = STAGES.map((s) => s.id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it("gives every stage steps and the code that does the work", () => {
    for (const stage of STAGES) {
      expect(stage.steps.length, stage.id).toBeGreaterThan(0);
      expect(stage.code.length, stage.id).toBeGreaterThan(0);
    }
  });

  it("links only to screens that exist in the app", () => {
    const known = ["#/", "#/upload", "#/workbooks", "#/row-groups", "#/search", "#/sql", "#/evals", "#/ask", "#/raw"];
    for (const stage of STAGES) if (stage.see) expect(known, stage.id).toContain(stage.see.href);
  });

  it("has a short flow strip", () => {
    expect(FLOW.length).toBeGreaterThan(5);
  });
});
