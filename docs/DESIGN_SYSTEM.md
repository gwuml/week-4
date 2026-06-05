# APEX HUD Design System

APEX HUD is a command-center interface for attack-path analysis, telemetry reconstruction, teaching, grading, reporting, and live competition. It is dense, calm, legible, and suitable for executives and doctoral students.

## Tokens

The UI is dark native and uses CSS-variable tokens in `services/apex-ui/src/styles.css`.

| Token | Value | Use |
| --- | --- | --- |
| `--canvas` | `#0A0E14` | Application background |
| `--panel` | `#0D131C` | Primary panels |
| `--elevated` | `#121A26` | Elevated surfaces |
| `--primary` | `#36D7C9` | Cyan-teal action accent |
| `--primary-strong` | `#93F5E1` | Focus and high-emphasis labels |
| `--amber` | `#FFB020` | Warning and moderate severity |
| `--critical` | `#FF5C5C` | Critical severity and blast radius |
| `--success` | `#36D399` | Healthy and mitigated outcomes |
| `--violet` | `#E95CFB` | Compromised edges and live attack traces |
| `--line` | `#263445` | Borders and graph grid lines |
| `--radius` | `8px` | Panels, controls, cards |

## Layout

The shell uses a left rail, top status bar, main canvas, and right inspector. The status bar shows range health, variant, timer, and role. The right inspector stays contextual and never replaces server-side authorization.

Navigation contains all required screens: Mission Brief, Environment Map, Attack Graph, Timeline Replay, Telemetry Explorer, MITRE Matrix, Crown Jewels, Control Optimizer, Student Workspace, Instructor Console, Reports, Validation Dashboard, Arena, and Teleprompter.

## Components

- Status pill: compact state label for health, variant, timer, role, and validation state.
- Severity badge: numeric risk marker using the shared severity ramp.
- Evidence card and telemetry row: timestamp, host, action, result, MITRE tag, and evidence reference.
- Graph inspector: active screen, highest risk edge, and evidence sample.
- Control toggle: selected controls animate residual risk and edge removal state.
- KPI stat: fixed-height metric tile for scan-friendly dashboards.
- Timeline track: replayable ordered telemetry with active and inactive states.
- Log and code viewer: monospace evidence references and JSON-like data.

## Motion

Motion is purposeful only. The attack graph traces path edges sequentially, timeline events reveal through replay, control toggles recompute residual exposure, and crown jewels use a restrained shield visualization. `prefers-reduced-motion` disables transitions and trace timing.

## Accessibility

Interactive controls use buttons, selects, labels, and visible focus states. The shell preserves readable contrast on dark surfaces, uses semantic headings, exposes `aria-label` values for major landmarks, and keeps text inside fixed or responsive containers.

## Implementation Notes

The analysis-grade graph uses Cytoscape.js. The student attack-path builder uses React Flow. API calls use fetch first and fall back to deterministic local mocks so the UI builds and runs offline before backend services are present.
