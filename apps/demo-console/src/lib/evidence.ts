import type { CiSnapshot, EvidenceStatus } from "../types";

export type StatusTone =
  | "success"
  | "warning"
  | "danger"
  | "neutral"
  | "progress"
  | "info";

export interface StatusView {
  label: string;
  tone: StatusTone;
  raw: string;
}

export function statusFromLimitation(status: EvidenceStatus): StatusView {
  const tone: StatusTone =
    status === "PASS"
      ? "success"
      : status === "FAILED"
        ? "danger"
        : status === "PARTIAL" || status === "BLOCKED"
          ? "warning"
          : status === "IN PROGRESS"
            ? "progress"
            : "neutral";
  return { label: status, tone, raw: status.toLowerCase() };
}

export function statusFromCiJob(status: string, conclusion: string | null): StatusView {
  const normalizedStatus = status.toLowerCase();
  const normalizedConclusion = conclusion?.toLowerCase() ?? null;
  if (normalizedStatus !== "completed") {
    if (normalizedStatus === "queued") {
      return { label: "QUEUED", tone: "info", raw: normalizedStatus };
    }
    return {
      label: normalizedStatus === "in_progress" ? "IN PROGRESS" : normalizedStatus.toUpperCase(),
      tone: "progress",
      raw: normalizedStatus,
    };
  }
  if (normalizedConclusion === "success") {
    return { label: "PASS", tone: "success", raw: "success" };
  }
  if (normalizedConclusion === "failure" || normalizedConclusion === "timed_out") {
    return { label: "FAILED", tone: "danger", raw: normalizedConclusion };
  }
  if (normalizedConclusion === "cancelled") {
    return { label: "CANCELLED", tone: "neutral", raw: normalizedConclusion };
  }
  if (normalizedConclusion === "skipped") {
    return { label: "SKIPPED", tone: "neutral", raw: normalizedConclusion };
  }
  return {
    label: (normalizedConclusion ?? "UNKNOWN").toUpperCase(),
    tone: "warning",
    raw: normalizedConclusion ?? "unknown",
  };
}

export function statusFromCiRun(ci: CiSnapshot | null): StatusView {
  if (!ci) {
    return { label: "NOT RUN", tone: "neutral", raw: "not_run" };
  }
  const normalizedStatus = ci.status.toLowerCase();
  if (normalizedStatus !== "completed") {
    return {
      label: normalizedStatus === "queued" ? "QUEUED" : "IN PROGRESS",
      tone: normalizedStatus === "queued" ? "info" : "progress",
      raw: normalizedStatus,
    };
  }
  if (ci.conclusion?.toLowerCase() === "success") {
    return { label: "PASS", tone: "success", raw: "success" };
  }
  if (ci.conclusion?.toLowerCase() === "failure") {
    return { label: "FAILED", tone: "danger", raw: "failure" };
  }
  return {
    label: (ci.conclusion ?? "UNKNOWN").toUpperCase(),
    tone: "warning",
    raw: ci.conclusion ?? "unknown",
  };
}

export function ciJobSummary(ci: CiSnapshot | null): {
  completed: number;
  successful: number;
  total: number;
} {
  if (!ci) {
    return { completed: 0, successful: 0, total: 0 };
  }
  return {
    completed: ci.jobs.filter((job) => job.status.toLowerCase() === "completed").length,
    successful: ci.jobs.filter(
      (job) =>
        job.status.toLowerCase() === "completed" && job.conclusion?.toLowerCase() === "success",
    ).length,
    total: ci.jobs.length,
  };
}

export function formatNumber(value: number, fractionDigits = 0): string {
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(value);
}

export function formatTimestamp(value: string): string {
  return value.replace("T", " ").replace("Z", " UTC");
}

export function shortCommit(commit: string): string {
  return commit.slice(0, 7);
}

export function fileLabel(path: string): string {
  const parts = path.replaceAll("\\", "/").split("/");
  return parts[parts.length - 1] ?? path;
}
