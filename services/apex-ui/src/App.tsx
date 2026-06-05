import { useEffect, useMemo, useState } from "react";
import type { CSSProperties, ReactNode } from "react";
import { motion, useReducedMotion } from "framer-motion";
import {
  Activity,
  BarChart3,
  BookOpenText,
  Bot,
  BrainCircuit,
  ClipboardCheck,
  Clock3,
  Diamond,
  FileText,
  Gauge,
  GitBranch,
  GraduationCap,
  Layers3,
  Map,
  Maximize2,
  Network,
  Play,
  Radar,
  ShieldCheck,
  SlidersHorizontal,
  Target,
  Trophy,
  Users
} from "lucide-react";
import { ApiError, clearToken, fetchMe, fetchSnapshot, getToken, type Principal } from "./api/client";
import { AttackGraph } from "./components/AttackGraph";
import { StudentPathBuilder } from "./components/StudentPathBuilder";
import { apexSnapshot } from "./data/mockData";
import { DATA_SOURCE_LABEL, FIXTURE_MODE } from "./config";
import { LoginScreen } from "./LoginScreen";
import type { ApexSnapshot, AttackEdge, Control, Mode, Role, TelemetryEvent } from "./types";

type ScreenId =
  | "mission"
  | "environment"
  | "attack"
  | "timeline"
  | "telemetry"
  | "mitre"
  | "crown"
  | "controls"
  | "workspace"
  | "instructor"
  | "reports"
  | "validation"
  | "arena"
  | "teleprompter";

const screens: Array<{ id: ScreenId; label: string; icon: typeof Target }> = [
  { id: "mission", label: "Mission Brief", icon: Target },
  { id: "environment", label: "Environment Map", icon: Map },
  { id: "attack", label: "Attack Graph", icon: Network },
  { id: "timeline", label: "Timeline Replay", icon: Clock3 },
  { id: "telemetry", label: "Telemetry Explorer", icon: Activity },
  { id: "mitre", label: "MITRE Matrix", icon: Layers3 },
  { id: "crown", label: "Crown Jewels", icon: Diamond },
  { id: "controls", label: "Control Optimizer", icon: SlidersHorizontal },
  { id: "workspace", label: "Student Workspace", icon: GraduationCap },
  { id: "instructor", label: "Instructor Console", icon: Users },
  { id: "reports", label: "Reports", icon: FileText },
  { id: "validation", label: "Validation Dashboard", icon: ClipboardCheck },
  { id: "arena", label: "Arena", icon: Trophy },
  { id: "teleprompter", label: "Teleprompter", icon: BookOpenText }
];

function riskScore(edge: AttackEdge): number {
  return edge.likelihood * edge.impact * edge.exposureFactor * edge.detectabilityModifier;
}

function shortEdgeId(id: string): string {
  return id.split(":")[0] ?? id;
}

function shortEdgeType(type: string): string {
  return type.replace(/^can_/, "").replace(/_/g, " ");
}

function formatUsd(value: number): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(value);
}

function StatusPill({ label, tone = "cyan" }: { label: string; tone?: "cyan" | "green" | "amber" | "red" | "violet" }) {
  return <span className={`status-pill ${tone}`}>{label}</span>;
}

function Kpi({ label, value, detail }: { label: string; value: string; detail: string }) {
  return (
    <section className="kpi">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{detail}</small>
    </section>
  );
}

function SeverityBadge({ value }: { value: number }) {
  const tone = value >= 80 ? "red" : value >= 60 ? "amber" : "green";
  return <span className={`severity ${tone}`}>{value}</span>;
}

function ScreenFrame({ title, eyebrow, children }: { title: string; eyebrow: string; children: ReactNode }) {
  const reduceMotion = useReducedMotion();
  return (
    <motion.section
      className="screen"
      aria-labelledby="screen-title"
      initial={reduceMotion ? false : { opacity: 0, y: 10 }}
      animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
      transition={{ duration: 0.24 }}
    >
      <div className="screen-heading">
        <div>
          <span className="eyebrow">{eyebrow}</span>
          <h1 id="screen-title">{title}</h1>
        </div>
      </div>
      {children}
    </motion.section>
  );
}

