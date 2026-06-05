import { useMemo } from "react";
import type { ApexSnapshot, AttackEdge, AttackNode } from "../types";

interface AttackGraphProps {
  snapshot: ApexSnapshot;
  activePath?: "P-A" | "P-B" | "P-C";
  compact?: boolean;
}

interface TopologyNode {
  node: AttackNode;
  x: number;
  y: number;
  zone: ZoneKey;
  hop: number;
}

interface ZoneBox {
  key: ZoneKey;
  label: string;
  detail: string;
  x: number;
  y: number;
  w: number;
  h: number;
  tone: "review" | "camera" | "ot" | "mobile" | "passive" | "core";
  nodes: TopologyNode[];
}

type ZoneKey = "dmz" | "devnet" | "credential" | "appnet" | "datanet" | "impact" | "unknown" | "decoy";

const zoneDefinitions: Record<ZoneKey, Omit<ZoneBox, "nodes">> = {
  dmz: {
    key: "dmz",
    label: "Entry and exposure",
    detail: "Public foothold",
    x: 54,
    y: 76,
    w: 278,
    h: 180,
    tone: "review"
  },
  devnet: {
    key: "devnet",
    label: "Developer path",
    detail: "Code and CI",
    x: 58,
    y: 338,
    w: 278,
    h: 180,
    tone: "ot"
  },
  credential: {
    key: "credential",
    label: "Credential pivot",
    detail: "Reusable proof",
    x: 398,
    y: 70,
    w: 230,
    h: 170,
    tone: "camera"
  },
  appnet: {
    key: "appnet",
    label: "Application tier",
    detail: "Business API",
    x: 380,
    y: 356,
    w: 250,
    h: 170,
    tone: "mobile"
  },
  datanet: {
    key: "datanet",
    label: "Data and backup",
    detail: "Records and shares",
    x: 690,
    y: 338,
    w: 286,
    h: 184,
    tone: "ot"
  },
  impact: {
    key: "impact",
    label: "Identity and impact",
    detail: "Crown jewel proof",
    x: 704,
    y: 78,
    w: 274,
    h: 184,
    tone: "passive"
  },
  unknown: {
    key: "unknown",
    label: "Other context",
    detail: "Supporting node",
    x: 56,
    y: 78,
    w: 270,
    h: 170,
    tone: "mobile"
  },
  decoy: {
    key: "decoy",
    label: "Decoy and dead end",
    detail: "Must classify",
    x: 74,
    y: 356,
    w: 260,
    h: 132,
    tone: "core"
  }
};

const width = 1040;
const height = 610;
const core = { x: 496, y: 292, w: 106, h: 92 };

function edgeRisk(edge: AttackEdge): number {
  return edge.likelihood * edge.impact * edge.exposureFactor * edge.detectabilityModifier;
}

function nodeById(nodes: AttackNode[]): Map<string, AttackNode> {
  return new Map(nodes.map((node) => [node.id, node]));
}

function orderedRouteNodeIds(edges: AttackEdge[]): string[] {
  const ordered: string[] = [];
  for (const edge of edges) {
    if (!ordered.includes(edge.source)) ordered.push(edge.source);
    if (!ordered.includes(edge.target)) ordered.push(edge.target);
  }
  return ordered;
}

function shortEdgeId(id: string): string {
  return id.split(":")[0] ?? id;
}

function displayZone(node: AttackNode): ZoneKey {
  if (node.kind === "service_account" || node.kind === "credential") return "credential";
  if (node.kind === "crown_jewel" || node.subnet === "identity") return "impact";
  if (node.subnet === "dmz") return "dmz";
  if (node.subnet === "devnet") return "devnet";
  if (node.subnet === "appnet") return "appnet";
  if (node.subnet === "datanet") return "datanet";
  return "unknown";
}

function formatKind(kind: AttackNode["kind"]): string {
  return kind.replace(/_/g, " ");
}

function nodeLabelLines(label: string): string[] {
  if (label.length <= 14) return [label];
  const words = label.split(" ");
  if (words.length === 1) return [label.slice(0, 13), label.slice(13, 25)].filter(Boolean);
  const first = words.slice(0, Math.ceil(words.length / 2)).join(" ");
  const second = words.slice(Math.ceil(words.length / 2)).join(" ");
  return [first, second].filter(Boolean).slice(0, 2);
}

function zoneCenter(zone: ZoneBox | Omit<ZoneBox, "nodes">): { x: number; y: number } {
  return { x: zone.x + zone.w / 2, y: zone.y + zone.h / 2 };
}

function placeNodes(nodes: AttackNode[], zone: Omit<ZoneBox, "nodes">, hopById: Map<string, number>): TopologyNode[] {
  const center = zoneCenter(zone);
  if (nodes.length === 1) {
    return [{ node: nodes[0], x: center.x, y: center.y + 10, zone: zone.key, hop: hopById.get(nodes[0].id) ?? 0 }];
  }
  if (nodes.length === 2) {
    return nodes.map((node, index) => ({
      node,
      x: center.x + (index === 0 ? -44 : 44),
      y: center.y + 10,
      zone: zone.key,
      hop: hopById.get(node.id) ?? 0
    }));
  }
  return nodes.map((node, index) => ({
    node,
    x: center.x + (index - 1) * 48,
    y: center.y + (index === 1 ? -12 : 20),
    zone: zone.key,
    hop: hopById.get(node.id) ?? 0
  }));
}

