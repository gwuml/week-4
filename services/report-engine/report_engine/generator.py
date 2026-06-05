from __future__ import annotations

import html
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class ReportGenerator:
    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = repo_root or Path.cwd()
        self.report_root = self.repo_root / "artifacts" / "reports"

    def generate(self, report_id: str, payload: dict[str, Any]) -> dict[str, str]:
        self.report_root.mkdir(parents=True, exist_ok=True)
        html_text = self._html(report_id, payload)
        pdf_bytes = self._minimal_pdf(f"APEX Range report {report_id}")
        json_text = json.dumps(payload, indent=2, sort_keys=True)
        html_path = self.report_root / f"{report_id}.html"
        pdf_path = self.report_root / f"{report_id}.pdf"
        json_path = self.report_root / f"{report_id}.json"
        html_path.write_text(html_text, encoding="utf-8")
        pdf_path.write_bytes(pdf_bytes)
        json_path.write_text(json_text, encoding="utf-8")
        return {"id": report_id, "html": str(html_path), "pdf": str(pdf_path), "json": str(json_path)}

    def _html(self, report_id: str, payload: dict[str, Any]) -> str:
        generated = datetime.now(UTC).isoformat()
        title = html.escape(payload.get("title", "APEX Range Report"))
        sections = [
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
        ]
        body = "\n".join(f"<section><h2>{section}</h2><p>{html.escape(str(payload.get(section, 'Pending validation data.')))}</p></section>" for section in sections)
        return (
            "<!doctype html><html><head><meta charset=\"utf-8\">"
            f"<title>{title}</title>"
            "<style>body{font-family:Arial,sans-serif;margin:32px;color:#172033}"
            "section{border-top:1px solid #d8dee9;padding:12px 0}h1,h2{margin:0 0 8px}</style>"
            "</head><body>"
            f"<h1>{title}</h1><p>Report ID: {html.escape(report_id)}</p><p>Generated: {generated}</p>{body}"
            "</body></html>"
        )

    def _minimal_pdf(self, text: str) -> bytes:
        safe_text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT /F1 18 Tf 72 720 Td ({safe_text}) Tj ET"
        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream".encode("latin-1"),
        ]
        output = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for index, obj in enumerate(objects, start=1):
            offsets.append(len(output))
            output.extend(f"{index} 0 obj\n".encode("latin-1"))
            output.extend(obj)
            output.extend(b"\nendobj\n")
        xref_offset = len(output)
        output.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
        for offset in offsets[1:]:
            output.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))
        output.extend(
            f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("latin-1")
        )
        return bytes(output)
