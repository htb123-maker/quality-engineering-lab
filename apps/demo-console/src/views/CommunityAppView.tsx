import {
  Camera,
  CircleCheckBig,
  GitBranch,
  PackageCheck,
  Smartphone,
} from "lucide-react";
import { EvidenceLink } from "../components/EvidenceLink";
import { StatusBadge } from "../components/StatusBadge";
import {
  formatTimestamp,
  shortCommit,
  statusFromLimitation,
} from "../lib/evidence";
import type { EvidenceSnapshot } from "../types";

interface CommunityAppViewProps {
  evidence: EvidenceSnapshot;
}

export function CommunityAppView({ evidence }: CommunityAppViewProps) {
  const communityApp = evidence.community_app;

  if (!communityApp) {
    return (
      <div className="view-stack">
        <header className="page-header compact-header">
          <div className="page-header-copy">
            <p className="eyebrow">RELEASED APP ACCEPTANCE</p>
            <h1>真实发布 App 验收</h1>
            <p className="lead">
              当前快照还没有绑定社区发布版本的执行工件。
            </p>
          </div>
        </header>
        <div className="empty-state">
          <Smartphone size={22} aria-hidden="true" />
          <div>
            <strong>等待真实 App 工件</strong>
            <p>只有运行过发布包、业务流程和截图采集后，页面才会展示结果。</p>
          </div>
        </div>
      </div>
    );
  }

  const { target, device, cases, screenshots } = communityApp;
  const passedCases = cases.filter((item) => item.status === "PASS").length;

  return (
    <div className="view-stack">
      <header className="page-header compact-header">
        <div className="page-header-copy">
          <p className="eyebrow">RELEASED APP ACCEPTANCE</p>
          <h1>{target.name} 真实发布版本验收</h1>
          <p className="lead">{target.tagline}</p>
          <div className="header-links">
            <EvidenceLink compact href={target.repository_url}>
              上游开源仓库
            </EvidenceLink>
            <EvidenceLink compact href={target.release_url}>
              Release {target.release_tag}
            </EvidenceLink>
            <EvidenceLink compact href={target.asset_url}>
              {target.asset_name}
            </EvidenceLink>
          </div>
        </div>
        <div className="community-status">
          <StatusBadge
            size="md"
            status={statusFromLimitation(communityApp.status)}
          />
          <span>
            <time dateTime={communityApp.generated_at}>
              {formatTimestamp(communityApp.generated_at)}
            </time>
          </span>
        </div>
      </header>

      <section className="summary-strip community-summary" aria-label="真实 App 验收摘要">
        <div>
          <PackageCheck size={17} aria-hidden="true" />
          <span>Release</span>
          <strong>{target.release_version}</strong>
        </div>
        <div>
          <CircleCheckBig size={17} aria-hidden="true" />
          <span>业务检查</span>
          <strong>
            {passedCases} / {cases.length}
          </strong>
        </div>
        <div>
          <Camera size={17} aria-hidden="true" />
          <span>截图</span>
          <strong>{screenshots.length}</strong>
        </div>
        <div>
          <Smartphone size={17} aria-hidden="true" />
          <span>Android</span>
          <strong>{device.android_version ?? "unknown"}</strong>
        </div>
      </section>

      <section className="content-band">
        <div className="section-heading">
          <div>
            <p className="eyebrow">TARGET PROVENANCE</p>
            <h2>发布物与设备上下文</h2>
          </div>
          <span className="section-meta">black-box release acceptance</span>
        </div>
        <div className="community-provenance">
          <div>
            <span>开源许可证</span>
            <strong>{target.license}</strong>
          </div>
          <div>
            <span>安装包</span>
            <strong>{target.asset_name}</strong>
            <code title={target.asset_sha256}>
              sha256 {target.asset_sha256.slice(0, 12)}…
            </code>
          </div>
          <div>
            <span>设备 / 系统</span>
            <strong>{device.model ?? "Android emulator"}</strong>
            <code>
              Android {device.android_version ?? "?"} · SDK {device.sdk ?? "?"} ·{" "}
              {device.display ?? "unknown display"}
            </code>
          </div>
          <div>
            <span>执行来源</span>
            <strong>{communityApp.execution.workflow}</strong>
            {communityApp.execution.run_id ? (
              <code>run {communityApp.execution.run_id}</code>
            ) : null}
            {communityApp.execution.commit ? (
              <code>
                <GitBranch size={12} aria-hidden="true" />{" "}
                {shortCommit(communityApp.execution.commit)}
              </code>
            ) : null}
          </div>
        </div>
        <p className="community-scope">{target.scope}</p>
      </section>

      <section className="content-band">
        <div className="section-heading">
          <div>
            <p className="eyebrow">BUSINESS JOURNEYS</p>
            <h2>真实业务检查点</h2>
          </div>
          <StatusBadge size="md" status={statusFromLimitation(communityApp.status)} />
        </div>
        <div className="community-case-list">
          {cases.map((item) => (
            <div className="community-case-row" key={item.id}>
              <div className="community-case-index">
                <code>{item.id}</code>
                <StatusBadge status={statusFromLimitation(item.status)} />
              </div>
              <div>
                <strong>{item.title}</strong>
                <p>{item.detail}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="content-band">
        <div className="section-heading">
          <div>
            <p className="eyebrow">SCREENSHOT EVIDENCE</p>
            <h2>真实运行截图</h2>
          </div>
          <span className="section-meta">
            来自发布 APK · 不提交到 Git
          </span>
        </div>
        <div className="screenshot-grid">
          {screenshots.map((screenshot) => (
            <figure className="screenshot-card" key={screenshot.path}>
              <a href={screenshot.url} rel="noreferrer" target="_blank">
                <img
                  alt={screenshot.caption}
                  loading="lazy"
                  src={screenshot.url}
                />
              </a>
              <figcaption>
                <code>{screenshot.case_id}</code>
                <span>{screenshot.caption}</span>
              </figcaption>
            </figure>
          ))}
        </div>
      </section>

      <section className="content-band boundary-band community-boundaries">
        <div>
          <p className="eyebrow">HONEST BOUNDARY</p>
          <h2>结论边界</h2>
          {communityApp.boundaries.map((boundary) => (
            <p key={boundary}>{boundary}</p>
          ))}
        </div>
      </section>
    </div>
  );
}
