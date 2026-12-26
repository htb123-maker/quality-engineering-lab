import { ExternalLink } from "lucide-react";
import type { ReactNode } from "react";

interface EvidenceLinkProps {
  href?: string | null;
  children: ReactNode;
  compact?: boolean;
}

export function EvidenceLink({ href, children, compact = false }: EvidenceLinkProps) {
  if (!href) {
    return <span className="evidence-link muted">{children}</span>;
  }
  return (
    <a
      className={compact ? "evidence-link compact" : "evidence-link"}
      href={href}
      target="_blank"
      rel="noreferrer"
    >
      <span>{children}</span>
      <ExternalLink size={compact ? 12 : 14} aria-hidden="true" />
    </a>
  );
}
