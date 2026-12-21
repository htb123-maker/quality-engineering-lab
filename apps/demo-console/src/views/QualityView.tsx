import { CircleCheckBig, ListChecks, Workflow } from "lucide-react";
import { EvidenceLink } from "../components/EvidenceLink";
import { StatusBadge } from "../components/StatusBadge";
import {
  ciJobSummary,
  fileLabel,
  formatNumber,
  formatTimestamp,
  shortCommit,
  statusFromCiJob,
  statusFromCiRun,
} from "../lib/evidence";
import type { EvidenceSnapshot } from "../types";

interface QualityViewProps {
  evidence: EvidenceSnapshot;
}

export function QualityView({ evidence }: QualityViewProps) {
  const { ci, suites } = evidence;
  const summary = ciJobSummary(ci);
  return (
    <div className="view-stack">
      <header className="page-header compact-header">
        <div className="page-header-copy">
          <p className="eyebrow">QUALITY &amp; CI</p>
          <h1>测试与 CI 证据</h1>
          <p className="lead">
            测试收集数量来自实际测试目录，job 状态来自 GitHub Actions run 快照。
          </p>
        </div>
        <div className="summary-strip">
          <div>
            <ListChecks size={17} aria-hidden="true" />
            <span>Collected</span>
            <strong>{formatNumber(evidence.test_total)}</strong>
          </div>
          <div>
            <Workflow size={17} aria-hidden="true" />
            <span>Suites</span>
            <strong>{suites.length}</strong>
          </div>
          <div>
            <CircleCheckBig size={17} aria-hidden="true" />
            <span>CI jobs</span>
            <strong>
              {summary.successful} / {summary.total}
            </strong>
          </div>
        </div>
      </header>

      <section className="content-band">
        <div className="section-heading">
          <div>
            <p className="eyebrow">INVENTORY</p>
            <h2>测试层清单</h2>
          </div>
          <span className="section-meta">pytest collect-only</span>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>测试层</th>
                <th className="numeric">收集用例</th>
                <th>覆盖范围</th>
                <th>源码与证据</th>
              </tr>
            </thead>
            <tbody>
              {suites.map((suite) => (
                <tr key={suite.id}>
                  <td>
                    <strong>{suite.label}</strong>
                    <code>{suite.path}</code>
                  </td>
                  <td className="numeric">
                    <strong>{formatNumber(suite.collected)}</strong>
                  </td>
                  <td>{suite.description}</td>
                  <td>
                    <div className="cell-links">
                      <EvidenceLink compact href={suite.source_url}>
                        源码
                      </EvidenceLink>
                      <EvidenceLink compact href={suite.evidence_url}>
                        {fileLabel(suite.evidence_path)}
                      </EvidenceLink>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="content-band">
        <div className="section-heading">
          <div>
            <p className="eyebrow">GITHUB ACTIONS</p>
            <h2>Quality Pipeline Job</h2>
          </div>
          {ci ? (
            <div className="heading-actions">
              <StatusBadge size="md" status={statusFromCiRun(ci)} />
              <EvidenceLink href={ci.url}>Run #{ci.run_id}</EvidenceLink>
            </div>
          ) : null}
        </div>
        {ci ? (
          <>
            <div className="run-provenance">
              <span>
                Commit <code>{shortCommit(ci.commit)}</code>
              </span>
              <span>
                Captured <time dateTime={ci.created_at}>{formatTimestamp(ci.created_at)}</time>
              </span>
              <span>
                Jobs {summary.successful} successful / {summary.completed} completed /{" "}
                {summary.total} total
              </span>
            </div>
            <div className="job-list">
              {ci.jobs.map((job) => (
                <div className="job-row" key={`${job.id ?? job.name}-${job.name}`}>
                  <div className="job-main">
                    <strong>{job.name}</strong>
                    <span>
                      {job.status}
                      {job.conclusion ? ` / ${job.conclusion}` : ""}
                    </span>
                  </div>
                  <div className="job-actions">
                    <StatusBadge status={statusFromCiJob(job.status, job.conclusion)} />
                    <EvidenceLink compact href={job.url}>
                      Job
                    </EvidenceLink>
                  </div>
                </div>
              ))}
            </div>
          </>
        ) : (
          <div className="empty-state">
            <CircleCheckBig size={20} aria-hidden="true" />
            <div>
              <strong>当前构建未绑定 CI 快照</strong>
              <p>
                页面保留明确未运行状态，不合成 job。
                <EvidenceLink
                  compact
                  href={`${evidence.project.repository_url}/actions`}
                >
                  GitHub Actions
                </EvidenceLink>
              </p>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
