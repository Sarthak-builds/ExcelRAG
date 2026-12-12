import { Badge, Code, Failed, Loading, Section } from "../../shared/ui";
import { useGuard, useSqlReference } from "../../shared/recorded/demo";

export function SqlPage() {
  const guard = useGuard();
  const ref = useSqlReference();
  return (
    <div>
      <h1 className="text-4xl">Totals come from SQL, not from a guess</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        A model adding up hundreds of rows will drift. So for totals and counts the model writes one SQL query, a guard checks it, and
        DuckDB runs it on read-only tables that hold only what the user may see.
      </p>
      <Section title="Reference queries" note="Written by hand, run by our executor, compared with the generator's ground truth.">
        {ref.error ? <Failed error={ref.error} /> : null}
        {ref.isLoading ? <Loading what="queries" /> : null}
        <ul className="list-none p-0 m-0 grid gap-4 md:grid-cols-2">
          {ref.data?.map((r) => (
            <li key={r.id} className="bg-card border border-line rounded-md p-3">
              <p className="text-sm hi">{r.question}</p>
              <Code>{r.sql}</Code>
              <p className="mt-2 text-sm">
                Result <b>{Number(r.result).toLocaleString("en-IN", { maximumFractionDigits: 2 })}</b> · expected <b>{r.expected}</b>{" "}
                <Badge tone={r.matches ? "ok" : "stop"}>{r.matches ? "equal" : "different"}</Badge>
              </p>
            </li>
          ))}
        </ul>
      </Section>
      <Section title="The guard" note="Each statement below went through the real guard, as a user in the finance group.">
        {guard.error ? <Failed error={guard.error} /> : null}
        {guard.isLoading ? <Loading what="guard results" /> : null}
        <ul className="list-none p-0 m-0 bg-card border border-line rounded-md">
          {guard.data?.map((g) => (
            <li key={g.label} className="grid md:grid-cols-[11rem_1fr_16rem] gap-2 p-3 border-b border-line last:border-0 items-start">
              <span className="text-sm font-medium">{g.label}</span>
              <code className="text-[13px] break-words">{g.sql}</code>
              <span className="text-sm">
                <Badge tone={g.allowed ? "ok" : "stop"}>{g.allowed ? "allowed" : "blocked"}</Badge>{" "}
                <span className="text-ink-2">{g.allowed ? (g.runs && g.runs !== g.sql ? "runs as: " + g.runs.slice(0, 90) : "") : g.reason}</span>
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-2 text-sm text-ink-2 max-w-prose">
          The text that runs is rebuilt from the parsed tree, so a comment cannot hide a second statement. A table the user may not read
          has no view at all.
        </p>
      </Section>
    </div>
  );
}
