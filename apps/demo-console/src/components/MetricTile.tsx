import type { LucideIcon } from "lucide-react";

interface MetricTileProps {
  icon: LucideIcon;
  label: string;
  value: string;
  detail: string;
  accent?: "teal" | "amber" | "blue" | "red";
}

export function MetricTile({
  icon: Icon,
  label,
  value,
  detail,
  accent = "teal",
}: MetricTileProps) {
  return (
    <article className={`metric-tile accent-${accent}`}>
      <div className="metric-tile-top">
        <span className="metric-label">{label}</span>
        <Icon size={18} aria-hidden="true" />
      </div>
      <strong className="metric-value">{value}</strong>
      <span className="metric-detail">{detail}</span>
    </article>
  );
}
