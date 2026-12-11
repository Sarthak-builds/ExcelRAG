import { type VariantProps, cva } from "class-variance-authority";
import type { ButtonHTMLAttributes } from "react";
import { cn } from "../../lib/cn";

// shadcn/ui Button, themed to context/design.md: pill, no shadow, ink on the page colour.
const button = cva(
  "inline-flex items-center justify-center gap-2 rounded-full font-medium disabled:cursor-not-allowed disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-ink text-page hover:bg-ink-2",
        outline: "border border-line bg-card text-ink hover:border-ink-3",
        ghost: "text-ink-2 hover:text-ink",
      },
      size: { default: "px-5 py-2", sm: "px-3 py-1 text-sm" },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);

export type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & VariantProps<typeof button>;

export function Button({ className, variant, size, ...props }: ButtonProps) {
  return <button className={cn(button({ variant, size }), className)} {...props} />;
}
