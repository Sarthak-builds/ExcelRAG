import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { Badge, Section } from "../components/ui";

type Source = { label: string; kind: string; workbook: string; sheet: string; row_start: number; row_end: number; version: number };
type Reply = { answer: string; declined: boolean; decline_reason: string | null; sources: Source[]; route: string; sql_ok: boolean | null };

async function ask(question: string): Promise<Reply> {
  // Development login: the API signs a token for a demo user (only when ENV=dev).
  const login = await fetch("/v1/dev/token", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tenant_id: "eval", user_id: "eval-user-eval", email: "eval@eval.local", groups: ["finance"] }),
  });
  if (!login.ok) throw new Error("The API is not running, or it is not in dev mode. Start it with: make dev");
  const { access_token } = (await login.json()) as { access_token: string };
  const response = await fetch("/v1/query", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${access_token}` },
    body: JSON.stringify({ question }),
  });
  if (response.status === 503) throw new Error("The API has no answer model: set ANTHROPIC_API_KEY and restart it.");
  if (!response.ok) throw new Error(`The API answered ${response.status}.`);
  return (await response.json()) as Reply;
}

export function AskPage() {
  const [question, setQuestion] = useState("What is the total taxable value of all GST sales invoices?");
  const mutation = useMutation({ mutationFn: ask });
  const reply = mutation.data;
  return (
    <div>
      <h1 className="text-4xl">Ask live</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        This screen calls the running API. It needs Postgres, the models and an API key; the other screens do not.
      </p>
      <Section title="Question">
        <form onSubmit={(e) => { e.preventDefault(); mutation.mutate(question); }} className="flex flex-wrap gap-3">
          <label className="flex-1 min-w-64 text-sm text-ink-2">
            Your question
            <input className="mt-1 block w-full rounded-sm border border-rule bg-paper px-3 py-2 text-base text-ink hi" value={question} onChange={(e) => setQuestion(e.target.value)} />
          </label>
          <button type="submit" disabled={mutation.isPending || !question.trim()} className="self-end rounded-sm bg-ink text-paper px-4 py-2 font-medium disabled:opacity-50">
            {mutation.isPending ? "Asking…" : "Ask"}
          </button>
        </form>
        {mutation.error ? (
          <div role="alert" className="mt-4 border border-stop rounded-sm p-3 text-stop">
            <p className="font-medium">No answer.</p>
            <p className="text-sm">{mutation.error.message}</p>
          </div>
        ) : null}
        {reply ? (
          <div className="mt-6 bg-paper border border-rule rounded-sm p-4 reveal">
            <div className="flex gap-2 mb-2"><Badge tone="mark">{reply.route}</Badge>{reply.declined ? <Badge tone="stop">declined</Badge> : <Badge tone="ok">answered</Badge>}</div>
            <p className="text-xl hi">{reply.answer}</p>
            {reply.decline_reason ? <p className="text-sm text-ink-2 mt-1">Reason: {reply.decline_reason}</p> : null}
            <ul className="mt-4 list-none p-0 text-sm">
              {reply.sources.map((s) => (
                <li key={s.label} className="py-1 border-t border-rule"><b>[{s.label}]</b> {s.kind === "sql" ? `SQL on ${s.sheet}` : `${s.workbook} › ${s.sheet} › rows ${s.row_start}–${s.row_end} (v${s.version})`}</li>
              ))}
            </ul>
          </div>
        ) : null}
      </Section>
    </div>
  );
}