function MissionBrief({ snapshot, setActive }: { snapshot: ApexSnapshot; setActive: (screen: ScreenId) => void }) {
  const pathRisk = snapshot.edges.reduce((total, edge) => total + riskScore(edge), 0);
  return (
    <ScreenFrame title="Mission Brief" eyebrow="APEX Range command canvas">
      <div className="hero-grid">
        <section className="brief-panel">
          <div className="brief-copy">
            <StatusPill label="Mode L: Local Teaching" tone="green" />
            <h2>Trace exposure from reachable services to business impact.</h2>
            <p>
              Students explain why crown jewels are reachable, cite telemetry evidence, map MITRE techniques, and
              compare controls by residual risk.
            </p>
          </div>
          <div className="brief-actions">
            <button className="primary-action" onClick={() => setActive("attack")}>
              <Play size={18} /> Trace P-A
            </button>
            <button className="ghost-action" onClick={() => setActive("workspace")}>
              <GitBranch size={18} /> Open workspace
            </button>
          </div>
        </section>
        <div className="kpi-grid">
          <Kpi label="Reachable jewels" value={String(snapshot.crownJewels.length)} detail="business impact modeled" />
          <Kpi label="Validated paths" value="3" detail="P-A, P-B, P-C" />
          <Kpi label="Aggregate risk" value={pathRisk.toFixed(1)} detail="authored inputs only" />
          <Kpi label="Telemetry coverage" value="70%" detail="signal mixed with noise" />
        </div>
      </div>
      <section className="wide-panel">
        <div className="section-title">
          <h2>Canonical attack paths</h2>
          <StatusPill label={DATA_SOURCE_LABEL} tone="cyan" />
        </div>
        <div className="path-strip">
          {["P-A", "P-B", "P-C"].map((pathId) => (
            <article className="path-card" key={pathId}>
              <strong>{pathId}</strong>
              <span>{snapshot.edges.filter((edge) => edge.pathId === pathId && !edge.decoy).length} modeled edges</span>
              <p>{pathId === "P-A" ? "studentbox to web01 to domain backup to dc01" : pathId === "P-B" ? "gitea to ci01 to app01 to sql01" : "file01 to simulated domain backup to dc01"}</p>
            </article>
          ))}
        </div>
      </section>
    </ScreenFrame>
  );
}

function EnvironmentMap({ snapshot }: { snapshot: ApexSnapshot }) {
  const subnets = ["dmz", "appnet", "datanet", "identity", "devnet"];
  return (
    <ScreenFrame title="Environment Map" eyebrow="Live topology clustered by subnet and tier">
      <div className="subnet-grid" data-testid="environment-map">
        {subnets.map((subnet) => (
          <section className="subnet-panel" key={subnet}>
            <h2>{subnet}</h2>
            <div className="asset-list">
              {snapshot.nodes
                .filter((node) => node.subnet === subnet)
                .map((node) => (
                  <div className={`asset-row ${node.status}`} key={node.id}>
                    <span>{node.label}</span>
                    <small>{node.tier}</small>
                    <SeverityBadge value={node.risk} />
                  </div>
                ))}
            </div>
          </section>
        ))}
      </div>
    </ScreenFrame>
  );
}

function AttackGraphScreen({ snapshot }: { snapshot: ApexSnapshot }) {
  const [path, setPath] = useState<"P-A" | "P-B" | "P-C">("P-A");
  return (
    <ScreenFrame title="Attack Graph" eyebrow="Analysis graph with replay, filters, decoys, and controls">
      <div className="toolbar" role="toolbar" aria-label="Attack graph controls">
        {(["P-A", "P-B", "P-C"] as const).map((pathId) => (
          <button className={path === pathId ? "seg active" : "seg"} onClick={() => setPath(pathId)} key={pathId}>
            {pathId}
          </button>
        ))}
        <button className="tool-button">
          <Radar size={16} /> Filter MITRE
        </button>
        <button className="tool-button">
          <Maximize2 size={16} /> Export
        </button>
      </div>
      <AttackGraph snapshot={snapshot} activePath={path} />
      <div className="graph-meta">
        {snapshot.edges
          .filter((edge) => edge.pathId === path)
          .map((edge) => (
            <article className="edge-chip" key={edge.id}>
              <span className="edge-chip-step">{shortEdgeId(edge.id)}</span>
              <strong>{shortEdgeId(edge.id)} · {shortEdgeType(edge.type)}</strong>
              <span>{edge.source} to {edge.target}</span>
              <small>{edge.mitre.join(", ")}. Coverage {Math.round(edge.telemetryCoverage * 100)}%</small>
            </article>
          ))}
      </div>
    </ScreenFrame>
  );
}

