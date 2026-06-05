export type Role = "student" | "instructor" | "admin";

export type Mode = "executive" | "expert";

export type NodeKind =
  | "host"
  | "service_account"
  | "credential"
  | "share"
  | "database"
  | "repository"
  | "ci_job"
  | "crown_jewel"
  | "control";

export interface AttackNode {
  id: string;
  label: string;
  kind: NodeKind;
  subnet?: string;
  tier?: string;
  risk: number;
  status: "healthy" | "exposed" | "compromised" | "mitigated";
}

export interface AttackEdge {
  id: string;
  source: string;
  target: string;
  type: string;
  pathId: "P-A" | "P-B" | "P-C";
  likelihood: number;
  impact: number;
  exposureFactor: number;
  detectabilityModifier: number;
  mitre: string[];
  telemetryCoverage: number;
  rootCause: string;
  controlIds: string[];
  decoy?: boolean;
}

export interface TelemetryEvent {
  eventId: string;
  timestamp: string;
  host: string;
  service: string;
  action: string;
  result: "success" | "denied" | "noise";
  attackPathId?: string;
  mitre: string[];
  evidenceRef: string;
  message: string;
}

export interface Control {
  id: string;
  name: string;
  costUsd: number;
  type: "removes_path" | "detection_only";
  removesEdges: string[];
  detectionGain: number;
  summary: string;
}

export interface CrownJewel {
  id: string;
  name: string;
  businessImpact: number;
  reachablePaths: string[];
  shield: number;
  owner: string;
}

export interface TeamScore {
  team: string;
  score: number;
  validatedEdges: number;
  mitreCoverage: number;
  latest: string;
}

export interface ValidationCheck {
  id: string;
  label: string;
  status: "pass" | "warn" | "fail";
  detail: string;
}

export interface ApexSnapshot {
  generatedAt: string;
  range: {
    health: "green" | "amber" | "red";
    variant: string;
    profile: string;
    labTimer: string;
  };
  nodes: AttackNode[];
  edges: AttackEdge[];
  telemetry: TelemetryEvent[];
  controls: Control[];
  crownJewels: CrownJewel[];
  teams: TeamScore[];
  validation: ValidationCheck[];
}
