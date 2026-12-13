import { Moon, Sun } from "lucide-react";
import { cn } from "./cn";
import { themeToggleLabel, useTheme } from "./theme";

/** The one theme switch: an icon button (sun in the dark theme, moon in the light theme). */
export function ThemeToggle({ className }: { className?: string }) {
  const [theme, toggle] = useTheme();
  const Icon = theme === "dark" ? Sun : Moon;
  const label = themeToggleLabel(theme);
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={label}
      title={label}
      className={cn("inline-flex size-9 items-center justify-center rounded-full text-ink-2 hover:text-ink", className)}
    >
      <Icon aria-hidden className="size-[18px]" />
    </button>
  );
}
