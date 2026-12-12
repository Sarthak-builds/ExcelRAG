import type { QueryReply } from "../../../api/client";
import { splitCitations } from "./citations";
import { Card } from "../../../shared/kit/card";
import { Badge, Cite } from "../../../shared/ui";

/** One answer: route badge, answered or declined badge, the text with its citation chips.
 *  A declined answer shows its reason and no sources (design.md). A chip picks its source. */
export function AnswerBlock({
  reply,
  selected,
  onSelect,
}: {
  reply: QueryReply;
  selected?: string;
  onSelect?: (label: string) => void;
}) {
  return (
    <Card
      as="article"
      variant="answer"
      aria-label="Answer"
      title={
        <span className="flex flex-wrap items-center gap-2">
          <Badge tone="mark">{reply.route}</Badge>
          {reply.declined ? <Badge tone="stop">✕ declined</Badge> : <Badge tone="ok">✓ answered</Badge>}
        </span>
      }
    >
      <p className="hi max-w-prose text-lg leading-relaxed">
        {splitCitations(reply.answer).map((part, i) =>
          part.kind === "text" ? (
            <span key={i}>{part.value}</span>
          ) : (
            <Cite key={i} label={part.label} active={selected === part.label} onSelect={reply.declined ? undefined : onSelect} />
          ),
        )}
      </p>
      {reply.decline_reason ? <p className="mt-2 text-sm text-ink-2">Reason: {reply.decline_reason}</p> : null}
      {reply.declined || reply.sources.length === 0 ? null : (
        <p className="mb-0 mt-4 flex flex-wrap items-center gap-2 text-sm text-ink-2">
          Sources the answer was built from:
          {reply.sources.map((s) => (
            <Cite key={s.label} label={s.label} active={selected === s.label} onSelect={onSelect} />
          ))}
        </p>
      )}
    </Card>
  );
}
