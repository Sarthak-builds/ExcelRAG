import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { type QueryReply, api } from "../api/client";
import { AnswerBlock } from "../components/AnswerBlock";
import { Button } from "../components/kit/button";
import { Preferences } from "../components/Preferences";
import { SampleQuestions } from "../components/SampleQuestions";
import { Field, Notice, Section, SubmitButton } from "../components/ui";

type Turn = { question: string; reply: QueryReply };

export function AskPage() {
  const [question, setQuestion] = useState("What is the total taxable value of all GST sales invoices?");
  // One conversation: the id the API gave back, and the turns shown so far. The server keeps the
  // memory; this screen keeps only the id.
  const [threadId, setThreadId] = useState<string | undefined>();
  const [turns, setTurns] = useState<Turn[]>([]);
  const ask = useMutation({
    mutationFn: (q: string) => api.ask(q, threadId),
    onSuccess: (reply, q) => {
      setThreadId(reply.thread_id ?? undefined);
      setTurns((t) => [...t, { question: q, reply }]);
      setQuestion("");
    },
    onError: (error) => {
      // A 404 means the thread is gone (deleted or expired): the next question starts a new one.
      if ("status" in error && error.status === 404) setThreadId(undefined);
    },
  });
  const forget = useMutation({
    mutationFn: async () => {
      if (threadId) await api.forgetThread(threadId);
    },
    onSuccess: () => reset(),
  });
  const reset = () => {
    setThreadId(undefined);
    setTurns([]);
  };

  return (
    <div>
      <h1 className="text-4xl">Ask live</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        This screen calls the running API. It needs Postgres, the models and an API key; the other screens do not. Follow-up
        questions ("and for April?") work inside one conversation.
      </p>
      <Section title="Conversation" note={threadId ? "The API remembers this conversation until you forget it." : "A new conversation."}>
        <ol className="m-0 flex list-none flex-col gap-4 p-0">
          {turns.map((t, i) => (
            <li key={i}>
              <p className="hi mb-2 text-ink-2">“{t.question}”</p>
              <AnswerBlock reply={t.reply} />
            </li>
          ))}
        </ol>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask.mutate(question);
          }}
          className="mt-4 flex flex-wrap gap-3"
        >
          <Field label="Your question" className="min-w-64 flex-1" value={question} onChange={(e) => setQuestion(e.target.value)} />
          <SubmitButton type="submit" busy={ask.isPending} disabled={!question.trim()} className="self-end">
            {ask.isPending ? "Asking…" : "Ask"}
          </SubmitButton>
        </form>
        <div className="mt-3 flex gap-3">
          <Button variant="outline" size="sm" onClick={reset} disabled={turns.length === 0}>
            New conversation
          </Button>
          <Button variant="ghost" size="sm" onClick={() => forget.mutate()} disabled={!threadId || forget.isPending}>
            Forget this conversation
          </Button>
        </div>
        <SampleQuestions onPick={setQuestion} />
        {ask.error ? <Notice title="No answer.">{ask.error.message}</Notice> : null}
        {forget.error ? <Notice title="Not forgotten.">{forget.error.message}</Notice> : null}
      </Section>
      <Section title="Preferences" note="Short settings the answers may use. Never personal identifiers.">
        <Preferences />
      </Section>
    </div>
  );
}
