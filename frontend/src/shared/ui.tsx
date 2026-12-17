import type { InputHTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";
import { Alert } from "./kit/alert";
import { Badge } from "./kit/badge";
import { Button, type ButtonProps } from "./kit/button";
import { Card } from "./kit/card";
import { Input } from "./kit/input";
import { type Option, Select } from "./kit/select";

export { Badge };

/** A titled card. Every screen is a stack of these, so the structure is the same everywhere. */
export function Section({ title, note, children }: { title: string; note?: ReactNode; children: ReactNode }) {
  return (
    <Card title={title} note={note} className="mt-6 first:mt-0">
      {children}
    </Card>
  );
}

export function Stat({ value, label }: { value: ReactNode; label: string }) {
  return (
    <div className="min-w-0">
      <div className="text-3xl font-semibold leading-none tracking-tight sm:text-4xl">{value}</div>
      <div className="mt-1 text-sm text-ink-2">{label}</div>
    </div>
  );
}

export function Code({ children }: { children: ReactNode }) {
  return <pre className="overflow-x-auto bg-wash border border-line rounded-md p-3 text-[13px] leading-relaxed whitespace-pre-wrap break-words">{children}</pre>;
}

/** Ruled placeholder lines while data loads: the page keeps its shape, so nothing jumps. */
export function Loading({ what }: { what: string }) {
  return (
    <div role="status" aria-live="polite" className="py-2">
      <p className="text-ink-2">Loading {what}…</p>
      <div aria-hidden className="mt-3 space-y-2 motion-safe:animate-pulse">
        <div className="h-3 w-3/4 rounded-md bg-wash" />
        <div className="h-3 w-1/2 rounded-md bg-wash" />
        <div className="h-3 w-2/3 rounded-md bg-wash" />
      </div>
    </div>
  );
}

export function Notice({ title, children }: { title: string; children?: ReactNode }) {
  return <Alert title={title} className="mt-4">{children}</Alert>;
}

export function Failed({ error }: { error: unknown }) {
  const text = error instanceof Error ? error.message : "Something went wrong.";
  return <Notice title="Could not load the recorded data.">{text} Reload the page to try again.</Notice>;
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

/** `[S1]` or `[SQL]`: the citation chip. It wears the same turmeric wash as the highlighted source rows.
 *  With `onSelect` it is a button that picks the source it names. */
export function Cite({ label, onSelect, active }: { label: string; onSelect?: (label: string) => void; active?: boolean }) {
  const look = `mark-tint inline-block rounded-md px-1.5 py-0.5 text-xs font-semibold text-ink ${active ? "ring-2 ring-ink" : ""}`;
  if (!onSelect) return <span className={look}>[{label}]</span>;
  return (
    <button type="button" onClick={() => onSelect(label)} aria-pressed={active} aria-label={`Show source ${label}`} className={`${look} cursor-pointer`}>
      [{label}]
    </button>
  );
}

export function Pick<T extends string>(props: { value: T; options: Option<T>[]; onChange: (v: T) => void; label: string }) {
  return (
    <div className="block max-w-xl text-sm text-ink-2">
      {props.label}
      <Select {...props} className="mt-1" />
    </div>
  );
}
