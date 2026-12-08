import type { InputHTMLAttributes, ReactNode } from "react";
import { cn } from "../lib/cn";
import { Alert } from "./kit/alert";
import { Badge } from "./kit/badge";
import { Button, type ButtonProps } from "./kit/button";
import { Input } from "./kit/input";
import { type Option, Select } from "./kit/select";

export { Badge };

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

/** Ruled placeholder lines while data loads: the page keeps its shape, so nothing jumps. */
export function Loading({ what }: { what: string }) {
  return (
    <div role="status" aria-live="polite" className="py-2">
      <p className="text-ink-2">Loading {what}…</p>
      <div aria-hidden className="mt-3 space-y-2 motion-safe:animate-pulse">
        <div className="h-3 w-3/4 rounded-sm bg-paper-2" />
        <div className="h-3 w-1/2 rounded-sm bg-paper-2" />
        <div className="h-3 w-2/3 rounded-sm bg-paper-2" />
      </div>
    </div>
  );
}

export function Notice({ title, children }: { title: string; children?: ReactNode }) {
  return <Alert title={title} className="mt-4">{children}</Alert>;
}

export function Failed({ error }: { error: unknown }) {
  const text = error instanceof Error ? error.message : "Unknown error";
  return <Notice title="Could not load the recorded data.">{text} Run make demo-data, then reload.</Notice>;
}

/** The primary button with a busy state. */
export function SubmitButton({ busy, ...props }: { busy?: boolean } & ButtonProps) {
  return <Button {...props} disabled={props.disabled || busy} />;
}

/** A labelled text input. One place for the look of every form field. */
export function Field({ label, className, ...props }: { label: string } & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className={cn("block text-sm text-ink-2", className)}>
      {label}
      <Input className="mt-1" {...props} />
    </label>
  );
}

/** `[S1]` or `[SQL]`: the citation chip. It wears the same turmeric wash as the highlighted source rows. */
export function Cite({ label }: { label: string }) {
  return <span className="mark-row inline-block rounded-sm px-1.5 py-0.5 text-xs font-semibold text-ink">[{label}]</span>;
}

export function Pick<T extends string>(props: { value: T; options: Option<T>[]; onChange: (v: T) => void; label: string }) {
  return (
    <div className="block max-w-xl text-sm text-ink-2">
      {props.label}
      <Select {...props} className="mt-1" />
    </div>
  );
}
