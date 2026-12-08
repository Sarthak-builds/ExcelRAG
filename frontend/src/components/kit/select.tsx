import { Check, ChevronDown } from "lucide-react";
import { Select as S } from "radix-ui";
import { cn } from "../../lib/cn";

export interface Option<T extends string> {
  value: T;
  label: string;
}

/** shadcn Select on Radix: keyboard and screen-reader support come from the primitive. */
export function Select<T extends string>({
  value,
  options,
  onChange,
  label,
  className,
}: {
  value: T;
  options: Option<T>[];
  onChange: (v: T) => void;
  label: string;
  className?: string;
}) {
  return (
    <S.Root value={value} onValueChange={(v) => onChange(v as T)}>
      <S.Trigger
        aria-label={label}
        className={cn("flex w-full items-center justify-between gap-2 rounded-sm border border-rule bg-paper px-3 py-2 text-left text-base text-ink hover:border-ink-3", className)}
      >
        <span className="min-w-0 truncate hi"><S.Value /></span>
        <S.Icon><ChevronDown aria-hidden className="size-4 text-ink-2" /></S.Icon>
      </S.Trigger>
      <S.Portal>
        <S.Content position="popper" sideOffset={2} className="z-20 max-h-80 w-(--radix-select-trigger-width) overflow-y-auto rounded-sm border border-rule bg-paper text-ink">
          <S.Viewport>
            {options.map((o) => (
              <S.Item key={o.value} value={o.value} className="flex cursor-pointer items-center gap-2 px-3 py-1.5 text-sm outline-none data-[highlighted]:bg-mark-wash">
                <S.ItemIndicator><Check aria-hidden className="size-4" /></S.ItemIndicator>
                <S.ItemText>{o.label}</S.ItemText>
              </S.Item>
            ))}
          </S.Viewport>
        </S.Content>
      </S.Portal>
    </S.Root>
  );
}
