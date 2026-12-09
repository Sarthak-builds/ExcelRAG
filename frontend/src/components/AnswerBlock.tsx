import type { QueryReply } from "../api/client";
import { Badge, Cite } from "./ui";

/** One answer: route badge, answered or declined badge, the text, then the sources.
 *  A declined answer shows its reason and no sources (design.md). */
export function AnswerBlock({ reply }: { reply: QueryReply }) {
  return (
    <article className="reveal rounded-sm border border-rule bg-paper p-4" aria-label="Answer">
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
              <span>
                {s.kind === "sql" ? `SQL on ${s.sheet}` : `${s.workbook} › ${s.sheet} › rows ${s.row_start}–${s.row_end} (v${s.version})`}
              </span>
            </li>
          ))}
        </ul>
      )}
    </article>
  );
}
