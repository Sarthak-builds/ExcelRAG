// A band of spreadsheet cells that thins out upward. One cell is turmeric: the one that holds the answer.
const COLS = 72;
const ROWS = 9;
const CELL = 12;
const GAP = 6;
const ANSWER = { col: 41, row: 6 } as const;

// A fixed seed keeps the pattern identical on every render and every build.
function cells(): { x: number; y: number; answer: boolean; faint: boolean }[] {
  let seed = 7;
  const next = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const out: { x: number; y: number; answer: boolean; faint: boolean }[] = [];
  for (let r = 0; r < ROWS; r++) {
    const density = Math.pow((r + 1) / ROWS, 1.6);
    for (let c = 0; c < COLS; c++) {
      const answer = c === ANSWER.col && r === ANSWER.row;
      if (answer || next() < density) out.push({ x: c * (CELL + GAP), y: r * (CELL + GAP), answer, faint: next() < 0.45 });
    }
  }
  return out;
}

const PATTERN = cells();

export function CellBand() {
  const width = COLS * (CELL + GAP) - GAP;
  const height = ROWS * (CELL + GAP) - GAP;
  return (
    <svg aria-hidden viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="xMidYMax slice" className="block h-28 w-full md:h-36">
      {PATTERN.map((c) => (
        <rect
          key={`${c.x}-${c.y}`}
          x={c.x}
          y={c.y}
          width={CELL}
          height={CELL}
          rx={2}
          fill={c.answer ? "var(--mark)" : "var(--ink-3)"}
          opacity={c.answer ? 1 : c.faint ? 0.22 : 0.5}
        />
      ))}
    </svg>
  );
}
