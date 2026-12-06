import type { ReactNode } from "react";

/** A ruled section: the structure of a ledger page (a line on top, a title, a note). */
export function Section({ title, note, children }: { title: string; note?: ReactNode; children: ReactNode }) {
  return (
    <section className="border-t border-rule pt-4 mt-8 first:mt-0 first:border-t-0 first:pt-0">
      <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1 mb-3">
        <h2 className="text-2xl">{title}</h2>
        {note ? <p className="text-sm text-ink-2 max-w-prose">{note}</p> : null}
      </div>
      {children}
    </section>
  );
}

export function Badge({ children, tone = "plain" }: { children: ReactNode; tone?: "plain" | "ok" | "stop" | "mark" }) {
  const tones = {
    plain: "border-rule text-ink-2",
    ok: "border-ok text-ok",
    stop: "border-stop text-stop",
    mark: "border-mark bg-mark-wash text-ink",
  };
  return <span className={`inline-flex items-center rounded-sm border px-1.5 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
}

export function Stat({ value, label }: { value: ReactNode; label: string }) {
  return (
    <div className="min-w-28">
      <div className="font-display text-4xl leading-none">{value}</div>
      <div className="mt-1 text-sm text-ink-2">{label}</div>
    </div>
  );
}

export function Code({ children }: { children: ReactNode }) {
  return <pre className="overflow-x-auto bg-paper-2 border border-rule rounded-sm p-3 text-[13px] leading-relaxed whitespace-pre-wrap break-words">{children}</pre>;
}

export function Loading({ what }: { what: string }) {
  return <p className="text-ink-2">Loading {what}…</p>;
}

export function Failed({ error }: { error: unknown }) {
  const text = error instanceof Error ? error.message : "Unknown error";
  return (
    <div className="border border-stop rounded-sm p-3 text-stop">
      <p className="font-medium">Could not load the recorded data.</p>
      <p className="text-sm">{text}</p>
    </div>
  );
}

export function Pick<T extends string>({
  value,
  options,
  onChange,
  label,
}: {
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
  label: string;
}) {
  return (
    <label className="block text-sm text-ink-2">
      {label}
      <select
        className="mt-1 block w-full max-w-xl rounded-sm border border-rule bg-paper px-2 py-1.5 text-base text-ink"
        value={value}
        onChange={(e) => onChange(e.target.value as T)}
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
}
