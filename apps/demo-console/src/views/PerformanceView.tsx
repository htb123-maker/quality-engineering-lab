import { Activity, CircleAlert, Clock3, Gauge } from "lucide-react";
import { EvidenceLink } from "../components/EvidenceLink";
import { LatencyBars } from "../components/LatencyBars";
import { MetricTile } from "../components/MetricTile";
import { StatusBadge } from "../components/StatusBadge";
import {
  fileLabel,
  formatNumber,
  statusFromLimitation,
} from "../lib/evidence";
import type { EvidenceSnapshot } from "../types";

interface PerformanceViewProps {
  evidence: EvidenceSnapshot;
}

export function PerformanceView({ evidence }: PerformanceViewProps) {
  const { performance } = evidence;
  const { soak } = performance;
  const boundary = evidence.limitations.find(
    (limitation) => limitation.id === "production-capacity",
  );

  return (
    <div className="view-stack">
      <header className="page-header compact-header">
        <div className="page-header-copy">
          <p className="eyebrow">PERFORMANCE &amp; RESPONSE</p>
          <h1>性能与响应</h1>
          <p className="lead">
            Week 29 在隔离 Compose 环境中完成 600 秒 Soak，指标直接从性能报告解析。
          </p>
          <div className="header-links">
            <EvidenceLink compact href={soak.source_url}>
              {soak.source_path}
            </EvidenceLink>
          </div>
        </div>
      </header>

      <section className="metric-grid" aria-label="Soak 关键指标">
        <MetricTile
          accent="teal"
          detail="持续执行时间"
          icon={Clock3}
          label="Soak Duration"
          value={`${soak.duration_seconds}s`}
        />
        <MetricTile
          accent="blue"
          detail="完整请求数"
          icon={Activity}
          label="Requests"
          value={formatNumber(soak.requests)}
        />
        <MetricTile
          accent="teal"
          detail="平均吞吐"
          icon={Gauge}
          label="Throughput"
          value={`${soak.throughput_rps} req/s`}
        />
        <MetricTile
          accent={soak.error_rate_percent === 0 ? "teal" : "red"}
          detail="失败率"
          icon={CircleAlert}
          label="Error Rate"
          value={`${soak.error_rate_percent}%`}
        />
      </section>

      <div className="performance-grid">
        <section className="content-band flush">
          <div className="section-heading">
            <div>
              <p className="eyebrow">LATENCY</p>
              <h2>P95 / P99 延迟</h2>
            </div>
            <span className="section-meta">milliseconds</span>
          </div>
          <LatencyBars p95={soak.p95_ms} p99={soak.p99_ms} />
          <div className="metric-table">
            {soak.metrics.map((metric) => (
              <div className="metric-row" key={metric.label}>
                <span>{metric.label}</span>
                <strong>{metric.value}</strong>
              </div>
            ))}
          </div>
        </section>

        <div className="overview-side">
          <section className="content-band flush">
            <div className="section-heading">
              <div>
                <p className="eyebrow">LOAD MODEL</p>
                <h2>负载阶段</h2>
              </div>
            </div>
            <div className="stage-list">
              {performance.stages.map((stage) => (
                <div
                  className={stage.id === "soak" ? "stage-row active" : "stage-row"}
                  key={stage.id}
                >
                  <div>
                    <span className="stage-index">
                      {String(performance.stages.indexOf(stage) + 1).padStart(2, "0")}
                    </span>
                    <strong>{stage.label}</strong>
                  </div>
                  <EvidenceLink compact href={stage.profile_url}>
                    {fileLabel(stage.profile_path)}
                  </EvidenceLink>
                </div>
              ))}
            </div>
          </section>

          <section className="content-band flush">
            <div className="section-heading">
              <div>
                <p className="eyebrow">REPORTS</p>
                <h2>性能证据</h2>
              </div>
            </div>
            <div className="link-list">
              {performance.reports.map((report) => (
                <EvidenceLink href={report.url} key={report.path}>
                  {report.label}
                </EvidenceLink>
              ))}
            </div>
          </section>
        </div>
      </div>

      {boundary ? (
        <section className="boundary-banner" aria-label="性能结论边界">
          <StatusBadge size="md" status={statusFromLimitation(boundary.status)} />
          <div>
            <strong>{boundary.title}</strong>
            <p>{boundary.detail}</p>
          </div>
          <EvidenceLink compact href={boundary.source_url}>
            {boundary.source_path}
          </EvidenceLink>
        </section>
      ) : null}
    </div>
  );
}
