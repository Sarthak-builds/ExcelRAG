import { useQuestions } from "../lib/demo";
import { Badge } from "./ui";

const PICK = ["q001", "q007", "q014", "q021", "q026", "q029", "q030"];

/** Questions from the labelled eval set, one per kind. Each shows the route and the language the
 *  eval expects, and whether the right answer is "I do not know". Pick one to fill the box. */
export function SampleQuestions({ onPick }: { onPick: (question: string) => void }) {
  const questions = useQuestions();
  if (!questions.data) return null;
  const samples = PICK.map((id) => questions.data.find((q) => q.id === id)).filter((q) => q !== undefined);
  return (
    <div className="mt-4">
      <p className="text-sm text-ink-2">Sample questions from the eval set. Pick one.</p>
      <ul className="mt-2 flex flex-col gap-2 p-0 list-none">
        {samples.map((q) => (
          <li key={q.id}>
            <button
              type="button"
              onClick={() => onPick(q.question)}
              className="w-full text-left rounded-sm border border-rule bg-paper px-3 py-2 hover:border-mark focus-visible:outline-2 focus-visible:outline-mark"
            >
              <span className="hi">{q.question}</span>
              <span className="mt-1 flex flex-wrap gap-1.5">
                <Badge tone="mark">{q.route}</Badge>
                <Badge>{q.lang}</Badge>
                {q.expected_behavior === "decline" ? <Badge tone="stop">should decline</Badge> : null}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
