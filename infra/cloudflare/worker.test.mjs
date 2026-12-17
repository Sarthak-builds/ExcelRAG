import assert from "node:assert/strict";
import { test } from "node:test";
import { handle } from "./worker.mjs";

const TUNNEL = "https://quiet-river-1234.trycloudflare.com";

function kv(initial) {
  const store = new Map(initial ? [["url", initial]] : []);
  return { get: async (key) => store.get(key) ?? null, put: async (key, value) => void store.set(key, value) };
}

function env(initialUrl) {
  return { TUNNEL: kv(initialUrl), REGISTER_SECRET: "s3cret" };
}

function register(body, secret = "s3cret") {
  return new Request("https://api.example.workers.dev/_register", {
    method: "PUT",
    headers: { "x-register-secret": secret, "content-type": "application/json" },
    body: JSON.stringify(body),
  });
}

test("register stores the tunnel address when the secret is right", async () => {
  const e = env();
  const response = await handle(register({ url: TUNNEL }), e, async () => assert.fail("no upstream call"));
  assert.equal(response.status, 204);
  assert.equal(await e.TUNNEL.get("url"), TUNNEL);
});

test("register is refused with 403 when the secret is wrong", async () => {
  const e = env();
  const response = await handle(register({ url: TUNNEL }, "nope"), e, async () => assert.fail());
  assert.equal(response.status, 403);
  assert.equal(await e.TUNNEL.get("url"), null);
});

test("register is refused with 400 when the address is not a quick tunnel", async () => {
  const e = env();
  const response = await handle(register({ url: "https://evil.example.com" }), e, async () => assert.fail());
  assert.equal(response.status, 400);
});

test("a request answers 521 offline when no tunnel is registered", async () => {
  const request = new Request("https://api.example.workers.dev/v1/query", { method: "POST", body: "{}" });
  const response = await handle(request, env(), async () => assert.fail());
  assert.equal(response.status, 521);
  assert.match((await response.json()).detail, /offline/i);
});

test("a /v1 request goes to the tunnel with its method, headers and body", async () => {
  const seen = [];
  const upstream = async (request) => {
    seen.push({ url: request.url, method: request.method, auth: request.headers.get("authorization"), body: await request.text() });
    return new Response('{"answer":"ok"}', { status: 200, headers: { "content-type": "application/json" } });
  };
  const request = new Request("https://api.example.workers.dev/v1/query?x=1", {
    method: "POST",
    headers: { authorization: "Bearer abc", "content-type": "application/json" },
    body: '{"question":"total?"}',
  });

  const response = await handle(request, env(TUNNEL), upstream);

  assert.equal(response.status, 200);
  assert.deepEqual(seen, [{ url: `${TUNNEL}/v1/query?x=1`, method: "POST", auth: "Bearer abc", body: '{"question":"total?"}' }]);
});

test("a path outside /v1 is refused with 404 and never reaches the tunnel", async () => {
  const request = new Request("https://api.example.workers.dev/openapi.json");
  const response = await handle(request, env(TUNNEL), async () => assert.fail());
  assert.equal(response.status, 404);
});

test("a dead tunnel answers 521 when the connection fails", async () => {
  const request = new Request("https://api.example.workers.dev/v1/workbooks");
  const response = await handle(request, env(TUNNEL), async () => {
    throw new TypeError("network");
  });
  assert.equal(response.status, 521);
});

test("a dead tunnel answers 521 when Cloudflare says the tunnel is down (530)", async () => {
  const request = new Request("https://api.example.workers.dev/v1/workbooks");
  const response = await handle(request, env(TUNNEL), async () => new Response("error code: 1033", { status: 530 }));
  assert.equal(response.status, 521);
});

test("a plain-text 502 from the tunnel (API container down) answers 521", async () => {
  const request = new Request("https://api.example.workers.dev/v1/workbooks");
  const upstream = async () => new Response("Bad gateway", { status: 502, headers: { "content-type": "text/plain" } });
  const response = await handle(request, env(TUNNEL), upstream);
  assert.equal(response.status, 521);
});

test("a JSON 502 from the API itself (the model failed) passes through unchanged", async () => {
  const request = new Request("https://api.example.workers.dev/v1/query", { method: "POST", body: "{}" });
  const upstream = async () =>
    new Response('{"detail":"model failed"}', { status: 502, headers: { "content-type": "application/json" } });
  const response = await handle(request, env(TUNNEL), upstream);
  assert.equal(response.status, 502);
  assert.equal((await response.json()).detail, "model failed");
});
