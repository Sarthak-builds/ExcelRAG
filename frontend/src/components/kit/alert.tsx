import { CircleX } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "../../lib/cn";

/** shadcn Alert, stop tone only. The icon and the title carry the meaning, so colour is never alone. */
export function Alert({ title, children, className }: { title: string; children?: ReactNode; className?: string }) {
  return (
    <div role="alert" className={cn("flex gap-3 rounded-sm border border-l-4 border-stop bg-paper p-3 text-stop", className)}>
      <CircleX aria-hidden className="mt-0.5 size-5 shrink-0" />
      <div>
        <p className="font-medium">{title}</p>
        {children ? <p className="text-sm">{children}</p> : null}
      </div>
    </div>
  );
}
