interface LatencyBarsProps {
  p95: number;
  p99: number;
}

export function LatencyBars({ p95, p99 }: LatencyBarsProps) {
  const max = Math.max(p99 * 1.15, 1);
  const rows = [
    { label: "P95", value: p95, tone: "p95" },
    { label: "P99", value: p99, tone: "p99" },
  ];
  return (
    <div className="latency-bars" aria-label={`P95 ${p95} 毫秒，P99 ${p99} 毫秒`}>
      {rows.map((row) => (
        <div className="latency-row" key={row.label}>
          <span className="latency-label">{row.label}</span>
          <div className="latency-track">
            <div
              className={`latency-fill latency-${row.tone}`}
              style={{ width: `${Math.max(8, (row.value / max) * 100)}%` }}
            />
          </div>
          <strong className="latency-value">{row.value} ms</strong>
        </div>
      ))}
    </div>
  );
}
