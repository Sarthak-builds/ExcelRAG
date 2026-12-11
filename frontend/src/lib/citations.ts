export type AnswerPart = { kind: "text"; value: string } | { kind: "cite"; label: string };

// `[S1]`, `[S12]` or `[SQL]`: the labels the answer prompt hands out (architecture §10.1).
const CITATION = /\[(S\d+|SQL)\]/g;

/** The answer text as text and citation parts, in order, so a citation can be drawn as a chip. */
export function splitCitations(answer: string): AnswerPart[] {
  const parts: AnswerPart[] = [];
  let last = 0;
  for (const match of answer.matchAll(CITATION)) {
    const index = match.index ?? 0;
    if (index > last) parts.push({ kind: "text", value: answer.slice(last, index) });
    parts.push({ kind: "cite", label: match[1] as string });
    last = index + match[0].length;
  }
  if (last < answer.length) parts.push({ kind: "text", value: answer.slice(last) });
  return parts;
}
