import { FlaskConical, ShieldAlert, ShieldCheck, SquareStack } from "lucide-react";
import { EvidenceLink } from "../components/EvidenceLink";
import { MetricTile } from "../components/MetricTile";
import { StatusBadge } from "../components/StatusBadge";
import { formatNumber, statusFromLimitation } from "../lib/evidence";
import type { EvidenceSnapshot } from "../types";

interface AgentViewProps {
  evidence: EvidenceSnapshot;
}

const SEGMENT_TONES = ["segment-teal", "segment-blue", "segment-amber"];

export function AgentView({ evidence }: AgentViewProps) {
  const golden = evidence.golden_tasks;
  const baseline =
    golden.sets.find((taskSet) => taskSet.id === "week32-baseline")?.count ?? 0;
  const extended = golden.total - baseline;

  return (
    <div className="view-stack">
      <header className="page-header compact-header">
        <div className="page-header-copy">
          <p className="eyebrow">AGENT EVALUATION &amp; BOUNDARIES</p>
          <h1>Agent 与证据边界</h1>
          <p className="lead">
            Golden Tasks 按实际 JSONL 行数计数；固定集准确率与通用模型能力分开表达。
          </p>
        </div>
      </header>

      <section className="metric-grid" aria-label="Golden Tasks 规模">
        <MetricTile
          accent="blue"
          detail="全部已落库任务"
          icon={SquareStack}
          label="Golden Tasks"
          value={formatNumber(golden.total)}
        />
        <MetricTile
          accent="teal"
          detail="Week 32 确定性分诊"
          icon={ShieldCheck}
          label="Baseline"
          value={formatNumber(baseline)}
        />
        <MetricTile
          accent="amber"
          detail="Week 38 / 39 受控 Provider"
          icon={FlaskConical}
          label="Extended"
          value={formatNumber(extended)}
        />
        <MetricTile
          accent="red"
          detail="BLOCKED / PARTIAL / NOT RUN"
          icon={ShieldAlert}
          label="Boundaries"
          value={formatNumber(evidence.limitations.length)}
        />
      </section>

      <section className="content-band">
        <div className="section-heading">
          <div>
            <p className="eyebrow">DISTRIBUTION</p>
            <h2>评测集构成</h2>
          </div>
          <span className="section-meta">{golden.total} tasks</span>
        </div>
        <div className="stacked-bar" aria-label={`${golden.total} 条 Golden Tasks 构成`}>
          {golden.sets.map((taskSet, index) => (
            <div
              className={`stacked-segment ${SEGMENT_TONES[index % SEGMENT_TONES.length]}`}
              key={taskSet.id}
              style={{ width: `${(taskSet.count / golden.total) * 100}%` }}
              title={`${taskSet.label}: ${taskSet.count}`}
            />
          ))}
        </div>
        <div className="task-set-list">
          {golden.sets.map((taskSet, index) => (
            <article className="task-set-row" key={taskSet.id}>
              <div className="task-set-count">
                <span className={`legend-dot ${SEGMENT_TONES[index % SEGMENT_TONES.length]}`} />
                <strong>{taskSet.count}</strong>
              </div>
              <div className="task-set-copy">
                <h3>{taskSet.label}</h3>
                <p>{taskSet.description}</p>
                <code>{taskSet.path}</code>
              </div>
              <div className="task-set-links">
                <EvidenceLink compact href={taskSet.source_url}>
                  任务文件
                </EvidenceLink>
                <EvidenceLink compact href={taskSet.evidence_url}>
                  报告
                </EvidenceLink>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="content-band">
        <div className="section-heading">
          <div>
            <p className="eyebrow">EVIDENCE BOUNDARIES</p>
            <h2>能力边界与未完成项</h2>
          </div>
          <span className="section-meta">{evidence.limitations.length} items</span>
        </div>
        <div className="limitation-grid">
          {evidence.limitations.map((limitation) => (
            <article className="limitation-item" key={limitation.id}>
              <div className="limitation-head">
                <StatusBadge size="md" status={statusFromLimitation(limitation.status)} />
                <EvidenceLink compact href={limitation.source_url}>
                  {limitation.source_path}
                </EvidenceLink>
              </div>
              <h3>{limitation.title}</h3>
              <p>{limitation.detail}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
