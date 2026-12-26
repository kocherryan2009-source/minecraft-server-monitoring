const WIDTH = 88;
const HEIGHT = 24;

/** Shape of the last 30 closes. Decorative: the figures next to it carry the values. */
export function Sparkline({ values }: { values: number[] }) {
  if (values.length < 2) return null;
  const min = Math.min(...values);
  const span = Math.max(...values) - min || 1;
  const points = values.map((value, index) => {
    const x = (index / (values.length - 1)) * (WIDTH - 4) + 2;
    const y = HEIGHT - 2 - ((value - min) / span) * (HEIGHT - 4);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const [endX, endY] = points[points.length - 1]!.split(",");
  return (
    <svg width={WIDTH} height={HEIGHT} aria-hidden className="text-ink-3 inline-block">
      <polyline points={points.join(" ")} fill="none" stroke="currentColor" strokeWidth="1.5" />
      <circle cx={endX} cy={endY} r="2" className="fill-ink" />
    </svg>
  );
}