function TimelineReplay({ snapshot }: { snapshot: ApexSnapshot }) {
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    if (!playing || reduceMotion) {
      return undefined;
    }

    const timer = window.setInterval(() => {
      setIndex((current) => Math.min(current + 1, snapshot.telemetry.length - 1));
    }, 700);

    return () => window.clearInterval(timer);
  }, [playing, reduceMotion, snapshot.telemetry.length]);

  useEffect(() => {
    if (index === snapshot.telemetry.length - 1) {
      setPlaying(false);
    }
  }, [index, snapshot.telemetry.length]);

  return (
    <ScreenFrame title="Timeline Replay" eyebrow="Victim-side telemetry reconstructed over time">
      <div className="toolbar">
        <button data-testid="timeline-play" className="primary-action" onClick={() => setPlaying((value) => !value)}>
          <Play size={18} /> {playing ? "Pause replay" : "Play replay"}
        </button>
        <button className="ghost-action" onClick={() => setIndex(0)}>Reset</button>
        <StatusPill label={`Event ${index + 1} of ${snapshot.telemetry.length}`} tone="violet" />
      </div>
      <div className="timeline" data-testid="timeline-replay">
        {snapshot.telemetry.map((event, eventIndex) => (
          <TelemetryRow key={event.eventId} event={event} active={eventIndex <= index} />
        ))}
      </div>
    </ScreenFrame>
  );
}

function TelemetryRow({ event, active = true }: { event: TelemetryEvent; active?: boolean }) {
  return (
    <article className={`telemetry-row ${active ? "active" : ""}`}>
      <time>{event.timestamp}</time>
      <div>
        <strong>{event.host}</strong>
        <span>{event.message}</span>
      </div>
      <code>{event.evidenceRef}</code>
      <span className={`result ${event.result}`}>{event.result}</span>
    </article>
  );
}

function TelemetryExplorer({ snapshot }: { snapshot: ApexSnapshot }) {
  const [filter, setFilter] = useState("all");
  const events = snapshot.telemetry.filter((event) => filter === "all" || event.result === filter || event.attackPathId === filter);
  return (
    <ScreenFrame title="Telemetry Explorer" eyebrow="Filter events, evidence references, and detection gaps">
      <div className="toolbar">
        {["all", "P-A", "P-C", "success", "denied", "noise"].map((option) => (
          <button className={filter === option ? "seg active" : "seg"} onClick={() => setFilter(option)} key={option}>
            {option}
          </button>
        ))}
      </div>
      <div className="log-table">
        {events.map((event) => (
          <TelemetryRow event={event} key={event.eventId} />
        ))}
      </div>
    </ScreenFrame>
  );
}

function MitreMatrix({ snapshot }: { snapshot: ApexSnapshot }) {
  const techniques = Array.from(new Set(snapshot.edges.flatMap((edge) => edge.mitre))).sort();
  return (
    <ScreenFrame title="MITRE Matrix View" eyebrow="Technique coverage by validated path">
      <div className="matrix-grid">
        {techniques.map((technique) => {
          const edges = snapshot.edges.filter((edge) => edge.mitre.includes(technique));
          return (
            <article className="matrix-cell" key={technique}>
              <strong>{technique}</strong>
              <span>{edges.length} edges</span>
              <small>{Array.from(new Set(edges.map((edge) => edge.pathId))).join(", ")}</small>
            </article>
          );
        })}
      </div>
    </ScreenFrame>
  );
}

function CrownJewels({ snapshot }: { snapshot: ApexSnapshot }) {
  return (
    <ScreenFrame title="Crown Jewels" eyebrow="Reachability ranked by likelihood, impact, and detectability">
      <div className="jewel-grid">
        {snapshot.crownJewels.map((jewel) => (
          <article className="jewel-card" key={jewel.id}>
            <div className="jewel-orbit" style={{ "--shield": `${jewel.shield}%` } as CSSProperties}>
              <Diamond size={34} />
            </div>
            <div>
              <h2>{jewel.name}</h2>
              <p>Owner: {jewel.owner}</p>
              <span>Business impact {jewel.businessImpact} of 5</span>
              <strong>{jewel.reachablePaths.join(", ")}</strong>
            </div>
          </article>
        ))}
      </div>
    </ScreenFrame>
  );
}

