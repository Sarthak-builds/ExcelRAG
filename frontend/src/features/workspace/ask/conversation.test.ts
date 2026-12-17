import { describe, expect, it } from "vitest";
import { type ConversationView, canForget, canStartNew, forgetHint, threadIsGone } from "./conversation";

const EMPTY: ConversationView = { turns: 0, threadId: undefined, question: "", hasError: false, forgetting: false };

describe("canStartNew", () => {
  it("is off when the screen is empty", () => {
    expect(canStartNew(EMPTY)).toBe(false);
  });

  it("is on when an error is the only thing on the screen", () => {
    expect(canStartNew({ ...EMPTY, hasError: true })).toBe(true);
  });

  it("is on when only a question is typed", () => {
    expect(canStartNew({ ...EMPTY, question: "total?" })).toBe(true);
  });

  it("is off when the typed question is only spaces", () => {
    expect(canStartNew({ ...EMPTY, question: "   " })).toBe(false);
  });

  it("is on when there are answers", () => {
    expect(canStartNew({ ...EMPTY, turns: 2, threadId: "t1" })).toBe(true);
  });
});

describe("canForget", () => {
  it("is off without a conversation on the server", () => {
    expect(canForget({ ...EMPTY, turns: 1 })).toBe(false);
  });

  it("is on when the server gave a thread id", () => {
    expect(canForget({ ...EMPTY, turns: 1, threadId: "t1" })).toBe(true);
  });

  it("is off while a forget request runs", () => {
    expect(canForget({ ...EMPTY, turns: 1, threadId: "t1", forgetting: true })).toBe(false);
  });
});

describe("forgetHint", () => {
  it("says what makes a conversation when there is none", () => {
    expect(forgetHint(EMPTY)).toMatch(/first question/);
  });

  it("explains a missing thread id when answers exist", () => {
    expect(forgetHint({ ...EMPTY, turns: 1 })).toMatch(/does not keep/);
  });

  it("is empty when forgetting is possible", () => {
    expect(forgetHint({ ...EMPTY, turns: 1, threadId: "t1" })).toBeUndefined();
  });
});

describe("threadIsGone", () => {
  it("is true for an error with status 404", () => {
    expect(threadIsGone({ status: 404 })).toBe(true);
  });

  it("is false for other statuses and for values without a status", () => {
    expect(threadIsGone({ status: 500 })).toBe(false);
    expect(threadIsGone(new Error("x"))).toBe(false);
    expect(threadIsGone(null)).toBe(false);
  });
});
