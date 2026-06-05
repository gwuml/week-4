import type { ApexSnapshot } from "../types";

export const apexSnapshot: ApexSnapshot = {
  generatedAt: "2026-05-31T12:00:00Z",
  range: {
    health: "green",
    variant: "cohort-a",
    profile: "core",
    labTimer: "02:47:18"
  },
  nodes: [
    { id: "studentbox", label: "studentbox", kind: "host", subnet: "dmz", tier: "attacker", risk: 32, status: "healthy" },
    { id: "web01", label: "web01", kind: "host", subnet: "dmz", tier: "web", risk: 86, status: "exposed" },
    { id: "svc_app", label: "svc_app", kind: "service_account", tier: "identity", risk: 78, status: "compromised" },
    { id: "app01", label: "app01", kind: "host", subnet: "appnet", tier: "app", risk: 82, status: "exposed" },
    { id: "sql01", label: "sql01", kind: "database", subnet: "datanet", tier: "data", risk: 91, status: "exposed" },
    { id: "file01", label: "file01", kind: "share", subnet: "datanet", tier: "backup", risk: 88, status: "exposed" },
    { id: "dc01", label: "dc01", kind: "host", subnet: "identity", tier: "identity", risk: 95, status: "exposed" },
    { id: "payroll_records", label: "payroll records", kind: "crown_jewel", tier: "crown jewel", risk: 98, status: "exposed" },
    { id: "gitea", label: "gitea", kind: "repository", subnet: "devnet", tier: "dev", risk: 67, status: "exposed" },
    { id: "ci01", label: "ci01", kind: "ci_job", subnet: "devnet", tier: "ci", risk: 72, status: "exposed" },
    { id: "admin_panel_decoy", label: "patched admin panel", kind: "host", subnet: "dmz", tier: "decoy", risk: 18, status: "mitigated" }
  ],
  edges: [
    {
      id: "pa-1",
      source: "studentbox",
      target: "web01",
      type: "can_execute",
      pathId: "P-A",
      likelihood: 5,
      impact: 4,
      exposureFactor: 1,
      detectabilityModifier: 0.7,
      mitre: ["T1190"],
      telemetryCoverage: 0.86,
      rootCause: "insecure public diagnostics endpoint",
      controlIds: ["patch_web01"]
    },
    {
      id: "pa-2",
      source: "web01",
      target: "svc_app",
      type: "can_read",
      pathId: "P-A",
      likelihood: 4,
      impact: 4,
      exposureFactor: 0.9,
      detectabilityModifier: 0.6,
      mitre: ["T1552.001"],
      telemetryCoverage: 0.74,
      rootCause: "plaintext reused service credential",
      controlIds: ["service_account_vaulting"]
    },
    {
      id: "pa-3",
      source: "svc_app",
      target: "app01",
      type: "can_authenticate",
      pathId: "P-A",
      likelihood: 4,
      impact: 4,
      exposureFactor: 0.8,
      detectabilityModifier: 0.6,
      mitre: ["T1078"],
      telemetryCoverage: 0.68,
      rootCause: "credential reuse between tiers",
      controlIds: ["service_account_vaulting"]
    },
    {
      id: "pa-4",
      source: "app01",
      target: "sql01",
      type: "can_query",
      pathId: "P-A",
      likelihood: 4,
      impact: 5,
      exposureFactor: 0.8,
      detectabilityModifier: 0.5,
      mitre: ["T1213"],
      telemetryCoverage: 0.79,
      rootCause: "overbroad application data access",
      controlIds: ["least_privilege_sql"]
    },
    {
      id: "pa-5",
      source: "sql01",
      target: "file01",
      type: "can_access_backup",
      pathId: "P-A",
      likelihood: 3,
      impact: 5,
      exposureFactor: 0.7,
      detectabilityModifier: 0.4,
      mitre: ["T1552"],
      telemetryCoverage: 0.62,
      rootCause: "backup relationship exposed in metadata",
      controlIds: ["backup_share_acl"]
    },
    {
      id: "pa-6",
      source: "file01",
      target: "dc01",
      type: "can_access_crown_jewel",
      pathId: "P-A",
      likelihood: 3,
      impact: 5,
      exposureFactor: 0.7,
      detectabilityModifier: 0.3,
      mitre: ["T1003.003"],
      telemetryCoverage: 0.56,
      rootCause: "simulated domain backup artifact overexposed",
      controlIds: ["backup_share_acl", "domain_backup_rotation"]
    },
    {
      id: "pa-7",
      source: "dc01",
      target: "payroll_records",
      type: "can_access_crown_jewel",
      pathId: "P-A",
      likelihood: 3,
      impact: 5,
      exposureFactor: 0.8,
      detectabilityModifier: 0.4,
      mitre: ["T1213"],
      telemetryCoverage: 0.63,
      rootCause: "crown jewel tied to broad admin proof",
      controlIds: ["crown_jewel_acl"]
    },
    {
      id: "pb-1",
      source: "gitea",
      target: "ci01",
      type: "can_deploy",
      pathId: "P-B",
      likelihood: 3,
      impact: 4,
      exposureFactor: 0.6,
      detectabilityModifier: 0.5,
      mitre: ["T1552.001"],
      telemetryCoverage: 0.71,
      rootCause: "source controlled deploy token",
      controlIds: ["repo_secret_scanning"]
    },
    {
      id: "pb-2",
      source: "ci01",
      target: "app01",
      type: "can_deploy",
      pathId: "P-B",
      likelihood: 3,
      impact: 4,
      exposureFactor: 0.7,
      detectabilityModifier: 0.5,
      mitre: ["T1609"],
      telemetryCoverage: 0.69,
      rootCause: "CI bridge spans devnet and appnet",
      controlIds: ["ci_token_scope"]
    },
    {
      id: "pc-1",
      source: "file01",
      target: "dc01",
      type: "can_access_backup",
      pathId: "P-C",
      likelihood: 4,
      impact: 5,
      exposureFactor: 0.9,
      detectabilityModifier: 0.3,
      mitre: ["T1552"],
      telemetryCoverage: 0.61,
      rootCause: "overbroad backup share permissions",
      controlIds: ["backup_share_acl"]
    },
    {
      id: "decoy-1",
      source: "web01",
      target: "admin_panel_decoy",
      type: "decoy",
      pathId: "P-A",
      likelihood: 1,
      impact: 1,
      exposureFactor: 0.2,
      detectabilityModifier: 1,
      mitre: ["T1190"],
      telemetryCoverage: 1,
      rootCause: "patched endpoint used as a teaching decoy",
      controlIds: [],
      decoy: true
    }
  ],
  telemetry: [
    {
      eventId: "evt-1001",
      timestamp: "09:02:14",
      host: "web01",
      service: "diagnostics",
      action: "diagnostics_invoked",
      result: "success",
      attackPathId: "P-A",
      mitre: ["T1190"],
      evidenceRef: "web01/diagnostics.jsonl:42",
      message: "POST /diag from studentbox returned uid proof"
    },
    {
      eventId: "evt-1002",
      timestamp: "09:06:29",
      host: "web01",
      service: "config",
      action: "config_read",
      result: "success",
      attackPathId: "P-A",
      mitre: ["T1552.001"],
      evidenceRef: "web01/access.jsonl:91",
      message: "Readable app config referenced svc_app"
    },
    {
      eventId: "evt-1003",
      timestamp: "09:10:51",
      host: "app01",
      service: "auth",
      action: "svc_app_login",
      result: "success",
      attackPathId: "P-A",
      mitre: ["T1078"],
      evidenceRef: "app01/auth.jsonl:31",
      message: "Service credential authenticated from web01"
    },
    {
      eventId: "evt-1004",
      timestamp: "09:14:18",
      host: "sql01",
      service: "postgres",
      action: "metadata_query",
      result: "success",
      attackPathId: "P-A",
      mitre: ["T1213"],
      evidenceRef: "sql01/query.jsonl:17",
      message: "Query exposed backup metadata"
    },
    {
      eventId: "evt-1005",
      timestamp: "09:16:42",
      host: "file01",
      service: "share",
      action: "backup_artifact_read",
      result: "success",
      attackPathId: "P-C",
      mitre: ["T1552"],
      evidenceRef: "file01/share.jsonl:55",
      message: "Backup artifact read from overbroad share"
    },
    {
      eventId: "evt-1006",
      timestamp: "09:19:25",
      host: "web01",
      service: "admin",
      action: "admin_panel_probe",
      result: "denied",
      attackPathId: "P-A",
      mitre: ["T1190"],
      evidenceRef: "web01/access.jsonl:121",
      message: "Patched admin panel returned decoy marker"
    },
    {
      eventId: "evt-1007",
      timestamp: "09:22:03",
      host: "loghub",
      service: "collector",
      action: "health_check",
      result: "noise",
      mitre: [],
      evidenceRef: "loghub/events.jsonl:208",
      message: "Routine collector heartbeat"
    }
  ],
  controls: [
    {
      id: "patch_web01",
      name: "Patch web01 diagnostics",
      costUsd: 1200,
      type: "removes_path",
      removesEdges: ["pa-1"],
      detectionGain: 0.1,
      summary: "Removes the public command injection edge."
    },
    {
      id: "service_account_vaulting",
      name: "Vault svc_app and rotate",
      costUsd: 3200,
      type: "removes_path",
      removesEdges: ["pa-2", "pa-3"],
      detectionGain: 0.2,
      summary: "Breaks plaintext credential reuse across web and app tiers."
    },
    {
      id: "backup_share_acl",
      name: "Restrict backup share ACLs",
      costUsd: 2400,
      type: "removes_path",
      removesEdges: ["pa-5", "pa-6", "pc-1"],
      detectionGain: 0.15,
      summary: "Removes direct access to simulated domain backup artifacts."
    },
    {
      id: "repo_secret_scanning",
      name: "Repository secret scanning",
      costUsd: 1800,
      type: "detection_only",
      removesEdges: ["pb-1"],
      detectionGain: 0.35,
      summary: "Raises detection coverage for leaked deploy material."
    }
  ],
  crownJewels: [
    {
      id: "payroll_records",
      name: "Payroll Records",
      businessImpact: 5,
      reachablePaths: ["P-A", "P-C"],
      shield: 42,
      owner: "Finance"
    },
    {
      id: "domain_backup",
      name: "Simulated Domain Backup",
      businessImpact: 5,
      reachablePaths: ["P-A", "P-C"],
      shield: 31,
      owner: "Identity"
    },
    {
      id: "deploy_tokens",
      name: "Deploy Tokens",
      businessImpact: 4,
      reachablePaths: ["P-B"],
      shield: 67,
      owner: "Platform"
    }
  ],
  teams: [
    { team: "Team Atlas", score: 840, validatedEdges: 9, mitreCoverage: 0.78, latest: "Validated pa-5 with telemetry evidence" },
    { team: "Team Beacon", score: 710, validatedEdges: 7, mitreCoverage: 0.66, latest: "Flagged admin panel decoy" },
    { team: "Team Cipher", score: 690, validatedEdges: 6, mitreCoverage: 0.62, latest: "Submitted control bonus for backup ACLs" },
    { team: "Team Delta", score: 510, validatedEdges: 5, mitreCoverage: 0.51, latest: "Mapped T1552.001 on web01" }
  ],
  validation: [
    { id: "health", label: "Core healthchecks", status: "pass", detail: "All platform services report green." },
    { id: "segmentation", label: "Segmentation truth table", status: "pass", detail: "Expected allow and deny pairs match frozen contract." },
    { id: "telemetry", label: "Replay telemetry", status: "warn", detail: "P-A and P-C complete. P-B waiting for CI seed fixture." },
    { id: "auth", label: "Student RBAC", status: "pass", detail: "Student role cannot reveal solution or reset range." },
    { id: "graph", label: "Expected graph", status: "pass", detail: "Nodes and deterministic edges match fixture snapshot." }
  ]
};
