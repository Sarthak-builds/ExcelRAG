// A free Cloudflare Worker: one stable address in front of a quick tunnel whose address changes
// each time Docker starts. The tunnel container registers its address here (PUT /_register);
// everything under /v1 is forwarded to it. When no tunnel answers, the Worker says "offline" (521),
// and the UI shows its offline message instead of a raw error.

const QUICK_TUNNEL = /^https:\/\/[a-z0-9-]+\.trycloudflare\.com$/;
const KEY = "url";

const json = (status, body) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

const offline = () => json(521, { detail: "The server is offline." });

// Compared in constant time, so the response time does not leak how much of the secret matched.
function sameSecret(given, expected) {
  if (!expected || given.length !== expected.length) return false;
  let diff = 0;
  for (let i = 0; i < given.length; i += 1) diff |= given.charCodeAt(i) ^ expected.charCodeAt(i);
  return diff === 0;
}

async function register(request, env) {
  if (request.method !== "PUT") return json(405, { detail: "Use PUT." });
  if (!sameSecret(request.headers.get("x-register-secret") ?? "", env.REGISTER_SECRET)) {
    return json(403, { detail: "Wrong secret." });
  }
  const { url } = await request.json().catch(() => ({}));
  if (typeof url !== "string" || !QUICK_TUNNEL.test(url)) return json(400, { detail: "Not a quick tunnel address." });
  await env.TUNNEL.put(KEY, url);
  return new Response(null, { status: 204 });
}

// cloudflared answers 530 when the tunnel is gone, and a plain-text 502 when the API is down.
// The API's own errors are JSON, so a JSON 502 (the model failed) must pass through.
function tunnelIsDown(response) {
  if (response.status === 530) return true;
  return response.status === 502 && !(response.headers.get("content-type") ?? "").includes("json");
}

async function forward(request, target, fetchFn) {
  const url = new URL(request.url);
  const headers = new Headers(request.headers);
  headers.delete("host");
  const hasBody = !["GET", "HEAD"].includes(request.method);
  const upstream = new Request(`${target}${url.pathname}${url.search}`, {
    method: request.method,
    headers,
    body: hasBody ? await request.arrayBuffer() : undefined,
    redirect: "manual",
  });
  try {
    const response = await fetchFn(upstream);
    return tunnelIsDown(response) ? offline() : response;
  } catch {
    return offline();
  }
}

export async function handle(request, env, fetchFn = fetch) {
  const { pathname } = new URL(request.url);
  if (pathname === "/_register") return register(request, env);
  // Only the API is public. Docs and the OpenAPI file stay behind the tunnel.
  if (!pathname.startsWith("/v1/")) return json(404, { detail: "Not found." });
  const target = await env.TUNNEL.get(KEY);
  return target ? forward(request, target, fetchFn) : offline();
}

export default { fetch: (request, env) => handle(request, env) };
