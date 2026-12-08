import { type VariantProps, cva } from "class-variance-authority";
import type { HTMLAttributes } from "react";
import { cn } from "../../lib/cn";

const badge = cva("inline-flex items-center rounded-sm border px-1.5 py-0.5 text-xs font-medium", {
  variants: {
    tone: {
      plain: "border-rule text-ink-2",
      ok: "border-ok text-ok",
      stop: "border-stop text-stop",
      mark: "border-mark bg-mark-wash text-ink",
    },
  },
  defaultVariants: { tone: "plain" },
});

export type BadgeProps = HTMLAttributes<HTMLSpanElement> & VariantProps<typeof badge>;

export function Badge({ className, tone, ...props }: BadgeProps) {
  return <span className={cn(badge({ tone }), className)} {...props} />;
}
