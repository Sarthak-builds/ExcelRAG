import { describe, expect, it } from "vitest";
import { splitCitations } from "./citations";

describe("splitCitations", () => {
  it("returns one text part when the answer cites nothing", () => {
    expect(splitCitations("No sources here.")).toEqual([{ kind: "text", value: "No sources here." }]);
  });

  it("splits an answer into text and citation parts in order", () => {
    expect(splitCitations("Stock is 2837 [S1] and the total is 9 [SQL].")).toEqual([
      { kind: "text", value: "Stock is 2837 " },
      { kind: "cite", label: "S1" },
      { kind: "text", value: " and the total is 9 " },
      { kind: "cite", label: "SQL" },
      { kind: "text", value: "." },
    ]);
  });

  it("keeps two citations side by side", () => {
    expect(splitCitations("Both [S1][S2]")).toEqual([
      { kind: "text", value: "Both " },
      { kind: "cite", label: "S1" },
      { kind: "cite", label: "S2" },
    ]);
  });

  it("leaves brackets that are not citations as text", () => {
    expect(splitCitations("Range [A1] and [S] stay.")).toEqual([{ kind: "text", value: "Range [A1] and [S] stay." }]);
  });
});
