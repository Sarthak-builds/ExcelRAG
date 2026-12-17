import { describe, expect, it } from "vitest";
import { OFFLINE, messageFor } from "./messages";

// Words a visitor must never read: setup commands, environment names, file names.
const DEVELOPER_WORDS = /API_KEY|\.env|make |restart|docker|ANTHROPIC|GOOGLE/i;

describe("messageFor", () => {
  it.each([
    [401, /session/i],
    [403, /not allowed here/i],
    [404, /conversation/i],
    [413, /too large/i],
    [415, /\.xlsx/],
    [422, /safety check/i],
    [429, /wait a minute/i],
    [502, /did not respond/i],
    [503, /model is offline/i],
    [521, /server is offline/i], // what the Cloudflare Worker answers when no tunnel is up
  ])("explains status %i in plain words", (status, expected) => {
    expect(messageFor(status)).toMatch(expected);
  });

  it("says the server had a problem for any other 5xx", () => {
    expect(messageFor(500)).toMatch(/server had a problem/i);
    expect(messageFor(504)).toMatch(/server had a problem/i);
  });

  it("says the request failed for any other 4xx", () => {
    expect(messageFor(400)).toMatch(/request failed/i);
  });

  it("never shows a developer word, for any status", () => {
    for (const status of [400, 401, 403, 404, 413, 415, 422, 429, 500, 502, 503, 504]) {
      expect(messageFor(status)).not.toMatch(DEVELOPER_WORDS);
    }
    expect(OFFLINE).not.toMatch(DEVELOPER_WORDS);
  });

  it("tells the person what to do next in every message", () => {
    for (const status of [401, 404, 413, 415, 422, 429, 500, 502, 503]) {
      expect(messageFor(status)).toMatch(/try|start|reload|only|shorter|rephrase|wait/i);
    }
  });
});