function ControlOptimizer({ snapshot }: { snapshot: ApexSnapshot }) {
  const [enabled, setEnabled] = useState<string[]>(["patch_web01"]);
  const selected = snapshot.controls.filter((control) => enabled.includes(control.id));
  const removed = new Set(selected.flatMap((control) => control.removesEdges));
  const baseRisk = snapshot.edges.reduce((total, edge) => total + riskScore(edge), 0);
  const residualRisk = snapshot.edges.filter((edge) => !removed.has(edge.id)).reduce((total, edge) => total + riskScore(edge), 0);
  const budget = selected.reduce((total, control) => total + control.costUsd, 0);
  const reduction = Math.max(0, baseRisk - residualRisk);

  function toggle(control: Control) {
    setEnabled((current) => (current.includes(control.id) ? current.filter((id) => id !== control.id) : [...current, control.id]));
  }

  return (
    <ScreenFrame title="Control Optimizer" eyebrow="Before and after exposure with deterministic edge removal">
      <div className="optimizer-layout" data-testid="control-optimizer">
        <section className="control-list">
          {snapshot.controls.map((control, index) => (
            <button
              className={enabled.includes(control.id) ? "control-toggle active" : "control-toggle"}
              data-testid={index === 0 ? "optimizer-toggle" : undefined}
              onClick={() => toggle(control)}
              key={control.id}
            >
              <span>
                <strong>{control.name}</strong>
                <small>{control.summary}</small>
              </span>
              <b>{formatUsd(control.costUsd)}</b>
            </button>
          ))}
        </section>
        <section className="residual-panel">
          <Kpi label="Budget" value={formatUsd(budget)} detail="selected controls" />
          <Kpi label="Risk removed" value={reduction.toFixed(1)} detail="path reduction per dollar" />
          <Kpi label="Residual risk" value={residualRisk.toFixed(1)} detail={`from ${baseRisk.toFixed(1)} baseline`} />
          <div className="risk-bars" aria-label="Residual exposure comparison">
            <span style={{ width: "100%" }}>Before</span>
            <span style={{ width: `${Math.max(8, (residualRisk / baseRisk) * 100)}%` }}>After</span>
          </div>
        </section>
      </div>
    </ScreenFrame>
  );
}

function StudentWorkspace({ snapshot }: { snapshot: ApexSnapshot }) {
  return (
    <ScreenFrame title="Student Workspace" eyebrow="Build findings manually from evidence and graph reasoning">
      <div className="workspace-grid">
        <section className="wide-panel">
          <div className="section-title">
            <h2>Attack path builder</h2>
            <StatusPill label="answers hidden" tone="amber" />
          </div>
          <StudentPathBuilder snapshot={snapshot} />
        </section>
        <section className="side-stack">
          <article className="note-card">
            <h2>Objectives</h2>
            <p>Explain one full path, cite telemetry, map MITRE, identify the root cause, and propose a control.</p>
          </article>
          <article className="note-card">
            <h2>Evidence basket</h2>
            {snapshot.telemetry.slice(0, 3).map((event) => (
              <code key={event.eventId}>{event.evidenceRef}</code>
            ))}
          </article>
        </section>
      </div>
    </ScreenFrame>
  );
}

