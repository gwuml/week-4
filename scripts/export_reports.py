#!/usr/bin/env python3
"""Export deterministic report artifacts from seeded range data.

The report is rendered to HTML, Markdown, JSON, and PDF. Every section carries
real content derived from the seeded graph, scenarios, controls, and telemetry.
"""

from __future__ import annotations

import argparse
import html

from apexlib import (
    ARTIFACT_DIR,
    INSTRUCTOR_DIR,
    ROOT,
    SEED_DIR,
    load_data,
    load_scenarios,
    read_jsonl,
    write_data,
)


MITRE_NAMES = {
    "T1190": "Exploit Public Facing Application",
    "T1552": "Unsecured Credentials",
    "T1552.001": "Credentials In Files",
    "T1078": "Valid Accounts",
    "T1213": "Data From Information Repositories",
    "T1003.003": "NTDS simulated proof",
    "T1triggered": "CI trigger abuse",
}


def _escape_pdf(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def text_pdf(title: str, lines: list[str]) -> bytes:
    """Render a valid multi-page PDF containing the supplied text lines."""
    font_size = 11
    leading = 15
    top = 760
    left = 56
    page_lines = 46
    all_lines = [title, ""] + list(lines)
    pages = [all_lines[i : i + page_lines] for i in range(0, len(all_lines), page_lines)] or [[]]

    objects: dict[int, str] = {}
    objects[1] = "<< /Type /Catalog /Pages 2 0 R >>"
    font_id = 3
    objects[font_id] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"

    page_ids: list[int] = []
    next_id = 4
    for page in pages:
        content_id = next_id
        page_id = next_id + 1
        next_id += 2
        page_ids.append(page_id)
        parts = ["BT", f"/F1 {font_size} Tf", f"{leading} TL", f"{left} {top} Td"]
        for offset, line in enumerate(page):
            safe = _escape_pdf(line)
            if offset:
                parts.append("T*")
            parts.append(f"({safe}) Tj")
        parts.append("ET")
        stream = "\n".join(parts)
        length = len(stream.encode("latin-1", "replace"))
        objects[content_id] = f"<< /Length {length} >>\nstream\n{stream}\nendstream"
        objects[page_id] = (
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>"
        )
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>"

    out = b"%PDF-1.4\n"
    offsets: dict[int, int] = {}
    for oid in sorted(objects):
        offsets[oid] = len(out)
        out += f"{oid} 0 obj {objects[oid]} endobj\n".encode("latin-1", "replace")
    xref_pos = len(out)
    count = max(objects) + 1
    out += f"xref\n0 {count}\n".encode("latin-1")
    out += b"0000000000 65535 f \n"
    for oid in range(1, count):
        out += f"{offsets.get(oid, 0):010d} 00000 n \n".encode("latin-1")
    out += f"trailer << /Size {count} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    return out


def minimal_pdf(text: str) -> bytes:
    """Backward compatible single line PDF, used by older callers."""
    return text_pdf(text, [])


def _mitre_label(technique: str) -> str:
    name = MITRE_NAMES.get(technique)
    return f"{technique} {name}" if name else technique


def build_report() -> dict[str, object]:
    graph = load_data(INSTRUCTOR_DIR / "expected-graphs" / "core.json")
    scenarios = sorted(load_scenarios("core"), key=lambda item: item["path_id"])
    telemetry = read_jsonl(ROOT / "generated" / "logs" / "loghub" / "events.jsonl")
    crown_jewels = load_data(SEED_DIR / "crown_jewels.yml")
    controls = load_data(SEED_DIR / "controls.yml")

    attack_events = [event for event in telemetry if event.get("event_class") == "attack"]
    noise_events = [event for event in telemetry if event.get("event_class") == "noise"]
    decoy_events = [event for event in telemetry if event.get("event_class") == "decoy"]

    # The seeded graph carries stub edges for the optional placeholder paths
    # (P-D cloud, P-E k8s, P-I identity). Risk analysis here is scoped to the
    # three implemented core paths so the report does not overstate exposure.
    implemented_path_ids = {scenario["path_id"] for scenario in scenarios}
    all_edges = graph["edges"]
    edges = [edge for edge in all_edges if edge["path_id"] in implemented_path_ids]
    total_risk = round(sum(edge["risk_score"] for edge in edges), 2)
    top_edges = sorted(edges, key=lambda edge: edge["risk_score"], reverse=True)[:5]

    seeded_actions = {(event.get("attack_path_id"), event.get("action")) for event in attack_events}
    total_steps = sum(len(scenario["steps"]) for scenario in scenarios)
    covered_steps = 0
    for scenario in scenarios:
        for step in scenario["steps"]:
            action = step["expected_telemetry"][0]["action"]
            if (scenario["path_id"], action) in seeded_actions:
                covered_steps += 1
    detection_coverage = round((covered_steps / total_steps) * 100, 1) if total_steps else 0.0

    paths = []
    for scenario in scenarios:
        chain = [scenario["entry"]] + [step["target"] for step in scenario["steps"]]
        path_risk = round(sum(edge["risk_score"] for edge in edges if edge["path_id"] == scenario["path_id"]), 2)
        paths.append(
            {
                "path_id": scenario["path_id"],
                "scenario_id": scenario["id"],
                "name": scenario["name"],
                "chain": " to ".join(chain) + f" to {scenario['crown_jewel']}",
                "steps": len(scenario["steps"]),
                "risk": path_risk,
                "crown_jewel": scenario["crown_jewel"],
            }
        )

    jewel_paths: dict[str, list[str]] = {}
    for scenario in scenarios:
        jewel_paths.setdefault(scenario["crown_jewel"], []).append(scenario["path_id"])
    jewels = [
        {
            "id": jewel["id"],
            "impact": jewel["business_impact"],
            "reached_by": ", ".join(sorted(jewel_paths.get(jewel["id"], []))) or "not reachable in core",
        }
        for jewel in crown_jewels
    ]

    root_causes = []
    for scenario in scenarios:
        for step in scenario["steps"]:
            root_causes.append(
                {
                    "path_id": scenario["path_id"],
                    "step": step["id"],
                    "root_cause": step["root_cause"],
                    "control": step["breaks_with"],
                }
            )

    mitre_map: dict[str, list[str]] = {}
    for scenario in scenarios:
        for step in scenario["steps"]:
            for technique in step["mitre"]:
                mitre_map.setdefault(technique, []).append(f"{scenario['path_id']}/{step['id']}")

    removing_controls = [control for control in controls if control["type"] == "removes_path"]
    removed_edge_ids = {edge_id for control in removing_controls for edge_id in control["removes_edges"]}
    removed_risk = round(sum(edge["risk_score"] for edge in edges if edge["id"] in removed_edge_ids), 2)
    residual_risk = round(max(0.0, total_risk - removed_risk), 2)
    budget_total = sum(control["cost_usd"] for control in controls)

    timeline = sorted(telemetry, key=lambda event: (event["timestamp"], event["event_id"]))

    return {
        "title": "APEX Range Validation Report",
        "graph_nodes": len(graph["nodes"]),
        "graph_edges": len(all_edges),
        "implemented_edges": len(edges),
        "attack_events": len(attack_events),
        "noise_events": len(noise_events),
        "decoy_events": len(decoy_events),
        "total_events": len(telemetry),
        "total_risk": total_risk,
        "removed_risk": removed_risk,
        "residual_risk": residual_risk,
        "detection_coverage": detection_coverage,
        "covered_steps": covered_steps,
        "total_steps": total_steps,
        "budget_total": budget_total,
        "top_edges": [
            {"id": edge["id"], "type": edge["type"], "path_id": edge["path_id"], "risk": edge["risk_score"]}
            for edge in top_edges
        ],
        "paths": paths,
        "crown_jewels": jewels,
        "root_causes": root_causes,
        "mitre": [
            {"technique": _mitre_label(technique), "steps": ", ".join(steps)}
            for technique, steps in sorted(mitre_map.items())
        ],
        "controls": [
            {
                "id": control["id"],
                "type": control["type"],
                "cost_usd": control["cost_usd"],
                "edges_removed": len(control["removes_edges"]),
            }
            for control in controls
        ],
        "timeline": [
            {
                "timestamp": event["timestamp"],
                "host": event["host"],
                "action": event["action"],
                "result": event["result"],
                "evidence_ref": event["evidence_ref"],
            }
            for event in timeline
        ],
        "sections": [
            "Situation",
            "Key Findings",
            "Top Attack Paths",
            "Crown Jewels at Risk",
            "Root Causes",
            "Detection Coverage",
            "Recommended Controls",
            "Budget Allocation",
            "Residual Risk",
            "Appendix MITRE Mapping",
            "Appendix Evidence Timeline",
        ],
    }


def _section_blocks(report: dict[str, object]) -> list[dict[str, object]]:
    """Build an abstract section model rendered by each output format."""
    blocks: list[dict[str, object]] = []

    blocks.append(
        {
            "title": "Situation",
            "paragraphs": [
                "APEX Range models a local enterprise as an attack graph. This report summarizes the "
                "implemented core paths, the telemetry that supports them, the crown jewels at risk, and "
                "the controls that change the graph.",
                f"The deterministic core graph has {report['graph_nodes']} nodes and {report['graph_edges']} edges, "
                f"of which {report['implemented_edges']} edges belong to the three implemented core paths and the "
                "remainder are stubs for the optional placeholder paths. The seeded telemetry stream holds "
                f"{report['total_events']} events: {report['attack_events']} attack, {report['noise_events']} benign "
                f"noise, and {report['decoy_events']} decoy.",
            ],
        }
    )

    blocks.append(
        {
            "title": "Key Findings",
            "paragraphs": [
                f"Three core paths are implemented and supported by telemetry. Total modeled risk across all "
                f"graph edges is {report['total_risk']}. Detection coverage of implemented attack steps is "
                f"{report['detection_coverage']} percent ({report['covered_steps']} of {report['total_steps']} steps).",
            ],
            "table": {
                "headers": ["Edge", "Type", "Path", "Risk"],
                "rows": [[edge["id"], edge["type"], edge["path_id"], str(edge["risk"])] for edge in report["top_edges"]],
            },
        }
    )

    blocks.append(
        {
            "title": "Top Attack Paths",
            "table": {
                "headers": ["Path", "Scenario", "Steps", "Path Risk", "Reachability Chain"],
                "rows": [
                    [path["path_id"], path["scenario_id"], str(path["steps"]), str(path["risk"]), path["chain"]]
                    for path in report["paths"]
                ],
            },
        }
    )

    blocks.append(
        {
            "title": "Crown Jewels at Risk",
            "table": {
                "headers": ["Crown Jewel", "Business Impact", "Reached By"],
                "rows": [[jewel["id"], str(jewel["impact"]), jewel["reached_by"]] for jewel in report["crown_jewels"]],
            },
        }
    )

    blocks.append(
        {
            "title": "Root Causes",
            "table": {
                "headers": ["Path", "Step", "Root Cause", "Breaks With Control"],
                "rows": [
                    [rc["path_id"], rc["step"], rc["root_cause"], rc["control"]] for rc in report["root_causes"]
                ],
            },
        }
    )

    blocks.append(
        {
            "title": "Detection Coverage",
            "paragraphs": [
                f"Of {report['total_steps']} implemented attack steps, {report['covered_steps']} have matching "
                f"victim side telemetry, for {report['detection_coverage']} percent coverage. The stream also "
                f"carries {report['noise_events']} benign events so students must separate signal from noise.",
            ],
        }
    )

    blocks.append(
        {
            "title": "Recommended Controls",
            "table": {
                "headers": ["Control", "Type", "Cost USD", "Edges Removed"],
                "rows": [
                    [control["id"], control["type"], str(control["cost_usd"]), str(control["edges_removed"])]
                    for control in report["controls"]
                ],
            },
        }
    )

    cumulative = 0
    budget_rows = []
    for control in report["controls"]:
        cumulative += control["cost_usd"]
        budget_rows.append([control["id"], str(control["cost_usd"]), str(cumulative)])
    blocks.append(
        {
            "title": "Budget Allocation",
            "paragraphs": [f"Total proposed control budget is {report['budget_total']} USD."],
            "table": {"headers": ["Control", "Cost USD", "Cumulative USD"], "rows": budget_rows},
        }
    )

    blocks.append(
        {
            "title": "Residual Risk",
            "paragraphs": [
                f"Total modeled risk is {report['total_risk']}. Path removing controls eliminate "
                f"{report['removed_risk']} of that risk, leaving a residual of {report['residual_risk']}. "
                "Detection only controls do not remove edges but improve detectability.",
            ],
        }
    )

    blocks.append(
        {
            "title": "Appendix MITRE Mapping",
            "table": {
                "headers": ["Technique", "Steps"],
                "rows": [[item["technique"], item["steps"]] for item in report["mitre"]],
            },
        }
    )

    blocks.append(
        {
            "title": "Appendix Evidence Timeline",
            "table": {
                "headers": ["Timestamp", "Host", "Action", "Result", "Evidence"],
                "rows": [
                    [row["timestamp"], row["host"], row["action"], row["result"], row["evidence_ref"]]
                    for row in report["timeline"]
                ],
            },
        }
    )

    return blocks


def render_html(report: dict[str, object], blocks: list[dict[str, object]]) -> str:
    style = (
        "body{margin:0;background:#0A0E14;color:#E6EDF3;font-family:Inter,Arial,sans-serif}"
        "main{max-width:1180px;margin:0 auto;padding:32px}"
        "h1{font-size:34px;margin:0 0 6px}h2{font-size:22px;margin:30px 0 10px;color:#27D3C3}"
        "p{color:#A7B8CA;line-height:1.55}"
        "table{width:100%;border-collapse:collapse;margin-top:10px;background:#0D131C}"
        "th,td{border-bottom:1px solid #1D2938;padding:8px 10px;text-align:left;font-size:13px}"
        "th{color:#27D3C3}td{color:#C7D4E1}"
    )
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(str(report['title']))}</title><style>{style}</style></head><body><main>",
        f"<h1>{html.escape(str(report['title']))}</h1>",
        '<p>Deterministic validation evidence generated from the seeded range.</p>',
    ]
    for block in blocks:
        parts.append(f"<h2>{html.escape(block['title'])}</h2>")
        for paragraph in block.get("paragraphs", []):
            parts.append(f"<p>{html.escape(paragraph)}</p>")
        table = block.get("table")
        if table:
            head = "".join(f"<th>{html.escape(col)}</th>" for col in table["headers"])
            body = "".join(
                "<tr>" + "".join(f"<td>{html.escape(cell)}</td>" for cell in row) + "</tr>"
                for row in table["rows"]
            )
            parts.append(f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")
    parts.append("</main></body></html>\n")
    return "".join(parts)


def render_markdown(report: dict[str, object], blocks: list[dict[str, object]]) -> str:
    lines = [f"# {report['title']}", "", "Deterministic validation evidence generated from the seeded range.", ""]
    for block in blocks:
        lines.append(f"## {block['title']}")
        lines.append("")
        for paragraph in block.get("paragraphs", []):
            lines.append(paragraph)
            lines.append("")
        table = block.get("table")
        if table:
            lines.append("| " + " | ".join(table["headers"]) + " |")
            lines.append("| " + " | ".join("---" for _ in table["headers"]) + " |")
            for row in table["rows"]:
                lines.append("| " + " | ".join(cell.replace("|", "/") for cell in row) + " |")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_pdf_lines(blocks: list[dict[str, object]]) -> list[str]:
    lines: list[str] = []
    for block in blocks:
        lines.append(str(block["title"]).upper())
        for paragraph in block.get("paragraphs", []):
            lines.extend(_wrap(paragraph, 92))
        table = block.get("table")
        if table:
            lines.append("  " + " | ".join(table["headers"]))
            for row in table["rows"]:
                lines.extend(_wrap("  " + " | ".join(row), 92))
        lines.append("")
    return lines


def _wrap(text: str, width: int) -> list[str]:
    words = text.split(" ")
    out: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > width and current:
            out.append(current)
            current = word
        else:
            current = candidate
    if current:
        out.append(current)
    return out or [""]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=["all", "html", "pdf", "json", "md"], default="all")
    args = parser.parse_args()
    report = build_report()
    blocks = _section_blocks(report)
    out = ARTIFACT_DIR / "reports"
    out.mkdir(parents=True, exist_ok=True)
    if args.format in {"all", "json"}:
        write_data(out / "range-validation-report.json", report)
    if args.format in {"all", "html"}:
        (out / "range-validation-report.html").write_text(render_html(report, blocks), encoding="utf-8")
    if args.format in {"all", "md"}:
        (out / "range-validation-report.md").write_text(render_markdown(report, blocks), encoding="utf-8")
    if args.format in {"all", "pdf"}:
        (out / "range-validation-report.pdf").write_bytes(
            text_pdf(str(report["title"]), render_pdf_lines(blocks))
        )
    print(f"reports written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
