import { describe, expect, it } from "vitest";
import { submitWaitlist } from "./waitlist";

const CONFIG = { url: "https://proj.supabase.co", anonKey: "anon-key" };
const ENTRY = { email: "a@b.in", wouldUse: "yes", useCase: "GST totals", website: "" } as const;

type Call = { url: string; init?: RequestInit };

/** A fake fetch (not a mock): answers with one status and records what it was asked. */
function fakeFetch(status: number) {
  const calls: Call[] = [];
  const fn = (async (url: RequestInfo | URL, init?: RequestInit) => {
    calls.push({ url: String(url), init });
    return new Response(null, { status });
  }) as typeof fetch;
  return { fn, calls };
}

describe("submitWaitlist", () => {
  it("posts the signup to the Supabase table with the public key", async () => {
    const { fn, calls } = fakeFetch(201);
    await submitWaitlist(ENTRY, CONFIG, fn);
    expect(calls[0].url).toBe("https://proj.supabase.co/rest/v1/waitlist");
    const headers = calls[0].init?.headers as Record<string, string>;
    expect(headers.apikey).toBe("anon-key");
    // A publishable key is not a JWT: sending it as a Bearer token makes the gateway refuse the call.
    expect(headers.Authorization).toBeUndefined();
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ email: "a@b.in", would_use: "yes", use_case: "GST totals" });
  });

  it("counts a repeat email as success when the table says 409", async () => {
    const { fn } = fakeFetch(409);
    await expect(submitWaitlist(ENTRY, CONFIG, fn)).resolves.toBeUndefined();
  });

  it("fails with a readable message when the service answers with an error", async () => {
    const { fn } = fakeFetch(500);
    await expect(submitWaitlist(ENTRY, CONFIG, fn)).rejects.toThrow(/try again/i);
  });

  it("rejects an invalid email without a request", async () => {
    const { fn, calls } = fakeFetch(201);
    await expect(submitWaitlist({ ...ENTRY, email: "not-an-email" }, CONFIG, fn)).rejects.toThrow(/email/i);
    expect(calls).toHaveLength(0);
  });

  it("sends nothing when the hidden honeypot field is filled", async () => {
    const { fn, calls } = fakeFetch(201);
    await submitWaitlist({ ...ENTRY, website: "spam.example" }, CONFIG, fn);
    expect(calls).toHaveLength(0);
  });

  it("says the waitlist is closed, without setup names, when the Supabase settings are empty", async () => {
    const { fn } = fakeFetch(201);
    const failure = submitWaitlist(ENTRY, { url: "", anonKey: "" }, fn);
    await expect(failure).rejects.toThrow(/not open right now/);
    await expect(failure).rejects.not.toThrow(/VITE_/);
  });
});
