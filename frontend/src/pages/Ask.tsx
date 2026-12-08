import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api/client";
import { SampleQuestions } from "../components/SampleQuestions";
import { Badge, SubmitButton, Cite, Field, Notice, Section } from "../components/ui";

export function AskPage() {
  const [question, setQuestion] = useState("What is the total taxable value of all GST sales invoices?");
  const mutation = useMutation({ mutationFn: (q: string) => api.ask(q) });
  const reply = mutation.data;
  return (
    <div>
      <h1 className="text-4xl">Ask live</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        This screen calls the running API. It needs Postgres, the models and an API key; the other screens do not.
      </p>
      <Section title="Question">
        <form onSubmit={(e) => { e.preventDefault(); mutation.mutate(question); }} className="flex flex-wrap gap-3">
          <Field label="Your question" className="min-w-64 flex-1" value={question} onChange={(e) => setQuestion(e.target.value)} />
          <SubmitButton type="submit" busy={mutation.isPending} disabled={!question.trim()} className="self-end">
            {mutation.isPending ? "Asking…" : "Ask"}
          </SubmitButton>
        </form>
        <SampleQuestions onPick={setQuestion} />
        {mutation.error ? <Notice title="No answer.">{mutation.error.message}</Notice> : null}
        {reply ? (
          <article className="reveal mt-6 rounded-sm border border-rule bg-paper p-4" aria-label="Answer">
            <div className="mb-2 flex gap-2">
              <Badge tone="mark">{reply.route}</Badge>
              {reply.declined ? <Badge tone="stop">✕ declined</Badge> : <Badge tone="ok">✓ answered</Badge>}
            </div>
            <p className="hi max-w-prose text-xl">{reply.answer}</p>
            {reply.decline_reason ? <p className="mt-1 text-sm text-ink-2">Reason: {reply.decline_reason}</p> : null}
            {reply.declined ? null : (
              <ul className="mt-4 list-none p-0 text-sm">
                {reply.sources.map((s) => (
                  <li key={s.label} className="flex items-baseline gap-2 border-t border-rule py-1.5">
                    <Cite label={s.label} />
                    <span>{s.kind === "sql" ? `SQL on ${s.sheet}` : `${s.workbook} › ${s.sheet} › rows ${s.row_start}–${s.row_end} (v${s.version})`}</span>
                  </li>
                ))}
              </ul>
            )}
          </article>
        ) : null}
      </Section>
    </div>
  );
}
