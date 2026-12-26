import {
  CircleCheckBig,
  FlaskConical,
  Gauge,
  ListChecks,
  ShieldAlert,
  Timer,
} from "lucide-react";
import { ArchitectureFlow } from "../components/ArchitectureFlow";
import { EvidenceLink } from "../components/EvidenceLink";
import { MetricTile } from "../components/MetricTile";
import { StatusBadge } from "../components/StatusBadge";
import {
  ciJobSummary,
  formatNumber,
  formatTimestamp,
  shortCommit,
  statusFromCiJob,
  statusFromCiRun,
  statusFromLimitation,
} from "../lib/evidence";
import type { EvidenceSnapshot } from "../types";

interface OverviewViewProps {
  evidence: EvidenceSnapshot;
}

export function OverviewView({ evidence }: OverviewViewProps) {
  const { project, performance, ci, suites, golden_tasks: goldenTasks } = evidence;
  const soak = performance.soak;
  const ciSummary = ciJobSummary(ci);
  const maxSuite = Math.max(...suites.map((suite) => suite.collected), 1);

  return (
    <div className="view-stack">
      <header className="page-header">
        <div className="page-header-copy">
          <p className="eyebrow">WEEK 39 · STATIC EVIDENCE</p>
          <h1>{project.name}</h1>
          <p className="lead">{project.summary}</p>
          <div className="header-links">
            {project.links.map((link) => (
              <EvidenceLink compact href={link.url} key={link.path}>
                {link.label}
              </EvidenceLink>
            ))}
          </div>
        </div>
        <div className="snapshot-block" aria-label="证据快照信息">
          <div className="snapshot-row">
            <span>Pipeline</span>
            <StatusBadge size="md" status={statusFromCiRun(ci)} />
          </div>
          <div className="snapshot-row">
            <span>Commit</span>
            <code>{shortCommit(project.commit)}</code>
          </div>
          <div className="snapshot-row">
            <span>Branch</span>
            <code>{project.branch}</code>
          </div>
          <div className="snapshot-row">
            <span>Generated</span>
            <time dateTime={evidence.generated_at}>{formatTimestamp(evidence.generated_at)}</time>
          </div>
        </div>
      </header>

      <section className="metric-grid" aria-label="核心证据">
        <MetricTile
          accent="teal"
          detail={`${suites.length} 个测试层`}
          icon={ListChecks}
          label="pytest 收集用例"
          value={formatNumber(evidence.test_total)}
        />
        <MetricTile
          accent="blue"
          detail={`${goldenTasks.sets.length} 组固定评测集`}
          icon={FlaskConical}
          label="Golden Tasks"
          value={formatNumber(goldenTasks.total)}
        />
        <MetricTile
          accent="amber"
          detail={`${soak.duration_seconds} 秒 · ${soak.error_rate_percent}% 错误率`}
          icon={Gauge}
          label="Soak 请求"
          value={formatNumber(soak.requests)}
        />
        <MetricTile
          accent="teal"
          detail={`P95 / P99 · ${soak.throughput_rps} req/s`}
          icon={Timer}
          label="Soak 延迟"
          value={`${soak.p95_ms} / ${soak.p99_ms} ms`}
        />
      </section>

      <section className="content-band">
        <div className="section-heading">
          <div>
            <p className="eyebrow">ARCHITECTURE</p>
            <h2>执行到展示的证据链路</h2>
          </div>
          <EvidenceLink href={project.repository_url_at_commit}>查看源码提交</EvidenceLink>
        </div>
        <ArchitectureFlow />
      </section>

      <div className="overview-grid">
        <section className="content-band flush">
          <div className="section-heading">
            <div>
              <p className="eyebrow">TEST INVENTORY</p>
              <h2>测试层分布</h2>
            </div>
            <span className="section-meta">{formatNumber(evidence.test_total)} collected</span>
          </div>
          <div className="suite-bars">
            {suites.map((suite) => (
              <div className="suite-bar-row" key={suite.id}>
                <div className="suite-bar-label">
                  <strong>{suite.label}</strong>
                  <span>{suite.path}</span>
                </div>
                <div className="suite-bar-track" aria-hidden="true">
                  <div
                    className="suite-bar-fill"
                    style={{ width: `${Math.max(4, (suite.collected / maxSuite) * 100)}%` }}
                  />
                </div>
                <span className="suite-count">{suite.collected}</span>
              </div>
            ))}
          </div>
        </section>

        <div className="overview-side">
          <section className="content-band flush">
            <div className="section-heading">
              <div>
                <p className="eyebrow">LATEST CI</p>
                <h2>Quality Pipeline</h2>
              </div>
              {ci ? <EvidenceLink href={ci.url}>Run #{ci.run_id}</EvidenceLink> : null}
            </div>
            {ci ? (
              <>
                <div className="ci-brief">
                  <div>
                    <span>Jobs</span>
                    <strong>
                      {ciSummary.successful} / {ciSummary.total}
                    </strong>
                  </div>
                  <div>
                    <span>Commit</span>
                    <strong>{shortCommit(ci.commit)}</strong>
                  </div>
                  <div>
                    <span>Captured</span>
                    <strong>{formatTimestamp(ci.created_at)}</strong>
                  </div>
                </div>
                <div className="compact-list">
                  {ci.jobs.slice(0, 5).map((job) => (
                    <div className="compact-row" key={`${job.id ?? job.name}-${job.name}`}>
                      <span>{job.name}</span>
                      <StatusBadge status={statusFromCiJob(job.status, job.conclusion)} />
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <div className="empty-state compact">
                <CircleCheckBig size={18} aria-hidden="true" />
                <span>当前构建未绑定 Quality Pipeline 快照。</span>
              </div>
            )}
          </section>

          <section className="content-band flush">
            <div className="section-heading">
              <div>
                <p className="eyebrow">BOUNDARIES</p>
                <h2>证据边界</h2>
              </div>
              <ShieldAlert size={18} aria-hidden="true" />
            </div>
            <div className="compact-list">
              {evidence.limitations.slice(0, 4).map((limitation) => (
                <div className="limitation-compact" key={limitation.id}>
                  <div className="limitation-compact-head">
                    <strong>{limitation.title}</strong>
                    <StatusBadge status={statusFromLimitation(limitation.status)} />
                  </div>
                  <p>{limitation.detail}</p>
                </div>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
