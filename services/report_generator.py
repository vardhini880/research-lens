"""Downloadable report generators (Markdown, HTML, CSV, and PDF via PyMuPDF)."""

from __future__ import annotations

import csv
import html
import io
from datetime import datetime, timezone
import pymupdf as fitz  # PyMuPDF


def _timestamp_label() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _clean_engine_label(label: str | None) -> str:
    """Keep exported reports free of internal provider/model identifiers."""
    text = str(label or "Smart Local Analyzer").strip()
    if "gemini" in text.lower():
        return "Smart AI Engine"
    return text


def generate_markdown_report(state: dict, mode_info: dict) -> str:
    papers = state.get("papers", [])
    gaps = state.get("research_gaps", [])
    overview = state.get("synthesis_overview", "")

    lines = [
        "# ResearchLens AI — Literature Analysis Report",
        "",
        f"- **Generated:** {_timestamp_label()}",
        f"- **Analysis Mode:** {mode_info.get('label', 'Demo Mode')} ({mode_info.get('model', '')})",
        f"- **Papers Analyzed:** {len(papers)}",
        f"- **Research Gaps Identified:** {len(gaps)}",
        "",
    ]

    if mode_info.get("is_demo") or state.get("is_sample_loaded"):
        lines.extend([
            "> **Note:** This report includes Demo Mode / sample or locally extracted analysis.",
            "",
        ])

    if overview:
        lines.extend(["## Executive Synthesis", "", overview, ""])

    lines.extend(["## 1. Paper Summaries", ""])
    if not papers:
        lines.append("_No papers currently in workspace._\n")
    else:
        for i, p in enumerate(papers, start=1):
            lines.extend([
                f"### {i}. {p.get('title', 'Untitled')}",
                f"- **Authors:** {p.get('authors', 'Not specified')}",
                f"- **Year:** {p.get('year', 'N/A')} | **Category:** {p.get('category', 'General')} | **Pages:** {p.get('page_count', 0)}",
                f"- **Keywords:** {', '.join(p.get('keywords', [])) or 'N/A'}",
                f"- **Engine:** {_clean_engine_label(p.get('analysis_engine'))}",
                "",
                p.get("summary", ""),
                "",
                "**Key Contributions:**",
            ])
            for c in p.get("key_contributions", []):
                lines.append(f"- {c}")
            lines.extend([
                "",
                f"**Methodology:** {p.get('methodology', 'N/A')}",
                "",
                f"**Datasets:** {p.get('datasets', 'N/A')}",
                "",
                f"**Results:** {p.get('results', 'N/A')}",
                "",
                f"**Limitations:** {p.get('limitations', 'N/A')}",
                "",
                "---",
                "",
            ])

    lines.extend(["## 2. Comparative Matrix", ""])
    if papers:
        lines.extend([
            "| Paper | Year | Methodology | Datasets | Results | Limitations |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        for p in papers:
            def _cell(val: str) -> str:
                return str(val or "N/A").replace("|", "\\|").replace("\n", " ")

            lines.append(
                f"| {_cell(p.get('title'))} | {_cell(p.get('year'))} | "
                f"{_cell(p.get('methodology'))} | {_cell(p.get('datasets'))} | "
                f"{_cell(p.get('results'))} | {_cell(p.get('limitations'))} |"
            )
        lines.append("")
    else:
        lines.append("_No papers to compare._\n")

    lines.extend(["## 3. Identified Research Gaps", ""])
    if not gaps:
        lines.append("_No research gaps generated yet._\n")
    else:
        for i, g in enumerate(gaps, start=1):
            refs = ", ".join(g.get("supporting_paper_titles", [])) or "N/A"
            lines.extend([
                f"### Gap {i}: {g.get('title', 'Untitled Gap')}",
                f"- **Category:** {g.get('category', 'General')} | **Priority:** {g.get('severity', 'Medium')} | **Confidence:** {g.get('confidence', 0)}%",
                f"- **Supporting Papers:** {refs}",
                "",
                g.get("description", ""),
                "",
                f"**Suggested Research Direction:** {g.get('suggested_direction', 'N/A')}",
                "",
                f"**Evidence Note:** {g.get('evidence_note', 'N/A')}",
                "",
            ])

    return "\n".join(lines)


def generate_csv_comparison(state: dict) -> str:
    """Export the structured comparison table as UTF-8 CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Title",
        "Authors",
        "Year",
        "Category",
        "Pages",
        "Word Count",
        "Methodology",
        "Datasets",
        "Results",
        "Limitations",
        "Keywords",
        "Analysis Engine",
    ])
    for p in state.get("papers", []):
        writer.writerow([
            p.get("title", ""),
            p.get("authors", ""),
            p.get("year", ""),
            p.get("category", ""),
            p.get("page_count", 0),
            p.get("word_count", 0),
            p.get("methodology", ""),
            p.get("datasets", ""),
            p.get("results", ""),
            p.get("limitations", ""),
            "; ".join(p.get("keywords", [])),
            _clean_engine_label(p.get("analysis_engine")),
        ])
    return output.getvalue()


def generate_html_report(state: dict, mode_info: dict) -> str:
    """Generate a clean, self-contained styled HTML report (printable to PDF)."""
    papers = state.get("papers", [])
    gaps = state.get("research_gaps", [])
    overview = state.get("synthesis_overview", "")

    def esc(val: object) -> str:
        return html.escape(str(val or ""))

    demo_banner = ""
    if mode_info.get("is_demo") or state.get("is_sample_loaded"):
        demo_banner = (
            '<div class="banner"><strong>Demo / Sample Notice:</strong> '
            "This report contains sample or locally extracted analysis because no live AI API key "
            "was active when these items were generated.</div>"
        )

    paper_cards = []
    for i, p in enumerate(papers, start=1):
        contribs = "".join(f"<li>{esc(c)}</li>" for c in p.get("key_contributions", []))
        tags = "".join(f'<span class="tag">{esc(k)}</span>' for k in p.get("keywords", []))
        paper_cards.append(f"""
        <div class="card">
          <h3>{i}. {esc(p.get('title'))}</h3>
          <p class="meta">{esc(p.get('authors'))} &bull; {esc(p.get('year'))} &bull; {esc(p.get('category'))} &bull; {esc(p.get('page_count'))} pages</p>
          <p>{esc(p.get('summary'))}</p>
          <div class="grid2">
            <div><strong>Methodology:</strong><p>{esc(p.get('methodology'))}</p></div>
            <div><strong>Datasets:</strong><p>{esc(p.get('datasets'))}</p></div>
            <div><strong>Results:</strong><p>{esc(p.get('results'))}</p></div>
            <div><strong>Limitations:</strong><p>{esc(p.get('limitations'))}</p></div>
          </div>
          {f'<p><strong>Key Contributions:</strong></p><ul>{contribs}</ul>' if contribs else ''}
          <div class="tags">{tags}</div>
        </div>
        """)

    table_rows = []
    for p in papers:
        table_rows.append(f"""
        <tr>
          <td><strong>{esc(p.get('title'))}</strong><br><small>{esc(p.get('year'))}</small></td>
          <td>{esc(p.get('methodology'))}</td>
          <td>{esc(p.get('datasets'))}</td>
          <td>{esc(p.get('results'))}</td>
          <td>{esc(p.get('limitations'))}</td>
        </tr>
        """)

    gap_cards = []
    for i, g in enumerate(gaps, start=1):
        sev = esc(g.get("severity", "Medium"))
        sev_cls = sev.lower()
        refs = "".join(f"<li>{esc(t)}</li>" for t in g.get("supporting_paper_titles", []))
        gap_cards.append(f"""
        <div class="card gap">
          <div class="gap-head">
            <h3>Gap {i}: {esc(g.get('title'))}</h3>
            <span class="badge {sev_cls}">{sev} Priority</span>
          </div>
          <p class="meta">{esc(g.get('category'))} &bull; Confidence: {esc(g.get('confidence'))}%</p>
          <p>{esc(g.get('description'))}</p>
          <p><strong>Suggested Direction:</strong> {esc(g.get('suggested_direction'))}</p>
          <p><strong>Evidence Note:</strong> {esc(g.get('evidence_note'))}</p>
          <p><strong>Supporting Papers:</strong></p><ul>{refs}</ul>
        </div>
        """)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ResearchLens AI Report</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #0f172a; background: #f8fafc; margin: 0; padding: 32px; line-height: 1.55; }}
  .container {{ max-width: 1040px; margin: 0 auto; }}
  header {{ background: linear-gradient(135deg, #0f172a 0%, #312e81 60%, #4f46e5 100%); color: #fff; padding: 28px 32px; border-radius: 14px; margin-bottom: 24px; }}
  header h1 {{ margin: 0 0 8px 0; font-size: 28px; }}
  header p {{ margin: 0; opacity: 0.9; font-size: 14px; }}
  .stats {{ display: flex; gap: 16px; margin-bottom: 24px; flex-wrap: wrap; }}
  .stat {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 20px; flex: 1; min-width: 160px; }}
  .stat .num {{ font-size: 24px; font-weight: 700; color: #4f46e5; }}
  .stat .lbl {{ font-size: 12px; color: #64748b; text-transform: uppercase; letter-spacing: 0.04em; }}
  .banner {{ background: #fef3c7; border: 1px solid #f59e0b; color: #92400e; padding: 12px 16px; border-radius: 10px; margin-bottom: 20px; font-size: 14px; }}
  h2 {{ color: #1e293b; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; margin-top: 32px; }}
  .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px 24px; margin-bottom: 16px; page-break-inside: avoid; }}
  .card h3 {{ margin: 0 0 6px 0; color: #0f172a; font-size: 18px; }}
  .meta {{ color: #64748b; font-size: 13px; margin: 0 0 12px 0; }}
  .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin: 12px 0; font-size: 14px; }}
  .grid2 p {{ margin: 4px 0 0 0; color: #334155; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 10px; overflow: hidden; font-size: 13px; }}
  th, td {{ border: 1px solid #e2e8f0; padding: 10px 12px; text-align: left; vertical-align: top; }}
  th {{ background: #0f172a; color: #fff; font-weight: 600; }}
  .tag {{ display: inline-block; background: #ede9fe; color: #5b21b6; padding: 3px 10px; border-radius: 999px; font-size: 12px; margin: 4px 6px 0 0; }}
  .gap-head {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; }}
  .badge {{ padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; }}
  .badge.high {{ background: #fee2e2; color: #991b1b; }}
  .badge.medium {{ background: #fef3c7; color: #92400e; }}
  .badge.low {{ background: #dbeafe; color: #1e40af; }}
  footer {{ text-align: center; color: #94a3b8; font-size: 12px; margin-top: 36px; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>ResearchLens AI — Literature Analysis Report</h1>
    <p>Generated: {_timestamp_label()} &bull; Mode: {esc(mode_info.get('label'))} ({esc(mode_info.get('model'))})</p>
  </header>
  {demo_banner}
  <div class="stats">
    <div class="stat"><div class="num">{len(papers)}</div><div class="lbl">Papers Analyzed</div></div>
    <div class="stat"><div class="num">{len(gaps)}</div><div class="lbl">Research Gaps</div></div>
    <div class="stat"><div class="num">{sum(int(p.get('page_count', 0)) for p in papers)}</div><div class="lbl">Total Pages</div></div>
  </div>
  {f'<div class="card"><h3>Executive Synthesis</h3><p>{esc(overview)}</p></div>' if overview else ''}
  <h2>1. Individual Paper Summaries</h2>
  {''.join(paper_cards) if paper_cards else '<p>No papers in workspace.</p>'}
  <h2>2. Cross-Paper Comparison Matrix</h2>
  <table>
    <thead><tr><th>Paper</th><th>Methodology</th><th>Datasets</th><th>Results</th><th>Limitations</th></tr></thead>
    <tbody>{''.join(table_rows) if table_rows else '<tr><td colspan="5">No papers available.</td></tr>'}</tbody>
  </table>
  <h2>3. Identified Research Gaps</h2>
  {''.join(gap_cards) if gap_cards else '<p>No research gaps identified yet.</p>'}
  <footer>Generated by ResearchLens AI</footer>
</div>
</body>
</html>"""


def generate_pdf_report(state: dict, mode_info: dict) -> bytes:
    """Generate a clean styled PDF report using PyMuPDF Story (no external PDF engine required)."""
    papers = state.get("papers", [])
    gaps = state.get("research_gaps", [])
    overview = state.get("synthesis_overview", "")

    def esc(val: object) -> str:
        return html.escape(str(val or ""))

    sections = [
        f"""
        <h1 style="color:#1e1b4b; font-size:20px; margin-bottom:4px;">ResearchLens AI — Literature Report</h1>
        <p style="color:#64748b; font-size:9.5px; margin-top:0;">
          Generated: {_timestamp_label()} | Mode: {esc(mode_info.get('label'))} | Papers: {len(papers)} | Gaps: {len(gaps)}
        </p>
        <hr style="color:#cbd5e1;" />
        """
    ]

    if mode_info.get("is_demo") or state.get("is_sample_loaded"):
        sections.append(
            '<p style="background-color:#fef3c7; color:#92400e; font-size:9px; padding:6px;">'
            "<b>Note:</b> This report contains Demo Mode / sample or locally extracted analysis.</p>"
        )

    if overview:
        sections.append(
            f'<h2 style="color:#312e81; font-size:13px;">Executive Synthesis</h2>'
            f'<p style="font-size:9.5px; color:#1e293b;">{esc(overview)}</p>'
        )

    sections.append('<h2 style="color:#312e81; font-size:13px;">1. Paper Summaries &amp; Structured Comparison</h2>')
    if not papers:
        sections.append('<p style="font-size:9.5px;">No papers currently loaded in workspace.</p>')
    else:
        for idx, p in enumerate(papers, start=1):
            keywords = ", ".join(p.get("keywords", [])) or "N/A"
            sections.append(f"""
            <h3 style="color:#0f172a; font-size:11px; margin-bottom:2px;">{idx}. {esc(p.get('title'))}</h3>
            <p style="color:#64748b; font-size:8.5px; margin-top:0;">
              <b>Authors:</b> {esc(p.get('authors'))} | <b>Year:</b> {esc(p.get('year'))} |
              <b>Pages:</b> {esc(p.get('page_count'))} | <b>Category:</b> {esc(p.get('category'))}
            </p>
            <p style="font-size:9.2px;"><b>Summary:</b> {esc(p.get('summary'))}</p>
            <p style="font-size:9px;"><b>Methodology:</b> {esc(p.get('methodology'))}</p>
            <p style="font-size:9px;"><b>Datasets:</b> {esc(p.get('datasets'))}</p>
            <p style="font-size:9px;"><b>Results:</b> {esc(p.get('results'))}</p>
            <p style="font-size:9px;"><b>Limitations:</b> {esc(p.get('limitations'))}</p>
            <p style="font-size:8.5px; color:#4f46e5;"><b>Keywords:</b> {esc(keywords)}</p>
            <hr style="color:#e2e8f0;" />
            """)

    sections.append('<h2 style="color:#312e81; font-size:13px;">2. Identified Research Gaps</h2>')
    if not gaps:
        sections.append('<p style="font-size:9.5px;">No research gaps identified yet.</p>')
    else:
        for idx, g in enumerate(gaps, start=1):
            refs = "; ".join(g.get("supporting_paper_titles", [])) or "N/A"
            sections.append(f"""
            <h3 style="color:#0f172a; font-size:10.5px; margin-bottom:2px;">
              Gap {idx}: {esc(g.get('title'))} [{esc(g.get('severity'))} Priority | {esc(g.get('confidence'))}%]
            </h3>
            <p style="font-size:9px; color:#64748b; margin-top:0;"><b>Category:</b> {esc(g.get('category'))}</p>
            <p style="font-size:9.2px;">{esc(g.get('description'))}</p>
            <p style="font-size:9px;"><b>Suggested Direction:</b> {esc(g.get('suggested_direction'))}</p>
            <p style="font-size:9px;"><b>Evidence Note:</b> {esc(g.get('evidence_note'))}</p>
            <p style="font-size:8.7px; color:#1d4ed8;"><b>Supporting Papers:</b> {esc(refs)}</p>
            <hr style="color:#e2e8f0;" />
            """)

    body_html = f"<html><body style='font-family:sans-serif; color:#0f172a; line-height:1.35;'>{''.join(sections)}</body></html>"

    # Use PyMuPDF Story to flow HTML across A4 pages cleanly
    pdf_buffer = io.BytesIO()
    mediabox = fitz.paper_rect("a4")
    where = mediabox + (42, 42, -42, -42)

    writer = fitz.DocumentWriter(pdf_buffer)
    story = fitz.Story(html=body_html)

    more = 1
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(device)
        writer.end_page()
    writer.close()

    return pdf_buffer.getvalue()
