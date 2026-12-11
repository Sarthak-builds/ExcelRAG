import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "../../lib/cn";

type CardProps = Omit<HTMLAttributes<HTMLElement>, "title"> & {
  title?: ReactNode;
  note?: ReactNode;
  action?: ReactNode;
  /** `answer` is the one card with a shadow (design.md): the thing the person came for. */
  variant?: "plain" | "answer";
  as?: "section" | "article" | "div";
};

/** One thing in a box: a stage, an answer, a file. The header names it; the body holds it. */
export function Card({ title, note, action, variant = "plain", as: Tag = "section", className, children, ...props }: CardProps) {
  return (
    <Tag
      className={cn(
        "rounded-2xl border border-line bg-card",
        variant === "answer" && "answer-in shadow-answer",
        className,
      )}
      {...props}
    >
      {title || action ? (
        <header className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 border-b border-line px-6 py-3.5">
          <div className="min-w-0">
            {title ? <h2 className="text-base">{title}</h2> : null}
            {note ? <p className="mt-0.5 max-w-prose text-sm text-ink-2">{note}</p> : null}
          </div>
          {action ? <div className="flex items-center gap-2">{action}</div> : null}
        </header>
      ) : null}
      <div className="px-6 py-5">{children}</div>
    </Tag>
  );
}
