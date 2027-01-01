import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  LayoutDashboard,
  ListChecks,
  LoaderCircle,
  RefreshCw,
  ScanSearch,
  ShieldCheck,
  Smartphone,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { EvidenceLink } from "./components/EvidenceLink";
import { StatusBadge } from "./components/StatusBadge";
import {
  formatTimestamp,
  shortCommit,
  statusFromCiRun,
} from "./lib/evidence";
import type { EvidenceSnapshot } from "./types";
import { AgentView } from "./views/AgentView";
import { CommunityAppView } from "./views/CommunityAppView";
import { OverviewView } from "./views/OverviewView";
import { PerformanceView } from "./views/PerformanceView";
import { QualityView } from "./views/QualityView";

type ViewId = "overview" | "community" | "quality" | "performance" | "agent";
type LoadState =
  | { kind: "loading" }
  | { kind: "ready"; evidence: EvidenceSnapshot }
  | { kind: "error"; message: string };

interface NavItem {
  id: ViewId;
  label: string;
  icon: LucideIcon;
}

const NAV_ITEMS: NavItem[] = [
  { id: "overview", label: "总览", icon: LayoutDashboard },
  { id: "community", label: "真实 App 验收", icon: Smartphone },
  { id: "quality", label: "测试与 CI", icon: ListChecks },
  { id: "performance", label: "性能与响应", icon: Activity },
  { id: "agent", label: "Agent 与边界", icon: ShieldCheck },
];

function viewFromHash(): ViewId {
  const candidate = window.location.hash.replace(/^#\/?/, "");
  return NAV_ITEMS.some((item) => item.id === candidate)
    ? (candidate as ViewId)
    : "overview";
}

export default function App() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [view, setView] = useState<ViewId>(viewFromHash);

  const loadEvidence = useCallback(async () => {
    setState({ kind: "loading" });
    try {
      const dataUrl = `${import.meta.env.BASE_URL}data/evidence.json`;
      const response = await fetch(dataUrl, { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const payload = (await response.json()) as EvidenceSnapshot;
      if (payload.schema_version !== 1) {
        throw new Error(`Unsupported schema version: ${String(payload.schema_version)}`);
      }
      setState({ kind: "ready", evidence: payload });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown error";
      setState({ kind: "error", message });
    }
  }, []);

  useEffect(() => {
    void loadEvidence();
  }, [loadEvidence]);

  useEffect(() => {
    const onHashChange = () => setView(viewFromHash());
    window.addEventListener("hashchange", onHashChange);
    if (!window.location.hash) {
      window.history.replaceState(null, "", "#/overview");
    }
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  useEffect(() => {
    const active = NAV_ITEMS.find((item) => item.id === view) ?? NAV_ITEMS[0];
    document.title = `${active.label} | Quality Engineering Lab`;
  }, [view]);

  const navigate = (id: ViewId) => {
    setView(id);
    window.location.hash = `#/${id}`;
  };

  const evidence = state.kind === "ready" ? state.evidence : null;

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header-inner">
          <div className="brand">
            <div className="brand-mark" aria-hidden="true">
              <ScanSearch size={21} strokeWidth={2.1} />
            </div>
            <div>
              <span className="brand-name">Quality Engineering Lab</span>
              <span className="brand-sub">Evidence Console</span>
            </div>
          </div>
          {evidence ? (
            <div className="header-status">
              <StatusBadge status={statusFromCiRun(evidence.ci)} />
              <span className="header-commit">
                <code>{shortCommit(evidence.project.commit)}</code>
                <span>{evidence.project.branch}</span>
              </span>
            </div>
          ) : null}
        </div>
      </header>

      <nav className="view-nav" aria-label="演示视图">
        <div className="view-nav-inner">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = item.id === view;
            return (
              <button
                aria-current={active ? "page" : undefined}
                className={active ? "view-tab active" : "view-tab"}
                key={item.id}
                onClick={() => navigate(item.id)}
                type="button"
              >
                <Icon size={16} aria-hidden="true" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>
      </nav>

      <main className="app-main" id="main-content">
        {state.kind === "loading" ? (
          <div className="state-panel" role="status">
            <LoaderCircle className="spin" size={24} aria-hidden="true" />
            <div>
              <strong>正在加载证据快照</strong>
              <p>data/evidence.json</p>
            </div>
          </div>
        ) : null}

        {state.kind === "error" ? (
          <div className="state-panel error-panel" role="alert">
            <RefreshCw size={22} aria-hidden="true" />
            <div>
              <strong>证据快照加载失败</strong>
              <p>{state.message}</p>
              <button className="secondary-button" onClick={() => void loadEvidence()} type="button">
                <RefreshCw size={14} aria-hidden="true" />
                <span>重新加载</span>
              </button>
            </div>
          </div>
        ) : null}

        {evidence && view === "overview" ? <OverviewView evidence={evidence} /> : null}
        {evidence && view === "community" ? <CommunityAppView evidence={evidence} /> : null}
        {evidence && view === "quality" ? <QualityView evidence={evidence} /> : null}
        {evidence && view === "performance" ? <PerformanceView evidence={evidence} /> : null}
        {evidence && view === "agent" ? <AgentView evidence={evidence} /> : null}
      </main>

      <footer className="app-footer">
        <div className="app-footer-inner">
          {evidence ? (
            <>
              <span>
                schema v{evidence.schema_version} · 只读静态快照 ·{" "}
                {formatTimestamp(evidence.generated_at)}
              </span>
              <span className="footer-right">
                <code>{shortCommit(evidence.project.commit)}</code>
                <EvidenceLink compact href={evidence.project.repository_url}>
                  Repository
                </EvidenceLink>
              </span>
            </>
          ) : (
            <span>Quality Engineering Lab</span>
          )}
        </div>
      </footer>
    </div>
  );
}
