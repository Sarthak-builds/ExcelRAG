import { describe, expect, it } from "vitest";
import { KNOWN_HASHES } from "../../routes";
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
    for (const stage of STAGES) if (stage.see) expect(KNOWN_HASHES, stage.id).toContain(stage.see.href);
  });

  it("has a short flow strip", () => {
    expect(FLOW.length).toBeGreaterThan(5);
  });
});
