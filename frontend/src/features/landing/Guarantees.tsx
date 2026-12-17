import type { ReactNode } from "react";
import { cn } from "../../shared/cn";
import { Badge } from "../../shared/ui";

function Tile({ title, text, className, children }: { title: string; text: string; className?: string; children: ReactNode }) {
  return (
    <li className={cn("flex flex-col rounded-3xl border border-line bg-card p-3", className)}>
      <div className="flex min-h-44 flex-1 items-center justify-center rounded-2xl bg-page p-5">{children}</div>
      <div className="px-3 pb-3 pt-5">
        <h3 className="text-2xl font-medium tracking-tight">{title}</h3>
        <p className="m-0 mt-2 max-w-md text-ink-2">{text}</p>
      </div>
    </li>
  );
}

const chip = "mark-tint rounded-full px-2 py-0.5 font-mono text-xs";

/** The four promises the pipeline keeps. Each tile shows the promise itself, not an icon for it. */
export function Guarantees() {
  return (
    <section aria-labelledby="guarantees" className="mx-auto max-w-5xl py-20">
      <h2 id="guarantees" className="max-w-xl text-4xl font-medium leading-tight tracking-tight md:text-5xl">
        An answer you can check in one click.
      </h2>
      <ul className="m-0 mt-12 grid list-none gap-5 p-0 md:grid-cols-5">
        <Tile className="md:col-span-3" title="Every number has a source" text="Each figure in an answer must appear in a row the answer cites. Click a citation to open the rows.">
          <p className="m-0 max-w-sm text-lg leading-relaxed">
            Voucher V/24-25/0010 is for Mehta Plastics <span className={chip}>[S1]</span>, and the total is calculated by the database <span className={chip}>[SQL]</span>.
          </p>
        </Tile>
        <Tile className="md:col-span-2" title="It can say no" text="If the rows do not hold the answer, you get a decline and no sources. Never a guess.">
          <div className="flex flex-col items-start gap-3">
            <Badge tone="stop">Declined</Badge>
            <p className="m-0 text-sm text-ink-2">No row in these files answers this question.</p>
          </div>
        </Tile>
        <Tile className="md:col-span-2" title="Totals come from SQL" text="The model writes one SELECT. The database adds up. A guard refuses anything that is not a SELECT.">
          <pre className="m-0 max-w-full overflow-x-auto rounded-xl border border-line bg-wash px-4 py-3 text-[13px]">SELECT SUM(taxable_value){"\n"}FROM gst_sales_fy24_25__sales</pre>
        </Tile>
        <Tile className="md:col-span-3" title="Restricted rows stay out" text="The tenant, access-group and current-version checks run inside the search itself. A restricted row never reaches the model.">
          <div className="flex flex-wrap justify-center gap-2">
            <Badge>tenant</Badge>
            <Badge>access group</Badge>
            <Badge>current version</Badge>
            <Badge tone="ok">checked inside the search</Badge>
          </div>
        </Tile>
      </ul>
    </section>
  );
}
