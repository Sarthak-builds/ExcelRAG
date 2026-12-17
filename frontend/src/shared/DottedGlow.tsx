import { useEffect, useRef, useState } from "react";

type Props = {
  className?: string;
  /** distance between dot centres in px */
  gap?: number;
  /** dot radius in CSS px */
  radius?: number;
  /** CSS variable for the dot colour (a design token, so it follows the theme) */
  colorVar?: string;
  /** CSS variable for the glow of bright dots */
  glowVar?: string;
  /** opacity of the whole layer */
  opacity?: number;
  /** slowest and fastest dot, in rad/s */
  speedMin?: number;
  speedMax?: number;
};

type Dot = { x: number; y: number; phase: number; speed: number };

function token(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function makeDots(width: number, height: number, gap: number, speedMin: number, speedMax: number): Dot[] {
  const dots: Dot[] = [];
  const span = Math.max(speedMax - speedMin, 0);
  for (let i = -1; i < Math.ceil(width / gap) + 1; i++) {
    for (let j = -1; j < Math.ceil(height / gap) + 1; j++) {
      dots.push({
        x: i * gap + (j % 2 === 0 ? 0 : gap / 2), // every other row is offset
        y: j * gap,
        phase: Math.random() * Math.PI * 2,
        speed: speedMin + Math.random() * span,
      });
    }
  }
  return dots;
}

/** A canvas of dots that glow and dim on their own. Decoration only: it holds no information.
 *  With reduced motion it draws one still frame. Colours are tokens, so both themes work. */
export function DottedGlow({
  className,
  gap = 14,
  radius = 1.5,
  colorVar = "--ink-3",
  glowVar = "--mark",
  opacity = 0.7,
  speedMin = 0.3,
  speedMax = 1.4,
}: Props) {
  const box = useRef<HTMLDivElement | null>(null);
  const canvas = useRef<HTMLCanvasElement | null>(null);
  // Bumped when the theme changes, so the effect below reads the new token values.
  const [themeTick, setThemeTick] = useState(0);

  useEffect(() => {
    const observer = new MutationObserver(() => setThemeTick((n) => n + 1));
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme", "class"] });
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const host = box.current;
    const el = canvas.current;
    const ctx = el?.getContext("2d");
    if (!host || !el || !ctx) return;

    const dpr = Math.min(Math.max(1, window.devicePixelRatio || 1), 2);
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const dotColor = token(colorVar);
    const glowColor = token(glowVar);
    let dots: Dot[] = [];
    let raf = 0;
    let visible = true;

    const size = () => {
      const { width, height } = host.getBoundingClientRect();
      el.width = Math.max(1, Math.floor(width * dpr));
      el.height = Math.max(1, Math.floor(height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      dots = makeDots(width, height, gap, speedMin, speedMax);
    };

    const paint = (now: number) => {
      ctx.clearRect(0, 0, el.width, el.height);
      ctx.fillStyle = dotColor;
      const time = still ? 0 : now / 1000;
      for (const d of dots) {
        const wave = (time * d.speed + d.phase) % 2;
        const level = wave < 1 ? wave : 2 - wave; // 0..1..0, linear
        const alpha = 0.25 + 0.55 * level;
        const bright = alpha > 0.6 && !still;
        ctx.shadowColor = bright ? glowColor : "transparent";
        ctx.shadowBlur = bright ? 6 * ((alpha - 0.6) / 0.4) : 0;
        ctx.globalAlpha = alpha * opacity;
        ctx.beginPath();
        ctx.arc(d.x, d.y, radius, 0, Math.PI * 2);
        ctx.fill();
      }
    };

    const loop = (now: number) => {
      if (visible) paint(now);
      raf = requestAnimationFrame(loop);
    };

    const resizer = new ResizeObserver(() => {
      size();
      if (still) paint(0);
    });
    resizer.observe(host);
    const watcher = new IntersectionObserver((entries) => {
      visible = entries[0]?.isIntersecting ?? true;
    }, { threshold: 0.1 });
    watcher.observe(host);

    size();
    if (still) paint(0);
    else raf = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(raf);
      resizer.disconnect();
      watcher.disconnect();
    };
  }, [gap, radius, colorVar, glowVar, opacity, speedMin, speedMax, themeTick]);

  return (
    <div ref={box} aria-hidden className={className} style={{ position: "absolute", inset: 0 }}>
      <canvas ref={canvas} style={{ display: "block", width: "100%", height: "100%" }} />
    </div>
  );
}
