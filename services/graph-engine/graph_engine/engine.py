from __future__ import annotations

import copy
from pathlib import Path
from statistics import mean
from typing import Any

import networkx as nx
import yaml

from .defaults import DEFAULT_CONTROLS, DEFAULT_CROWN_JEWELS, DEFAULT_EDGES


class GraphEngine:
    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = repo_root or Path.cwd()
        self.edges = self._load_yaml("seeds/edges.yml", DEFAULT_EDGES)
        self.controls = self._load_yaml("seeds/controls.yml", DEFAULT_CONTROLS)
        self.crown_jewels = self._load_yaml("seeds/crown_jewels.yml", DEFAULT_CROWN_JEWELS)

    def _load_yaml(self, rel_path: str, default: Any) -> Any:
        path = self.repo_root / rel_path
        if not path.exists():
            return copy.deepcopy(default)
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle) or copy.deepcopy(default)

    @staticmethod
    def edge_risk(edge: dict[str, Any]) -> float:
        return round(
            float(edge["likelihood"])
            * float(edge["impact"])
            * float(edge["exposure_factor"])
            * float(edge["detectability_modifier"]),
            4,
        )

    def graph(self, edges: list[dict[str, Any]] | None = None) -> nx.DiGraph:
        graph = nx.DiGraph()
        for edge in edges or self.edges:
            data = dict(edge)
            data["risk_score"] = self.edge_risk(edge)
            graph.add_edge(edge["from"], edge["to"], **data)
        return graph

    def serialize(self) -> dict[str, Any]:
        graph = self.graph()
        nodes = sorted(
            ({"id": node, "type": self._node_type(node)} for node in graph.nodes),
            key=lambda item: item["id"],
        )
        edges = sorted(
            (
                {
                    "id": data["id"],
                    "from": source,
                    "to": target,
                    "type": data["type"],
                    "risk_score": data["risk_score"],
                }
                for source, target, data in graph.edges(data=True)
            ),
            key=lambda item: item["id"],
        )
        return {"nodes": nodes, "edges": edges}

    def paths(self) -> list[dict[str, Any]]:
        graph = self.graph()
        targets = ["dc01", "sql01"]
        starts = ["studentbox", "gitea", "file01"]
        found = []
        for start in starts:
            for target in targets:
                if start in graph and target in graph and nx.has_path(graph, start, target):
                    for path in nx.all_simple_paths(graph, start, target, cutoff=8):
                        found.append({"nodes": path, "risk_score": self.path_risk(path, graph)})
        return sorted(found, key=lambda item: (item["nodes"], item["risk_score"]))

    def centrality(self) -> dict[str, float]:
        graph = self.graph()
        return {
            node: round(score, 4)
            for node, score in sorted(nx.betweenness_centrality(graph).items())
        }

    def path_risk(self, path: list[str], graph: nx.DiGraph | None = None) -> float:
        graph = graph or self.graph()
        edge_data = [graph[path[index]][path[index + 1]] for index in range(len(path) - 1)]
        if not edge_data:
            return 0.0
        likelihood_product = 1.0
        for edge in edge_data:
            likelihood_product *= float(edge["likelihood"]) / 5.0
        max_impact = max(float(edge["impact"]) for edge in edge_data)
        mean_exposure = mean(float(edge["exposure_factor"]) for edge in edge_data)
        mean_detectability = mean(float(edge["detectability_modifier"]) for edge in edge_data)
        return round(likelihood_product * max_impact * mean_exposure * mean_detectability * 100, 4)

    def simulate_controls(self, selected_controls: list[str], budget_usd: int | None = None) -> dict[str, Any]:
        selected = [control for control in self.controls if control["id"] in set(selected_controls)]
        if budget_usd is not None:
            total_cost = 0
            budgeted = []
            for control in sorted(selected, key=lambda item: (item["cost_usd"], item["id"])):
                if total_cost + int(control["cost_usd"]) <= budget_usd:
                    budgeted.append(control)
                    total_cost += int(control["cost_usd"])
            selected = budgeted
        before_paths = self.paths()
        edges = copy.deepcopy(self.edges)
        removed = {edge_id for control in selected for edge_id in control.get("removes_edges", [])}
        edges = [edge for edge in edges if edge["id"] not in removed]
        for control in selected:
            for edge in edges:
                delta = control.get("detectability_delta", {}).get(edge["id"])
                if delta is not None:
                    edge["detectability_modifier"] = max(
                        0.1, min(1.0, float(edge["detectability_modifier"]) + float(delta))
                    )
        after_graph = self.graph(edges)
        after_paths = []
        for start in ["studentbox", "gitea", "file01"]:
            for target in ["dc01", "sql01"]:
                if start in after_graph and target in after_graph and nx.has_path(after_graph, start, target):
                    for path in nx.all_simple_paths(after_graph, start, target, cutoff=8):
                        after_paths.append(
                            {"nodes": path, "risk_score": self.path_risk(path, after_graph)}
                        )
        before_risk = round(sum(item["risk_score"] for item in before_paths), 4)
        after_risk = round(sum(item["risk_score"] for item in after_paths), 4)
        cost = sum(int(control["cost_usd"]) for control in selected)
        return {
            "selected_controls": [control["id"] for control in selected],
            "cost_usd": cost,
            "removed_edges": sorted(removed),
            "paths_before": len(before_paths),
            "paths_after": len(after_paths),
            "risk_before": before_risk,
            "risk_after": after_risk,
            "risk_reduction": round(before_risk - after_risk, 4),
            "reduction_per_dollar": round((before_risk - after_risk) / cost, 8) if cost else 0,
        }

    def optimize(self, budget_usd: int) -> dict[str, Any]:
        best = None
        controls = sorted(self.controls, key=lambda item: item["id"])
        for index in range(1, 1 << len(controls)):
            selected = [controls[pos]["id"] for pos in range(len(controls)) if index & (1 << pos)]
            simulation = self.simulate_controls(selected, budget_usd=budget_usd)
            if best is None:
                best = simulation
                continue
            candidate_key = (
                simulation["risk_reduction"],
                simulation["paths_before"] - simulation["paths_after"],
                -simulation["cost_usd"],
                ",".join(simulation["selected_controls"]),
            )
            best_key = (
                best["risk_reduction"],
                best["paths_before"] - best["paths_after"],
                -best["cost_usd"],
                ",".join(best["selected_controls"]),
            )
            if candidate_key > best_key:
                best = simulation
        return best or self.simulate_controls([])

    @staticmethod
    def _node_type(node: str) -> str:
        if node.startswith("svc_"):
            return "service_account"
        if node in {"payroll_records", "customer_records"}:
            return "crown_jewel"
        if node.endswith("01") or node in {"studentbox", "gitea"}:
            return "host"
        return "service"
