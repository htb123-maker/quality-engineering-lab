export type EvidenceStatus =
  | "PASS"
  | "FAILED"
  | "PARTIAL"
  | "BLOCKED"
  | "NOT RUN"
  | "IN PROGRESS";

export interface ProjectLink {
  label: string;
  path: string;
  url: string;
}

export interface ProjectSnapshot {
  name: string;
  summary: string;
  repository_url: string;
  commit: string;
  branch: string;
  repository_url_at_commit: string;
  links: ProjectLink[];
}

export interface SuiteSnapshot {
  id: string;
  label: string;
  path: string;
  collected: number;
  description: string;
  source_url: string;
  evidence_path: string;
  evidence_url: string;
}

export interface GoldenTaskSetSnapshot {
  id: string;
  label: string;
  count: number;
  path: string;
  description: string;
  source_url: string;
  evidence_path: string;
  evidence_url: string;
}

export interface GoldenTasksSnapshot {
  total: number;
  sets: GoldenTaskSetSnapshot[];
}

export interface SoakMetricRow {
  label: string;
  value: string;
}

export interface SoakSnapshot {
  duration_seconds: number;
  requests: number;
  throughput_rps: number;
  p95_ms: number;
  p99_ms: number;
  error_rate_percent: number;
  metrics: SoakMetricRow[];
  source_path: string;
  source_url: string;
}

export interface PerformanceStageSnapshot {
  id: string;
  label: string;
  profile_path: string;
  profile_url: string;
}

export interface PerformanceReportSnapshot {
  label: string;
  path: string;
  url: string;
}

export interface PerformanceSnapshot {
  soak: SoakSnapshot;
  stages: PerformanceStageSnapshot[];
  reports: PerformanceReportSnapshot[];
}

export interface CiJobSnapshot {
  id: number | null;
  name: string;
  status: string;
  conclusion: string | null;
  url: string | null;
}

export interface CiSnapshot {
  provider: "github_actions";
  run_id: number;
  status: string;
  conclusion: string | null;
  commit: string;
  url: string;
  created_at: string;
  jobs: CiJobSnapshot[];
}

export interface CommunityAppTargetSnapshot {
  id: string;
  name: string;
  tagline: string;
  repository_url: string;
  release_version: string;
  release_tag: string;
  release_url: string;
  asset_name: string;
  asset_url: string;
  asset_sha256: string;
  license: string;
  platform: string;
  package: string;
  scope: string;
}

export interface CommunityAppExecutionSnapshot {
  workflow: string;
  run_id: string | null;
  commit: string | null;
  required: boolean;
}

export interface CommunityAppCaseSnapshot {
  id: string;
  title: string;
  detail: string;
  status: "PASS" | "FAILED" | "NOT RUN";
}

export interface CommunityAppScreenshotSnapshot {
  path: string;
  url: string;
  caption: string;
  case_id: string;
}

export interface CommunityAppSnapshot {
  status: EvidenceStatus;
  generated_at: string;
  target: CommunityAppTargetSnapshot;
  execution: CommunityAppExecutionSnapshot;
  device: Record<string, string | null>;
  cases: CommunityAppCaseSnapshot[];
  screenshots: CommunityAppScreenshotSnapshot[];
  boundaries: string[];
}

export interface LimitationSnapshot {
  id: string;
  status: EvidenceStatus;
  title: string;
  detail: string;
  source_path: string;
  source_url: string;
}

export interface EvidenceSnapshot {
  schema_version: 1;
  generated_at: string;
  project: ProjectSnapshot;
  test_total: number;
  suites: SuiteSnapshot[];
  golden_tasks: GoldenTasksSnapshot;
  performance: PerformanceSnapshot;
  ci: CiSnapshot | null;
  community_app?: CommunityAppSnapshot | null;
  limitations: LimitationSnapshot[];
}
