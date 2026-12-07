import { describe, expect, it } from "vitest";
import { ApiError, createClient, isFinished, messageFor } from "./client";

type Call = { url: string; init?: RequestInit };

/** A fake fetch (not a mock): answers by URL and records what it was asked. */
function fakeFetch(routes: Record<string, { status: number; body?: unknown }>) {
  const calls: Call[] = [];
  const fn = (async (url: RequestInfo | URL, init?: RequestInit) => {
    calls.push({ url: String(url), init });
    const route = routes[String(url)] ?? { status: 404 };
    return new Response(JSON.stringify(route.body ?? {}), { status: route.status });
  }) as typeof fetch;
  return { fn, calls };
}

const TOKEN = { "/v1/dev/token": { status: 200, body: { access_token: "t0k" } } };
const REPLY = { answer: "A", declined: false, decline_reason: null, sources: [], regenerated: false, route: "LOOKUP", sql_ok: null };

describe("api client", () => {
  it("sends the question with the token and returns the reply", async () => {
    const { fn, calls } = fakeFetch({ ...TOKEN, "/v1/query": { status: 200, body: REPLY } });
    const reply = await createClient(fn).ask("total?");
    expect(reply.route).toBe("LOOKUP");
    const query = calls.find((c) => c.url === "/v1/query");
    expect((query?.init?.headers as Record<string, string>).Authorization).toBe("Bearer t0k");
    expect(JSON.parse(String(query?.init?.body))).toEqual({ question: "total?" });
  });

  it("explains a 503 as a missing answer model", async () => {
    const { fn } = fakeFetch({ ...TOKEN, "/v1/query": { status: 503 } });
    await expect(createClient(fn).ask("x")).rejects.toThrow(/ANTHROPIC_API_KEY/);
  });

  it("fails with the start command when the login route is missing", async () => {
    const { fn } = fakeFetch({});
    await expect(createClient(fn).ask("x")).rejects.toThrow(/make dev/);
  });

  it("uploads the file as multipart with every access group and no Content-Type header", async () => {
    const { fn, calls } = fakeFetch({ ...TOKEN, "/v1/workbooks": { status: 202, body: { workbook_id: "w1", status: "queued" } } });
    const file = new File(["x"], "sales.xlsx");
    const reply = await createClient(fn).upload(file, ["finance", "audit"]);
    expect(reply.workbook_id).toBe("w1");
    const upload = calls.find((c) => c.url === "/v1/workbooks");
    const form = upload?.init?.body as FormData;
    expect(form.getAll("access_groups")).toEqual(["finance", "audit"]);
    expect((upload?.init?.headers as Record<string, string>)["Content-Type"]).toBeUndefined();
  });

  it("raises an ApiError with the status for a refused upload", async () => {
    const { fn } = fakeFetch({ ...TOKEN, "/v1/workbooks": { status: 415 } });
    const error = await createClient(fn).upload(new File(["x"], "a.txt"), []).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).message).toBe(messageFor(415));
  });
});

describe("isFinished", () => {
  it("is true only for ready and failed", () => {
    expect(["queued", "processing", "ready", "failed"].map(isFinished)).toEqual([false, false, true, true]);
  });
});
