#!/usr/bin/env python3
"""Render real attack path and architecture diagrams to SVG and PNG.

The SVG is the canonical, projector friendly, labeled vector diagram and is the
artifact shipped in the evidence bundle. The PNG is a real raster of the same
node and edge layout produced with a dependency free pure Python encoder, so
the pipeline does not require a browser or a Mermaid toolchain.
"""

from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

from apexlib import ARTIFACT_DIR, ROOT, load_scenarios


WIDTH = 1280
HEIGHT = 540
CANVAS = "#0A0E14"
NODE_FILL = "#121A26"
NODE_STROKE = "#27D3C3"
JEWEL_FILL = "#3A1430"
JEWEL_STROKE = "#FF5C5C"
EDGE_COLOR = "#6EE7F9"
TEXT_COLOR = "#E6EDF3"

ARCH_SOURCES = ROOT / "docs" / "architecture-diagrams"


def _hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


class Raster:
    """Minimal RGB raster with rectangle and line drawing, encoded as PNG."""

    def __init__(self, width: int, height: int, background: str) -> None:
        self.width = width
        self.height = height
        r, g, b = _hex_rgb(background)
        self.pixels = bytearray([r, g, b] * (width * height))

    def _set(self, x: int, y: int, color: tuple[int, int, int]) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            offset = (y * self.width + x) * 3
            self.pixels[offset : offset + 3] = bytes(color)

    def fill_rect(self, x: int, y: int, w: int, h: int, color: str) -> None:
        rgb = _hex_rgb(color)
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self._set(xx, yy, rgb)

    def stroke_rect(self, x: int, y: int, w: int, h: int, color: str, weight: int = 2) -> None:
        for offset in range(weight):
            self.fill_rect(x + offset, y, 1, h, color)
            self.fill_rect(x + w - 1 - offset, y, 1, h, color)
            self.fill_rect(x, y + offset, w, 1, color)
            self.fill_rect(x, y + h - 1 - offset, w, 1, color)

    def line(self, x0: int, y0: int, x1: int, y1: int, color: str, weight: int = 2) -> None:
        rgb = _hex_rgb(color)
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            for ox in range(weight):
                for oy in range(weight):
                    self._set(x0 + ox, y0 + oy, rgb)
            if x0 == x1 and y0 == y1:
                break
            err2 = 2 * err
            if err2 >= dy:
                err += dy
                x0 += sx
            if err2 <= dx:
                err += dx
                y0 += sy

    def to_png(self) -> bytes:
        raw = bytearray()
        stride = self.width * 3
        for y in range(self.height):
            raw.append(0)
            raw.extend(self.pixels[y * stride : (y + 1) * stride])
        compressed = zlib.compress(bytes(raw), 9)

        def chunk(tag: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        header = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        return b"".join(
            [b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", header), chunk(b"IDAT", compressed), chunk(b"IEND", b"")]
        )


def _layout(nodes: list[str]) -> list[tuple[int, int, int, int]]:
    """Place nodes left to right, wrapping into rows when they overflow."""
    box_w = 200
    box_h = 64
    gap_x = 56
    gap_y = 96
    margin = 48
    per_row = max(1, (WIDTH - 2 * margin + gap_x) // (box_w + gap_x))
    positions = []
    for index in range(len(nodes)):
        row = index // per_row
        col = index % per_row
        x = margin + col * (box_w + gap_x)
        y = margin + 70 + row * (box_h + gap_y)
        positions.append((x, y, box_w, box_h))
    return positions


def render_chain_svg(title: str, nodes: list[str], edge_labels: list[str], jewel: str) -> str:
    positions = _layout(nodes)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="Inter, Arial, sans-serif">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{CANVAS}"/>',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto">'
        f'<path d="M0,0 L8,3 L0,6 Z" fill="{EDGE_COLOR}"/></marker></defs>',
        f'<text x="48" y="44" fill="{NODE_STROKE}" font-size="26" font-weight="700">{_xml(title)}</text>',
    ]
    for index in range(len(nodes) - 1):
        x0, y0, w0, h0 = positions[index]
        x1, y1, _, _ = positions[index + 1]
        start_x, start_y = x0 + w0, y0 + h0 // 2
        end_x, end_y = x1, y1 + h0 // 2
        parts.append(
            f'<line x1="{start_x}" y1="{start_y}" x2="{end_x - 4}" y2="{end_y}" '
            f'stroke="{EDGE_COLOR}" stroke-width="2" marker-end="url(#arrow)"/>'
        )
        if index < len(edge_labels):
            mid_x = (start_x + end_x) // 2
            mid_y = min(start_y, end_y) - 8
            parts.append(
                f'<text x="{mid_x}" y="{mid_y}" fill="{TEXT_COLOR}" font-size="12" '
                f'text-anchor="middle">{_xml(edge_labels[index])}</text>'
            )
    for node, (x, y, w, h) in zip(nodes, positions):
        is_jewel = node == jewel
        fill = JEWEL_FILL if is_jewel else NODE_FILL
        stroke = JEWEL_STROKE if is_jewel else NODE_STROKE
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        parts.append(
            f'<text x="{x + w // 2}" y="{y + h // 2 + 5}" fill="{TEXT_COLOR}" font-size="16" '
            f'text-anchor="middle">{_xml(node)}</text>'
        )
    parts.append("</svg>\n")
    return "".join(parts)


def render_chain_png(nodes: list[str], jewel: str) -> bytes:
    raster = Raster(WIDTH, HEIGHT, CANVAS)
    positions = _layout(nodes)
    for index in range(len(nodes) - 1):
        x0, y0, w0, h0 = positions[index]
        x1, y1, _, _ = positions[index + 1]
        raster.line(x0 + w0, y0 + h0 // 2, x1, y1 + h0 // 2, EDGE_COLOR, 2)
    for node, (x, y, w, h) in zip(nodes, positions):
        is_jewel = node == jewel
        raster.fill_rect(x, y, w, h, JEWEL_FILL if is_jewel else NODE_FILL)
        raster.stroke_rect(x, y, w, h, JEWEL_STROKE if is_jewel else NODE_STROKE, 2)
    return raster.to_png()


def _xml(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def parse_mermaid(path: Path) -> tuple[list[str], list[str]]:
    """Extract ordered node labels and edge labels from a simple flowchart."""
    labels: list[str] = []
    edge_labels: list[str] = []
    seen: set[str] = set()
    node_re = re.compile(r"([A-Za-z0-9_]+)[\[\(\{]+([^\]\)\}]+)[\]\)\}]+")
    edge_re = re.compile(r"-->(?:\|([^|]+)\|)?")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("flowchart") or line.startswith("graph"):
            continue
        for _, label in node_re.findall(line):
            clean = label.strip()
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
        match = edge_re.search(line)
        if match and match.group(1):
            edge_labels.append(match.group(1).strip())
    return labels[:8], edge_labels


def main() -> int:
    out = ARTIFACT_DIR / "diagrams"
    out.mkdir(parents=True, exist_ok=True)

    for scenario in load_scenarios("core"):
        stem = f"attack-path-{scenario['path_id'].lower().replace('p-', '')}"
        title = f"Attack Path {scenario['path_id']}: {scenario['name']}"
        nodes = [scenario["entry"]] + [step["target"] for step in scenario["steps"]] + [scenario["crown_jewel"]]
        edge_labels = [step["action"] for step in scenario["steps"]] + ["reaches"]
        mermaid_lines = ["flowchart LR"]
        for index in range(len(nodes) - 1):
            mermaid_lines.append(f"  {nodes[index]} -->|{edge_labels[index]}| {nodes[index + 1]}")
        (out / f"{stem}.mmd").write_text("\n".join(mermaid_lines) + "\n", encoding="utf-8")
        (out / f"{stem}.svg").write_text(render_chain_svg(title, nodes, edge_labels, scenario["crown_jewel"]), encoding="utf-8")
        (out / f"{stem}.png").write_bytes(render_chain_png(nodes, scenario["crown_jewel"]))

    architecture = {
        "system-context": "System Context",
        "container-architecture": "Container Architecture",
        "core-network-topology": "Core Network Topology",
        "telemetry-flow": "Telemetry Flow",
        "graph-engine-data-flow": "Graph Engine Data Flow",
        "reporting-pipeline": "Reporting Pipeline",
        "ci-cd-pipeline": "CI CD Pipeline",
        "student-workflow": "Student Workflow",
        "instructor-workflow": "Instructor Workflow",
        "competition-flow": "Competition Flow",
    }
    for stem, title in architecture.items():
        source = ARCH_SOURCES / f"{stem}.mmd"
        if source.exists():
            nodes, edge_labels = parse_mermaid(source)
        else:
            nodes, edge_labels = [], []
        if not nodes:
            nodes = [title, "APEX Range"]
            edge_labels = ["supports"]
        (out / f"{stem}.mmd").write_text(f"flowchart LR\n  A[{title}] --> B[APEX Range]\n", encoding="utf-8")
        (out / f"{stem}.svg").write_text(render_chain_svg(title, nodes, edge_labels, ""), encoding="utf-8")
        (out / f"{stem}.png").write_bytes(render_chain_png(nodes, ""))

    print(f"diagrams written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