function curvePath(from: { x: number; y: number }, to: { x: number; y: number }, lift = 44): string {
  const midX = (from.x + to.x) / 2;
  const midY = (from.y + to.y) / 2;
  return `M ${from.x} ${from.y} C ${midX} ${midY - lift}, ${midX} ${midY - lift}, ${to.x} ${to.y}`;
}

function nodeTone(node: AttackNode): "good" | "warning" | "review" | "muted" {
  if (node.status === "healthy") return "good";
  if (node.status === "mitigated") return "muted";
  if (node.risk >= 85 || node.kind === "crown_jewel") return "review";
  return "warning";
}

export function AttackGraph({ snapshot, activePath = "P-A", compact = false }: AttackGraphProps) {
  const graph = useMemo(() => {
    const nodesById = nodeById(snapshot.nodes);
    const activeEdges = snapshot.edges.filter((edge) => edge.pathId === activePath && !edge.decoy);
    const decoyEdges = snapshot.edges.filter((edge) => edge.pathId === activePath && edge.decoy);
    const routeIds = orderedRouteNodeIds(activeEdges).filter((id) => nodesById.has(id));
    const hopById = new Map(routeIds.map((id, index) => [id, index + 1]));
    const routeNodes = routeIds.map((id) => nodesById.get(id)!).filter(Boolean);

    const grouped = routeNodes.reduce<Map<ZoneKey, AttackNode[]>>((items, node) => {
      const key = displayZone(node);
      const existing = items.get(key) ?? [];
      existing.push(node);
      items.set(key, existing);
      return items;
    }, new Map());

    const zones = Array.from(grouped.entries()).map(([key, nodes]) => {
      const zone = zoneDefinitions[key];
      return {
        ...zone,
        nodes: placeNodes(nodes, zone, hopById)
      } satisfies ZoneBox;
    });

    const nodePositions = new Map<string, TopologyNode>();
    zones.forEach((zone) => zone.nodes.forEach((node) => nodePositions.set(node.node.id, node)));

    const decoys = decoyEdges
      .map((edge, index) => {
        const source = nodePositions.get(edge.source);
        const targetNode = nodesById.get(edge.target);
        if (!source || !targetNode) return null;
        const decoyZone = zoneDefinitions.decoy;
        const target: TopologyNode = {
          node: targetNode,
          x: decoyZone.x + decoyZone.w / 2 + index * 26,
          y: decoyZone.y + decoyZone.h / 2 + 14,
          zone: "decoy",
          hop: 0
        };
        return { edge, source, target };
      })
      .filter((item): item is NonNullable<typeof item> => item !== null);

    const routeEdges = activeEdges
      .map((edge) => {
        const source = nodePositions.get(edge.source);
        const target = nodePositions.get(edge.target);
        if (!source || !target) return null;
        return { edge, source, target, path: curvePath(source, target) };
      })
      .filter((item): item is NonNullable<typeof item> => item !== null);

    return { activeEdges, decoys, height: compact ? 470 : height, nodePositions, routeEdges, routeNodes, width, zones };
  }, [activePath, compact, snapshot.edges, snapshot.nodes]);

  const routeText = graph.routeNodes.map((node) => node.label).join(" -> ");
  const riskTotal = graph.activeEdges.reduce((total, edge) => total + edgeRisk(edge), 0);
  const coverageAverage =
    graph.activeEdges.length > 0
      ? Math.round((graph.activeEdges.reduce((total, edge) => total + edge.telemetryCoverage, 0) / graph.activeEdges.length) * 100)
      : 0;

  return (
    <div className={compact ? "graph-wrap compact" : "graph-wrap"} data-testid="attack-graph" aria-label="Attack Graph">
      {!compact && (
        <header className="attack-map-header">
          <div>
            <span className="eyebrow">Validated route</span>
            <strong>{routeText}</strong>
          </div>
          <div className="attack-map-kpis" aria-label="Attack path summary">
            <span>{graph.activeEdges.length} proven edges</span>
            <span>{coverageAverage}% telemetry</span>
            <span>{riskTotal.toFixed(1)} risk</span>
          </div>
        </header>
      )}
      <svg className="attack-map-canvas" viewBox={`0 0 ${graph.width} ${graph.height}`} role="img" aria-label={`${activePath} attack path map`}>
        <defs>
          <pattern id={`topology-grid-${activePath}`} width="28" height="28" patternUnits="userSpaceOnUse">
            <path d="M 28 0 L 0 0 0 28" fill="none" stroke="#e9edf5" strokeWidth="1" />
          </pattern>
          <marker id={`arrow-${activePath}`} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" fill="#ef3124" />
          </marker>
          <filter id={`attack-glow-${activePath}`} x="-60%" y="-60%" width="220%" height="220%">
            <feGaussianBlur stdDeviation="5" result="blur" />
            <feColorMatrix in="blur" type="matrix" values="1 0 0 0 .94 0 0 0 0 .19 0 0 0 0 .14 0 0 0 .58 0" result="glow" />
            <feMerge>
              <feMergeNode in="glow" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        <rect className="attack-map-bg" x="0" y="0" width={graph.width} height={graph.height} rx="16" />
        <rect className="attack-map-grid-fill" x="0" y="0" width={graph.width} height={graph.height} rx="16" fill={`url(#topology-grid-${activePath})`} />

        {graph.zones.map((zone) => {
          const center = zoneCenter(zone);
          const coreCenter = { x: core.x + core.w / 2, y: core.y + core.h / 2 };
          return (
            <g className={`topology-link zone-${zone.tone}`} key={`${zone.key}-core-link`}>
              <path d={curvePath(coreCenter, center, 12)} />
            </g>
          );
        })}

        {graph.zones.map((zone) => (
          <g className={`topology-zone zone-${zone.tone}`} key={zone.key}>
            <rect x={zone.x} y={zone.y} width={zone.w} height={zone.h} rx="26" />
            <text className="zone-title" x={zone.x + zone.w / 2} y={zone.y + 42}>{zone.label}</text>
            <text className="zone-subtitle" x={zone.x + zone.w / 2} y={zone.y + 65}>
              {zone.nodes.length} node{zone.nodes.length === 1 ? "" : "s"} - {zone.detail}
            </text>
          </g>
        ))}

        {graph.decoys.length > 0 && (
          <g className="topology-zone zone-core">
            <rect x={zoneDefinitions.decoy.x} y={zoneDefinitions.decoy.y} width={zoneDefinitions.decoy.w} height={zoneDefinitions.decoy.h} rx="24" />
            <text className="zone-title" x={zoneDefinitions.decoy.x + zoneDefinitions.decoy.w / 2} y={zoneDefinitions.decoy.y + 34}>Decoy and dead end</text>
            <text className="zone-subtitle" x={zoneDefinitions.decoy.x + zoneDefinitions.decoy.w / 2} y={zoneDefinitions.decoy.y + 56}>classify before claiming impact</text>
          </g>
        )}

        <g className="attack-route-shadow">
          {graph.routeEdges.map(({ edge, path }) => (
            <path key={`${edge.id}-shadow`} d={path} />
          ))}
        </g>

        {graph.routeEdges.map(({ edge, path }) => (
          <g className="attack-edge active" key={edge.id}>
            <path d={path} markerEnd={`url(#arrow-${activePath})`} />
          </g>
        ))}

        {graph.decoys.map(({ edge, source, target }) => (
          <g className="attack-edge decoy" key={edge.id}>
            <path d={curvePath(source, target, -24)} />
          </g>
        ))}

        <g className="attack-core" transform={`translate(${core.x} ${core.y})`}>
          <rect width={core.w} height={core.h} rx="22" />
          <text className="core-title" x={core.w / 2} y="38">{activePath}</text>
          <text className="core-subtitle" x={core.w / 2} y="61">{graph.activeEdges.length} steps</text>
        </g>

        {graph.zones.flatMap((zone) => zone.nodes).map((item) => {
          const lines = nodeLabelLines(item.node.label);
          return (
            <g className={`topology-node ${nodeTone(item.node)}`} transform={`translate(${item.x} ${item.y})`} key={item.node.id} data-node-id={item.node.id} filter={item.node.kind === "crown_jewel" ? `url(#attack-glow-${activePath})` : undefined}>
              <circle r="25" />
              <circle className="node-ring" r="31" />
              <text className="node-hop-text" x="0" y="5">{item.hop}</text>
              {lines.map((line, index) => (
                <text className="node-label" x="0" y={50 + index * 15} key={`${item.node.id}-${line}`}>
                  {line}
                </text>
              ))}
              <text className="node-kind" x="0" y={83}>{formatKind(item.node.kind)}</text>
            </g>
          );
        })}

        {graph.decoys.map(({ target }) => {
          const lines = nodeLabelLines(target.node.label);
          return (
            <g className="topology-node muted decoy-node" transform={`translate(${target.x} ${target.y})`} key={target.node.id} data-node-id={target.node.id}>
              <circle r="25" />
              <circle className="node-ring" r="31" />
              <text className="node-hop-text" x="0" y="5">D</text>
              {lines.map((line, index) => (
                <text className="node-label" x="0" y={50 + index * 15} key={`${target.node.id}-${line}`}>
                  {line}
                </text>
              ))}
              <text className="node-kind" x="0" y={83}>decoy</text>
            </g>
          );
        })}
      </svg>
      {!compact && (
        <footer className="attack-map-legend" aria-label="Attack graph legend">
          <span><i className="legend-dot review" /> impact or exposure</span>
          <span><i className="legend-dot warning" /> path hop</span>
          <span><i className="legend-dot good" /> starting context</span>
          <span><i className="legend-line" /> validated path</span>
          <span><i className="legend-line decoy" /> decoy or dead end</span>
        </footer>
      )}
    </div>
  );
}
