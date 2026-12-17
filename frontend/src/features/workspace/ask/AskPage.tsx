import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { type QueryReply, api } from "../../../api/client";
import { AnswerBlock } from "./AnswerBlock";
import { Button } from "../../../shared/kit/button";
import { Card } from "../../../shared/kit/card";
import { type ConversationView, canForget, canStartNew, forgetHint, threadIsGone } from "./conversation";
import { Preferences } from "./Preferences";
import { Badge, Field, Notice, SubmitButton } from "../../../shared/ui";

type Turn = { question: string; reply: QueryReply };

const EXAMPLES = [
  "What is the total taxable value of all GST sales invoices?",
  "Which SKUs have stock below their reorder level?",
  "Invoice INV/24-25/0007 ka buyer GSTIN kya hai?",
];

function SourcePanel({ reply, label }: { reply: QueryReply | undefined; label: string | undefined }) {
  const source = reply?.sources.find((s) => s.label === label);
  return (
    <Card title="Source" note="The rows an answer stands on. Pick a citation in an answer.">
      {source ? (
        <dl className="m-0 space-y-2 text-sm">
          <div className="mark-tint rounded-md px-2 py-1.5 font-medium">[{source.label}]</div>
          {source.kind === "sql" ? (
            <p className="m-0">A SQL result over <b>{source.sheet}</b>. The number is exact: the database calculated it.</p>
          ) : (
            <>
              <div><dt className="text-ink-2">Workbook</dt><dd className="m-0">{source.workbook}</dd></div>
              <div><dt className="text-ink-2">Sheet</dt><dd className="m-0">{source.sheet}</dd></div>
              <div><dt className="text-ink-2">Rows (Excel numbers)</dt><dd className="m-0 font-mono">{source.row_start}–{source.row_end}</dd></div>
              <div><dt className="text-ink-2">Version</dt><dd className="m-0">v{source.version}</dd></div>
            </>
          )}
        </dl>
      ) : (
        <p className="m-0 text-sm text-ink-2">
          {reply?.declined ? "A declined answer has no sources." : "No source picked."}
        </p>
      )}
    </Card>
  );
}

export function AskPage() {
  const [question, setQuestion] = useState("");
  // One conversation: the id the API gave back, and the turns shown so far. The server keeps the
  // memory; this screen keeps only the id.
  const [threadId, setThreadId] = useState<string | undefined>();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [picked, setPicked] = useState<{ turn: number; label: string } | null>(null);
  const files = useQuery({ queryKey: ["workbooks"], queryFn: () => api.workbooks(), retry: false });

  const ask = useMutation({
    mutationFn: (q: string) => api.ask(q, threadId),
    onSuccess: (reply, q) => {
      setThreadId(reply.thread_id ?? undefined);
      setTurns((t) => [...t, { question: q, reply }]);
      setPicked(null);
      setQuestion("");
    },
    onError: (error) => {
      if (threadIsGone(error)) setThreadId(undefined);
    },
  });
  const forget = useMutation({
    mutationFn: async () => {
      if (threadId) await api.forgetThread(threadId);
    },
    // A thread that is already gone is forgotten as well: the person's goal is reached.
    onSuccess: () => startNew(),
    onError: (error) => {
      if (threadIsGone(error)) startNew();
    },
  });
  // Clears everything the screen shows from the last conversation, errors and the typed question too.
  const startNew = () => {
    setThreadId(undefined);
    setTurns([]);
    setPicked(null);
    setQuestion("");
    ask.reset();
    forget.reset();
  };
  const view: ConversationView = {
    turns: turns.length,
    threadId,
    question,
    hasError: Boolean(ask.error ?? forget.error),
    forgetting: forget.isPending,
  };

  const lastIndex = turns.length - 1;
  const shown = picked ? turns[picked.turn] : turns[lastIndex];
  const hasFiles = (files.data ?? []).some((f) => f.status === "ready");

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl">Ask your spreadsheets</h1>
          <p className="mt-1 max-w-prose text-ink-2">
            Answers come with the rows that prove them. If the files do not hold the answer, the system says so.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={startNew} disabled={!canStartNew(view)}>New conversation</Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => forget.mutate()}
            disabled={!canForget(view)}
            title={forgetHint(view)}
          >
            {forget.isPending ? "Forgetting…" : "Forget this conversation"}
          </Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_17rem]">
        <div className="min-w-0 space-y-4">
          {files.data && !hasFiles ? (
            <Card title="No files yet" note="Upload a workbook before you ask.">
              <a href="#/app/files" className="text-sm underline underline-offset-2">Go to Files</a>
            </Card>
          ) : null}

          {turns.length === 0 ? (
            <Card title="Try a question" note="These are examples. Ask about your own files.">
              <ul className="m-0 flex list-none flex-col gap-2 p-0">
                {EXAMPLES.map((example) => (
                  <li key={example}>
                    <button
                      type="button"
                      onClick={() => setQuestion(example)}
                      className="hi w-full rounded-md border border-line bg-card px-3 py-2 text-left hover:border-ink-3"
                    >
                      {example}
                    </button>
                  </li>
                ))}
              </ul>
            </Card>
          ) : null}

          {turns.map((t, i) => (
            <div key={i} className="space-y-2">
              <p className="hi m-0 flex items-baseline gap-2 text-ink-2">
                <Badge>You</Badge>
                {t.question}
              </p>
              <AnswerBlock
                reply={t.reply}
                selected={picked?.turn === i ? picked.label : undefined}
                onSelect={(label) => setPicked({ turn: i, label })}
              />
            </div>
          ))}
          {ask.isPending ? <p role="status" className="m-0 text-ink-2">Asking…</p> : null}
          {ask.error ? <Notice title="Could not answer.">{ask.error.message}</Notice> : null}
          {forget.error ? <Notice title="Could not forget the conversation.">{forget.error.message}</Notice> : null}

          <Card>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (question.trim()) ask.mutate(question);
              }}
              className="flex flex-wrap items-end gap-3"
            >
              <Field label="Your question" className="min-w-64 flex-1" value={question} onChange={(e) => setQuestion(e.target.value)} />
              <SubmitButton type="submit" busy={ask.isPending} disabled={!question.trim()}>
                {ask.isPending ? "Asking…" : "Ask"}
              </SubmitButton>
            </form>
            <p className="mb-0 mt-2 text-xs text-ink-3">
              {threadId ? "Follow-ups such as “and for April?” use this conversation." : "A new conversation starts with your first question."}
            </p>
          </Card>
        </div>

        <aside className="space-y-4" aria-label="Source and memory">
          <SourcePanel reply={shown?.reply} label={picked?.label} />
          <Card title="Memory" note="Short settings the answers may use. Never personal identifiers.">
            <Preferences />
          </Card>
        </aside>
      </div>
    </div>
  );
}
