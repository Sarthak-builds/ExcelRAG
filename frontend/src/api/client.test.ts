import { describe, expect, it } from "vitest";
import { ApiError, createClient, isFinished } from "./client";
import { OFFLINE, messageFor } from "./messages";

type Call = { url: string; init?: RequestInit };

/** A fake fetch (not a mock): answers by URL and records what it was asked. */
function fakeFetch(routes: Record<string, { status: number; body?: unknown }>) {
  const calls: Call[] = [];
  const fn = (async (url: RequestInfo | URL, init?: RequestInit) => {
    calls.push({ url: String(url), init });
    const route = routes[String(url)] ?? { status: 404 };
    // A 204 answer has no body by definition: the Response constructor refuses one.
    return new Response(route.status === 204 ? null : JSON.stringify(route.body ?? {}), { status: route.status });
  }) as typeof fetch;
  return { fn, calls };
}

const TOKEN = { "/v1/dev/token": { status: 200, body: { access_token: "t0k" } } };
const REPLY = { answer: "A", declined: false, decline_reason: null, sources: [], regenerated: false, route: "LOOKUP", sql_ok: null, thread_id: null };

describe("api client", () => {
  it("sends the question with the token and returns the reply", async () => {
    const { fn, calls } = fakeFetch({ ...TOKEN, "/v1/query": { status: 200, body: REPLY } });
    const reply = await createClient(fn).ask("total?");
    expect(reply.route).toBe("LOOKUP");
    const query = calls.find((c) => c.url === "/v1/query");
    expect((query?.init?.headers as Record<string, string>).Authorization).toBe("Bearer t0k");
    expect(JSON.parse(String(query?.init?.body))).toEqual({ question: "total?" });
  });

  it("explains a 503 as an offline answer model, without a setup instruction", async () => {
    const { fn } = fakeFetch({ ...TOKEN, "/v1/query": { status: 503 } });
    const failure = createClient(fn).ask("x");
    await expect(failure).rejects.toThrow(/model is offline/);
    await expect(failure).rejects.not.toThrow(/API_KEY/);
  });

  it("says the server is offline when the connection drops before any answer", async () => {
    const dropped = (async () => {
      throw new TypeError("Failed to fetch"); // what a browser throws when nothing answers
    }) as unknown as typeof fetch;
    const error = await createClient(dropped).ask("x").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).message).toBe(OFFLINE);
    expect((error as ApiError).status).toBe(0);
  });

  it("fails with an offline message, without a developer command, when the login route is missing", async () => {
    const { fn } = fakeFetch({});
    const failure = createClient(fn).ask("x");
    await expect(failure).rejects.toThrow(/offline/);
    await expect(failure).rejects.not.toThrow(/make dev/);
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

describe("memory", () => {
  it("sends the thread id with a follow-up question", async () => {
    const { fn, calls } = fakeFetch({ ...TOKEN, "/v1/query": { status: 200, body: { ...REPLY, thread_id: "th1" } } });
    const reply = await createClient(fn).ask("and for April?", "th1");
    expect(reply.thread_id).toBe("th1");
    expect(JSON.parse(String(calls.find((c) => c.url === "/v1/query")?.init?.body))).toEqual({
      question: "and for April?",
      thread_id: "th1",
    });
  });

  it("deletes a thread", async () => {
    const { fn, calls } = fakeFetch({ ...TOKEN, "/v1/threads/th1": { status: 204 } });
    await createClient(fn).forgetThread("th1");
    expect(calls.find((c) => c.url === "/v1/threads/th1")?.init?.method).toBe("DELETE");
  });

  it("adds, lists and deletes a preference", async () => {
    const { fn, calls } = fakeFetch({
      ...TOKEN,
      "/v1/memories": { status: 200, body: [{ key: "k1", text: "FY starts in April" }] },
      "/v1/memories/k1": { status: 204 },
    });
    const client = createClient(fn);
    expect((await client.preferences()).map((p) => p.text)).toEqual(["FY starts in April"]);
    await client.addPreference("FY starts in April");
    await client.deletePreference("k1");
    const methods = calls.filter((c) => c.url.startsWith("/v1/memories")).map((c) => c.init?.method ?? "GET");
    expect(methods).toEqual(["GET", "POST", "DELETE"]);
  });

  it("explains a refused preference", async () => {
    const { fn } = fakeFetch({ ...TOKEN, "/v1/memories": { status: 422 } });
    await expect(createClient(fn).addPreference("27AAPFU0939F1ZV")).rejects.toThrow(/safety check/);
  });
});

describe("isFinished", () => {
  it("is true only for ready and failed", () => {
    expect(["queued", "processing", "ready", "failed"].map(isFinished)).toEqual([false, false, true, true]);
  });

  it("lists the files of the caller with the token", async () => {
    const files = [{ id: "w1", name: "Sales.xlsx", version: 2, status: "ready", is_current: true }];
    const { fn, calls } = fakeFetch({ ...TOKEN, "/v1/workbooks": { status: 200, body: files } });
    expect(await createClient(fn).workbooks()).toEqual(files);
    const call = calls.find((c) => c.url === "/v1/workbooks");
    expect((call?.init?.headers as Record<string, string>).Authorization).toBe("Bearer t0k");
  });
});
