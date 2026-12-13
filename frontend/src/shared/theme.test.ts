import { describe, expect, it } from "vitest";
import { themeToggleLabel } from "./theme";

describe("themeToggleLabel", () => {
  it("names the theme the button switches to when the page is dark", () => {
    expect(themeToggleLabel("dark")).toBe("Switch to light theme");
  });

  it("names the theme the button switches to when the page is light", () => {
    expect(themeToggleLabel("light")).toBe("Switch to dark theme");
  });
});