function InstructorConsole({ snapshot, role, setActive }: { snapshot: ApexSnapshot; role: Role; setActive: (screen: ScreenId) => void }) {
  const isInstructor = role === "instructor" || role === "admin";
  return (
    <ScreenFrame title="Instructor Console" eyebrow="Validation, replay, hints, grading, and competition control">
      <div className="console-grid">
        <section className="wide-panel">
          <div className="section-title">
            <h2>Range operations</h2>
            <StatusPill label={isInstructor ? "instructor controls enabled" : "student role locked"} tone={isInstructor ? "green" : "amber"} />
          </div>
          <div className="command-grid">
            {["Start replay", "Run validation", "Switch variant", "Open grading", "Competition control", "Range reset"].map((label) => (
              <button className="command-button" disabled={!isInstructor && label !== "Run validation"} key={label}>
                <Bot size={18} /> {label}
              </button>
            ))}
            <button className="command-button" onClick={() => setActive("teleprompter")} disabled={!isInstructor}>
              <BookOpenText size={18} /> Launch teleprompter
            </button>
          </div>
        </section>
        <section className="wide-panel" data-testid="instructor-rbac-hint">
          <h2>RBAC hint state</h2>
          {isInstructor ? (
            <div className="hint-box visible">Tiered hints and solution reveal are visible for instructor and admin roles.</div>
          ) : (
            <div className="hint-box">Tiered hints and solution reveal are hidden for student roles.</div>
          )}
          {isInstructor && <button className="primary-action">Reveal tiered hint</button>}
        </section>
        <section className="wide-panel">
          <h2>Validation snapshot</h2>
          <div className="validation-list">
            {snapshot.validation.map((check) => (
              <div className={`validation-row ${check.status}`} key={check.id}>
                <ShieldCheck size={18} />
                <span>{check.label}</span>
                <small>{check.detail}</small>
              </div>
            ))}
          </div>
        </section>
      </div>
    </ScreenFrame>
  );
}

function Reports({ snapshot }: { snapshot: ApexSnapshot }) {
  const reports = [
    "Student Evidence Report",
    "Attack Path Report",
    "Executive Brief",
    "Instructor Grading Report",
    "Range Validation Report",
    "Control Optimization Report",
    "Competition Results Report"
  ];
  return (
    <ScreenFrame title="Reports" eyebrow="React report templates shared with PDF rendering">
      <div className="report-grid">
        {reports.map((report) => (
          <article className="report-card" key={report}>
            <FileText size={22} />
            <h2>{report}</h2>
            <p>HTML, PDF, JSON, and Markdown ready.</p>
            <small>{snapshot.generatedAt}</small>
          </article>
        ))}
      </div>
    </ScreenFrame>
  );
}

function ValidationDashboard({ snapshot }: { snapshot: ApexSnapshot }) {
  return (
    <ScreenFrame title="Validation Dashboard" eyebrow="Fresh clone readiness and deterministic gates">
      <div className="validation-list large" data-testid="validation-dashboard">
        {snapshot.validation.map((check) => (
          <article className={`validation-row ${check.status}`} key={check.id}>
            <ShieldCheck size={20} />
            <div>
              <strong>{check.label}</strong>
              <span>{check.detail}</span>
            </div>
            <StatusPill label={check.status} tone={check.status === "pass" ? "green" : check.status === "warn" ? "amber" : "red"} />
          </article>
        ))}
      </div>
    </ScreenFrame>
  );
}

function Arena({ snapshot }: { snapshot: ApexSnapshot }) {
  return (
    <ScreenFrame title="Arena" eyebrow="APEX Path Hunt live competition board">
      <div className="arena" data-testid="arena-screen">
        <section className="leaderboard">
          <div className="section-title">
            <h2>Leaderboard</h2>
            <StatusPill label="countdown 18:42" tone="red" />
          </div>
          {snapshot.teams.map((team, index) => (
            <article className="team-row" key={team.team}>
              <strong>{index + 1}</strong>
              <span>{team.team}</span>
              <b>{team.score}</b>
              <small>{team.latest}</small>
            </article>
          ))}
        </section>
        <section className="arena-graph">
          <AttackGraph snapshot={snapshot} compact />
        </section>
        <section className="mitre-heat">
          <h2>MITRE coverage</h2>
          {snapshot.teams.map((team) => (
            <div className="heat-row" key={team.team}>
              <span>{team.team}</span>
              <b style={{ width: `${team.mitreCoverage * 100}%` }} />
            </div>
          ))}
        </section>
      </div>
    </ScreenFrame>
  );
}

