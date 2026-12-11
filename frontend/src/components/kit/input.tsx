import type { InputHTMLAttributes } from "react";
import { cn } from "../../lib/cn";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn("block w-full rounded-xl border border-line bg-card px-3.5 py-2 text-base text-ink hi hover:border-ink-3", className)}
      {...props}
    />
  );
}
