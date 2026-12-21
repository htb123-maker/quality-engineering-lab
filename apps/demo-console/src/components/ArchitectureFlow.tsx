import { ArrowRight, FileJson2, Files, FlaskConical, MonitorSmartphone } from "lucide-react";

const LAYERS = [
  {
    title: "执行层",
    detail: "pytest · Appium · Locust · Agent Eval",
    icon: FlaskConical,
  },
  {
    title: "证据层",
    detail: "reports · docs · Actions artifacts",
    icon: Files,
  },
  {
    title: "证据导出",
    detail: "scripts/export_demo_evidence.py",
    icon: FileJson2,
  },
  {
    title: "展示层",
    detail: "React / Vite · GitHub Pages",
    icon: MonitorSmartphone,
  },
] as const;

export function ArchitectureFlow() {
  return (
    <ol className="architecture-flow" aria-label="执行层到 GitHub Pages 的证据链路">
      {LAYERS.map((layer, index) => {
        const Icon = layer.icon;
        return (
          <li className="architecture-node" key={layer.title}>
            <div className="architecture-node-icon">
              <Icon size={18} aria-hidden="true" />
            </div>
            <div>
              <strong>{layer.title}</strong>
              <span>{layer.detail}</span>
            </div>
            {index < LAYERS.length - 1 ? (
              <ArrowRight className="architecture-arrow" size={18} aria-hidden="true" />
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}