function Teleprompter() {
  const [slide, setSlide] = useState(1);
  const [mirror, setMirror] = useState(false);
  const script = [
    "Welcome the class to APEX Range. Frame the session around exposure, evidence, and control tradeoffs.",
    "Open the Attack Graph. Trace P-A from studentbox to web01, then pause at svc_app and ask what evidence would prove credential exposure.",
    "Move to Timeline Replay. Ask students to separate signal from benign collector noise before they submit a finding."
  ];
  return (
    <ScreenFrame title="Teleprompter" eyebrow="Presenter script, pacing, cues, and questions">
      <div className={mirror ? "teleprompter mirror" : "teleprompter"} data-testid="teleprompter-screen">
        <section className="slide-preview">
          <span>Current slide</span>
          <strong>{String(slide).padStart(2, "0")}</strong>
          <p>Attack Path Thinking</p>
        </section>
        <section className="script-panel">
          <div className="section-title">
            <h2>Speaking script</h2>
            <StatusPill label="remaining 07:30" tone="cyan" />
          </div>
          <p>{script[(slide - 1) % script.length]}</p>
          <div className="prompt-cues">
            <span>[Demo cue] Open Attack Graph and trace P-A.</span>
            <span>[Question] Which edge would you break first under a limited budget?</span>
          </div>
        </section>
        <section className="tele-controls">
          <button className="ghost-action" onClick={() => setSlide((value) => Math.max(1, value - 1))}>Previous</button>
          <button className="primary-action" onClick={() => setSlide((value) => value + 1)}>Advance</button>
          <label>
            Scroll speed
            <input aria-label="Scroll speed" type="range" min="1" max="10" defaultValue="4" />
          </label>
          <label className="switch">
            <input type="checkbox" checked={mirror} onChange={(event) => setMirror(event.target.checked)} />
            Mirror mode
          </label>
        </section>
      </div>
    </ScreenFrame>
  );
}

function Inspector({ snapshot, activeScreen, mode }: { snapshot: ApexSnapshot; activeScreen: ScreenId; mode: Mode }) {
  const risky = useMemo(() => [...snapshot.edges].sort((a, b) => riskScore(b) - riskScore(a))[0], [snapshot.edges]);
  return (
    <aside className="inspector" aria-label="Context inspector">
      <div className="section-title">
        <h2>Inspector</h2>
        <StatusPill label={mode} tone="cyan" />
      </div>
      <article className="inspect-card">
        <span>Active screen</span>
        <strong>{screens.find((screen) => screen.id === activeScreen)?.label}</strong>
      </article>
      <article className="inspect-card">
        <span>Highest risk edge</span>
        <strong>{shortEdgeId(risky.id)}</strong>
        <p>{risky.rootCause}</p>
      </article>
      <article className="inspect-card">
        <span>Telemetry sample</span>
        <code>{snapshot.telemetry[0]?.evidenceRef}</code>
      </article>
    </aside>
  );
}

interface WorkspaceProps {
  snapshot: ApexSnapshot;
  role: Role;
  setRole: (role: Role) => void;
  mode: Mode;
  setMode: (mode: Mode) => void;
  allowRoleSelect: boolean;
  identity?: Principal | null;
  onLogout?: () => void;
}

function Workspace({ snapshot, role, setRole, mode, setMode, allowRoleSelect, identity, onLogout }: WorkspaceProps) {
  const [activeScreen, setActiveScreen] = useState<ScreenId>("mission");

  const content = {
    mission: <MissionBrief snapshot={snapshot} setActive={setActiveScreen} />,
    environment: <EnvironmentMap snapshot={snapshot} />,
    attack: <AttackGraphScreen snapshot={snapshot} />,
    timeline: <TimelineReplay snapshot={snapshot} />,
    telemetry: <TelemetryExplorer snapshot={snapshot} />,
    mitre: <MitreMatrix snapshot={snapshot} />,
    crown: <CrownJewels snapshot={snapshot} />,
    controls: <ControlOptimizer snapshot={snapshot} />,
    workspace: <StudentWorkspace snapshot={snapshot} />,
    instructor: <InstructorConsole snapshot={snapshot} role={role} setActive={setActiveScreen} />,
    reports: <Reports snapshot={snapshot} />,
    validation: <ValidationDashboard snapshot={snapshot} />,
    arena: <Arena snapshot={snapshot} />,
    teleprompter: <Teleprompter />
  } satisfies Record<ScreenId, ReactNode>;

  return (
    <div className={`app-shell screen-${activeScreen}`} data-testid="app-shell">
      <aside className="left-rail" aria-label="Primary">
        <div className="brand">
          <Gauge size={26} />
          <div>
            <strong>APEX</strong>
            <span>Range</span>
          </div>
        </div>
        <nav>
          {screens.map((screen) => {
            const Icon = screen.icon;
            return (
              <button
                className={activeScreen === screen.id ? "nav-item active" : "nav-item"}
                aria-current={activeScreen === screen.id ? "page" : undefined}
                onClick={() => setActiveScreen(screen.id)}
                key={screen.id}
              >
                <Icon size={18} />
                <span>{screen.label}</span>
              </button>
            );
          })}
        </nav>
      </aside>
      <div className="main-column">
        <header className="top-bar">
          <div className="status-cluster">
            <StatusPill label={`health ${snapshot.range.health}`} tone="green" />
            <StatusPill label={`variant ${snapshot.range.variant}`} tone="cyan" />
            <StatusPill label={`timer ${snapshot.range.labTimer}`} tone="violet" />
            <StatusPill label={`role ${role}`} tone={role === "student" ? "amber" : "green"} />
          </div>
          <div className="top-controls">
            <div className="segmented" aria-label="Mode">
              <button className={mode === "executive" ? "seg active" : "seg"} onClick={() => setMode("executive")}>
                Executive
              </button>
              <button className={mode === "expert" ? "seg active" : "seg"} onClick={() => setMode("expert")}>
                Expert
              </button>
            </div>
            {allowRoleSelect ? (
              <label className="role-select">
                <span>Role</span>
                <select value={role} onChange={(event) => setRole(event.target.value as Role)}>
                  <option value="student">student</option>
                  <option value="instructor">instructor</option>
                  <option value="admin">admin</option>
                </select>
              </label>
            ) : (
              <div className="identity">
                <span>{identity?.username ?? role}</span>
                <button className="ghost-action" onClick={onLogout}>Sign out</button>
              </div>
            )}
          </div>
        </header>
        <main>{content[activeScreen]}</main>
      </div>
      <Inspector snapshot={snapshot} activeScreen={activeScreen} mode={mode} />
    </div>
  );
}

