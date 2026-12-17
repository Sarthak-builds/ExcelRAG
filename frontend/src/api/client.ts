import { OFFLINE, messageFor } from "./messages";
import type { components } from "./schema";

// Every type here comes from the generated `schema.d.ts` (make api-client). Nothing is written by hand.
export type QueryReply = components["schemas"]["QueryResponse"];
export type UploadReply = components["schemas"]["UploadResponse"];
export type WorkbookStatus = components["schemas"]["WorkbookStatus"];
export type Source = components["schemas"]["SourceOut"];
export type Preference = components["schemas"]["Preference"];

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

type FetchFn = typeof fetch;

// The development login: the API signs a token for a demo user (only when ENV=dev, ADR-0006).
const DEMO_USER = { tenant_id: "demo", user_id: "demo-user", email: "demo@demo.local", groups: ["finance"] };

export function createClient(rawFetch: FetchFn = (...args) => fetch(...args)) {
  // A browser throws (not a status) when nothing answers: say "offline", not "Failed to fetch".
  const fetchFn: FetchFn = async (...args) => {
    try {
      return await rawFetch(...args);
    } catch {
      throw new ApiError(OFFLINE, 0);
    }
  };

  async function token(): Promise<string> {
    const response = await fetchFn("/v1/dev/token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(DEMO_USER),
    });
    if (!response.ok) {
      throw new ApiError(OFFLINE, response.status);
    }
    return ((await response.json()) as components["schemas"]["DevTokenResponse"]).access_token;
  }

  async function checked<T>(response: Response): Promise<T> {
    if (!response.ok) throw new ApiError(messageFor(response.status), response.status);
    return (await response.json()) as T;
  }

  async function checkedEmpty(response: Response): Promise<void> {
    if (!response.ok) throw new ApiError(messageFor(response.status), response.status);
  }

  return {
    async ask(question: string, threadId?: string): Promise<QueryReply> {
      // A thread id makes this a follow-up. The server checks that the thread is this user's.
      const body: components["schemas"]["QueryRequest"] = { question, ...(threadId ? { thread_id: threadId } : {}) };
      const response = await fetchFn("/v1/query", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${await token()}` },
        body: JSON.stringify(body),
      });
      return checked<QueryReply>(response);
    },

    async forgetThread(threadId: string): Promise<void> {
      await checkedEmpty(
        await fetchFn(`/v1/threads/${threadId}`, { method: "DELETE", headers: { Authorization: `Bearer ${await token()}` } }),
      );
    },

    async preferences(): Promise<Preference[]> {
      return checked<Preference[]>(await fetchFn("/v1/memories", { headers: { Authorization: `Bearer ${await token()}` } }));
    },

    async addPreference(text: string): Promise<Preference> {
      const response = await fetchFn("/v1/memories", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${await token()}` },
        body: JSON.stringify({ text }),
      });
      return checked<Preference>(response);
    },

    async deletePreference(key: string): Promise<void> {
      await checkedEmpty(
        await fetchFn(`/v1/memories/${key}`, { method: "DELETE", headers: { Authorization: `Bearer ${await token()}` } }),
      );
    },

    async upload(file: File, groups: string[]): Promise<UploadReply> {
      const form = new FormData(); // the browser sets the multipart boundary: no Content-Type here
      form.append("file", file);
      for (const group of groups) form.append("access_groups", group);
      const response = await fetchFn("/v1/workbooks", {
        method: "POST",
        headers: { Authorization: `Bearer ${await token()}` },
        body: form,
      });
      return checked<UploadReply>(response);
    },

    async workbooks(): Promise<WorkbookStatus[]> {
      const response = await fetchFn("/v1/workbooks", {
        headers: { Authorization: `Bearer ${await token()}` },
      });
      return checked<WorkbookStatus[]>(response);
    },

    async status(workbookId: string): Promise<WorkbookStatus> {
      const response = await fetchFn(`/v1/workbooks/${workbookId}`, {
        headers: { Authorization: `Bearer ${await token()}` },
      });
      return checked<WorkbookStatus>(response);
    },
  };
}

export const api = createClient();

/** The ingest job is over when the workbook is ready or failed. The screen polls until then. */
export function isFinished(status: string): boolean {
  return status === "ready" || status === "failed";
}
