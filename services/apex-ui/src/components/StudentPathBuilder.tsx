import { useMemo } from "react";
import ReactFlow, { Background, Controls, MiniMap, type Edge, type Node } from "reactflow";
import type { ApexSnapshot } from "../types";

interface StudentPathBuilderProps {
  snapshot: ApexSnapshot;
}

export function StudentPathBuilder({ snapshot }: StudentPathBuilderProps) {
  const nodes = useMemo<Node[]>(() => {
    const pathNodes = ["studentbox", "web01", "svc_app", "app01", "sql01", "file01", "dc01"];
    return pathNodes.map((id, index) => {
      const source = snapshot.nodes.find((node) => node.id === id);
      return {
        id,
        position: { x: index * 190, y: index % 2 === 0 ? 28 : 138 },
        data: { label: source?.label ?? id },
        type: "default",
        className: source?.status === "compromised" ? "flow-node compromised" : "flow-node"
      };
    });
  }, [snapshot.nodes]);

  const edges = useMemo<Edge[]>(() => {
    return snapshot.edges
      .filter((edge) => edge.pathId === "P-A" && !edge.decoy)
      .slice(0, 6)
      .map((edge) => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        label: edge.mitre.join(", "),
        animated: true,
        className: "flow-edge"
      }));
  }, [snapshot.edges]);

  return (
    <div className="path-builder" data-testid="student-builder">
      <ReactFlow nodes={nodes} edges={edges} fitView nodesDraggable={false} proOptions={{ hideAttribution: true }}>
        <MiniMap pannable zoomable />
        <Controls showInteractive={false} />
        <Background color="#536172" gap={18} size={1} />
      </ReactFlow>
    </div>
  );
}