function FixtureApp() {
  // Isolated component and test mode. Uses the bundled deterministic fixture and
  // exposes a role preview selector so role gated views can be exercised offline.
  const [role, setRole] = useState<Role>("student");
  const [mode, setMode] = useState<Mode>("expert");
  return (
    <Workspace snapshot={apexSnapshot} role={role} setRole={setRole} mode={mode} setMode={setMode} allowRoleSelect />
  );
}

type LiveStatus = "loading" | "login" | "ready" | "error";

function LiveApp() {
  const [status, setStatus] = useState<LiveStatus>(getToken() ? "loading" : "login");
  const [principal, setPrincipal] = useState<Principal | null>(null);
  const [snapshot, setSnapshot] = useState<ApexSnapshot | null>(null);
  const [mode, setMode] = useState<Mode>("expert");
  const [error, setError] = useState<string | null>(null);

  async function loadSession() {
    setStatus("loading");
    setError(null);
    try {
      const me = await fetchMe();
      const data = await fetchSnapshot();
      setPrincipal(me);
      setSnapshot(data);
      setStatus("ready");
    } catch (exc) {
      if (exc instanceof ApiError && exc.status === 401) {
        setStatus("login");
        return;
      }
      setError(exc instanceof Error ? exc.message : "failed to load the range");
      setStatus("error");
    }
  }

  useEffect(() => {
    if (getToken()) {
      void loadSession();
    }
  }, []);

  function handleLogout() {
    clearToken();
    setPrincipal(null);
    setSnapshot(null);
    setStatus("login");
  }

  if (status === "login") {
    return <LoginScreen onAuthenticated={() => void loadSession()} />;
  }
  if (status === "loading") {
    return (
      <div className="boot-screen" data-testid="boot-screen">
        <div className="boot-spinner" aria-hidden />
        <p>Loading the live range snapshot</p>
      </div>
    );
  }
  if (status === "error" || !snapshot || !principal) {
    return (
      <div className="boot-screen" data-testid="boot-error">
        <p>Could not load the range: {error ?? "unknown error"}</p>
        <div className="boot-actions">
          <button className="primary-action" onClick={() => void loadSession()}>Retry</button>
          <button className="ghost-action" onClick={handleLogout}>Sign out</button>
        </div>
      </div>
    );
  }
  return (
    <Workspace
      snapshot={snapshot}
      role={principal.role}
      setRole={() => undefined}
      mode={mode}
      setMode={setMode}
      allowRoleSelect={false}
      identity={principal}
      onLogout={handleLogout}
    />
  );
}

export function App() {
  return FIXTURE_MODE ? <FixtureApp /> : <LiveApp />;
}
