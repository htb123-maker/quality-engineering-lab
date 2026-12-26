import {
  CheckCircle2,
  CircleDashed,
  Clock3,
  Info,
  OctagonAlert,
  TriangleAlert,
  XCircle,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { StatusTone, StatusView } from "../lib/evidence";

const ICONS: Record<StatusTone, LucideIcon> = {
  success: CheckCircle2,
  warning: TriangleAlert,
  danger: XCircle,
  neutral: CircleDashed,
  progress: Clock3,
  info: Info,
};

interface StatusBadgeProps {
  status: StatusView;
  size?: "sm" | "md";
}

export function StatusBadge({ status, size = "sm" }: StatusBadgeProps) {
  const Icon = ICONS[status.tone];
  return (
    <span
      className={`status-badge status-${status.tone} status-${size}`}
      data-status={status.raw}
      title={status.label}
    >
      <Icon size={size === "sm" ? 13 : 15} strokeWidth={2.2} aria-hidden="true" />
      <span>{status.label}</span>
    </span>
  );
}

export function FailureBadge() {
  return (
    <span className="status-badge status-danger status-sm">
      <OctagonAlert size={13} strokeWidth={2.2} aria-hidden="true" />
      <span>FAILED</span>
    </span>
  );
}
