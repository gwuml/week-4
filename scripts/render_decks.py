#!/usr/bin/env python3
"""Render real deck and teleprompter exports from the authored sources.

Sources are the reveal.js deck at decks/session-XX/index.html and the presenter
script at decks/session-XX/teleprompter.md. We export a portable standalone deck
HTML, a multi page slide PDF, and a teleprompter HTML that contains the real
presenter script. The PPTX target is intentionally not produced, because a valid
PowerPoint package cannot be verified in this environment and a fake placeholder
would be dishonest. Instructors present from the reveal deck or the exports here.
"""

from __future__ import annotations

import argparse
import html
import re

from apexlib import ARTIFACT_DIR, ROOT
from export_reports import text_pdf


DECKS_DIR = ROOT / "decks"
SECTION_RE = re.compile(r"<section\b[^>]*>(.*?)</section>", re.DOTALL | re.IGNORECASE)
NOTES_RE = re.compile(r"<aside\b[^>]*class=\"notes\"[^>]*>(.*?)</aside>", re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
LI_RE = re.compile(r"<li\b[^>]*>(.*?)</li>", re.DOTALL | re.IGNORECASE)
HEADING_RE = re.compile(r"<h[12]\b[^>]*>(.*?)</h[12]>", re.DOTALL | re.IGNORECASE)


def _text(fragment: str) -> str:
    return html.unescape(TAG_RE.sub("", fragment)).strip()


def parse_slides(index_html: str) -> list[dict[str, object]]:
    slides: list[dict[str, object]] = []
    for raw in SECTION_RE.findall(index_html):
        notes_match = NOTES_RE.search(raw)
        notes = _text(notes_match.group(1)) if notes_match else ""
        without_notes = NOTES_RE.sub("", raw)
        headings = [_text(item) for item in HEADING_RE.findall(without_notes)]
        title = " ".join(part for part in headings if part).strip()
        bullets = [_text(item) for item in LI_RE.findall(without_notes) if _text(item)]
        body_without_lists = re.sub(r"<ul\b.*?</ul>", "", without_notes, flags=re.DOTALL | re.IGNORECASE)
        body_without_headings = HEADING_RE.sub("", body_without_lists)
        paragraphs = [
            _text(piece)
            for piece in re.findall(r"<p\b[^>]*>(.*?)</p>", body_without_headings, re.DOTALL | re.IGNORECASE)
            if _text(piece)
        ]
        slides.append({"title": title or "Slide", "paragraphs": paragraphs, "bullets": bullets, "notes": notes})
    return slides


def render_deck_html(session: str, slides: list[dict[str, object]]) -> str:
    css = (
        "body{margin:0;background:#0A0E14;color:#E6EDF3;font-family:Inter,Arial,sans-serif}"
        "main{max-width:1080px;margin:0 auto;padding:32px}"
        "h1{font-size:30px;color:#27D3C3;margin:0 0 18px}"
        ".slide{background:#0D131C;border:1px solid #1D2938;border-radius:10px;padding:22px;margin:0 0 18px}"
        ".slide h2{margin:0 0 10px;font-size:22px}"
        "p,li{color:#A7B8CA;line-height:1.55}"
        ".notes{margin-top:12px;border-left:3px solid #D85CFF;padding-left:12px;color:#C7B6E6;font-size:14px}"
    )
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>APEX Deck {html.escape(session)}</title><style>{css}</style></head><body><main>",
        f"<h1>APEX Range {html.escape(session)} deck export</h1>",
    ]
    for index, slide in enumerate(slides, start=1):
        parts.append('<section class="slide">')
        parts.append(f"<h2>{index}. {html.escape(str(slide['title']))}</h2>")
        for paragraph in slide["paragraphs"]:
            parts.append(f"<p>{html.escape(paragraph)}</p>")
        if slide["bullets"]:
            parts.append("<ul>" + "".join(f"<li>{html.escape(item)}</li>" for item in slide["bullets"]) + "</ul>")
        if slide["notes"]:
            parts.append(f'<div class="notes"><strong>Presenter notes:</strong> {html.escape(str(slide["notes"]))}</div>')
        parts.append("</section>")
    parts.append("</main></body></html>\n")
    return "".join(parts)


def render_deck_pdf_lines(session: str, slides: list[dict[str, object]]) -> list[str]:
    lines = [f"Session {session} deck", ""]
    for index, slide in enumerate(slides, start=1):
        lines.append(f"Slide {index}: {slide['title']}")
        for paragraph in slide["paragraphs"]:
            lines.extend(_wrap(paragraph, 92))
        for bullet in slide["bullets"]:
            lines.extend(_wrap(f"  - {bullet}", 92))
        if slide["notes"]:
            lines.extend(_wrap(f"  Notes: {slide['notes']}", 92))
        lines.append("")
    return lines


def render_teleprompter_html(session: str, markdown: str) -> str:
    css = (
        "body{margin:0;background:#05070B;color:#F4F8FC;font-family:Inter,Arial,sans-serif}"
        "main{max-width:900px;margin:0 auto;padding:40px}"
        "h1{font-size:30px;color:#27D3C3}h2{font-size:22px;color:#FFB020;margin-top:28px}"
        "p{font-size:20px;line-height:1.7;color:#E6EDF3}"
        ".cue{color:#8EE6FF;font-style:italic}"
    )
    body: list[str] = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("## "):
            body.append(f"<h2>{html.escape(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            body.append(f"<h1>{html.escape(stripped[2:])}</h1>")
        elif stripped.startswith("[") and stripped.endswith("]"):
            body.append(f'<p class="cue">{html.escape(stripped)}</p>')
        else:
            body.append(f"<p>{html.escape(stripped)}</p>")
    return (
        "<!doctype html>"
        '<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>APEX Teleprompter {html.escape(session)}</title><style>{css}</style></head>"
        f"<body><main>{''.join(body)}</main></body></html>\n"
    )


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


def export_session(session: str, out_dir) -> None:
    deck_dir = DECKS_DIR / session
    index_path = deck_dir / "index.html"
    teleprompter_path = deck_dir / "teleprompter.md"
    slides = parse_slides(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{session}.html").write_text(render_deck_html(session, slides), encoding="utf-8")
    (out_dir / f"{session}.pdf").write_bytes(text_pdf(f"APEX Range {session}", render_deck_pdf_lines(session, slides)))
    if teleprompter_path.exists():
        markdown = teleprompter_path.read_text(encoding="utf-8")
    else:
        markdown = f"# APEX Range {session}\nNo teleprompter source found for this session."
    (out_dir / f"{session}-teleprompter.html").write_text(render_teleprompter_html(session, markdown), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--teleprompter", action="store_true")
    parser.add_argument("--session", default="01")
    args = parser.parse_args()
    out = ARTIFACT_DIR / "decks"
    out.mkdir(parents=True, exist_ok=True)
    sessions = [f"session-{number:02d}" for number in range(1, 15)]
    for session in sessions:
        export_session(session, out)
        # Remove stale placeholder PPTX files from earlier builds so the export
        # directory never carries a dishonest artifact.
        stale_pptx = out / f"{session}.pptx"
        if stale_pptx.exists():
            stale_pptx.unlink()
    if args.teleprompter:
        session = f"session-{int(args.session):02d}"
        print(f"teleprompter ready at {out / f'{session}-teleprompter.html'}")
        return 0
    print(f"deck exports written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
