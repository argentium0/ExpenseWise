"""Export ExpenseWise Markdown documentation into publication-ready styled PDFs."""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"
LOGO_SVG = (ROOT / "assets" / "expensewise_logo.svg").read_text(encoding="utf-8").strip()

EDGE_PATHS = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]


def _find_browser() -> Path:
    for p in EDGE_PATHS:
        if p.exists():
            return p
    raise FileNotFoundError("Neither Microsoft Edge nor Google Chrome was found for PDF export.")


def _pretty_math(expr: str) -> str:
    replacements = [
        (r"\text{MAE}_{\text{test}}", "MAE_test"),
        (r"\text{MAE}", "MAE"),
        (r"\text{IQR}", "IQR"),
        (r"\text{median}", "median"),
        (r"\text{Lower Fence}", "Lower Fence"),
        (r"\text{Upper Fence}", "Upper Fence"),
        (r"\text{Lower}_h", "Lower_h"),
        (r"\text{Upper}_h", "Upper_h"),
        (r"\mathcal{O}", "O"),
        (r"\hat{y}_{N+h}", "ŷ_(N+h)"),
        (r"\hat{y}_t", "ŷₜ"),
        (r"\hat{y}_i", "ŷᵢ"),
        (r"\bar{y}", "ȳ"),
        (r"\bar{t}", "t̄"),
        (r"\bar{e}", "ē"),
        (r"\beta_0", "β₀"),
        (r"\beta_1", "β₁"),
        (r"\sum_{t=1}^{N}", "∑(t=1..N) "),
        (r"\sum_{i=1}^{k}", "∑(i=1..k) "),
        (r"\sum_{i=N-k+1}^{N}", "∑(i=N-k+1..N) "),
        (r"\sum", "∑"),
        (r"\frac{1}{k}", "(1/k) "),
        (r"\left|", "|"),
        (r"\right|", "|"),
        (r"\left(", "("),
        (r"\right)", ")"),
        (r"\lfloor", "⌊"),
        (r"\rfloor", "⌋"),
        (r"\Rightarrow", "⇒"),
        (r"\le", "≤"),
        (r"\ge", "≥"),
        (r"\in", "∈"),
        (r"\dots", "…"),
        (r"\rightarrow", "→"),
        (r"\approx", "≈"),
        (r"\times", "×"),
        (r"\cdot", "·"),
        (r"\qquad", "   "),
        (r"\;", " "),
        (r"\{", "{"),
        (r"\}", "}"),
    ]
    out = expr
    for src, dst in replacements:
        out = out.replace(src, dst)
    return out


def _inline_md(text: str) -> str:
    # Convert inline $...$ math before escaping
    def repl_math(m: re.Match[str]) -> str:
        return f"@@MATH_START@@{_pretty_math(m.group(1))}@@MATH_END@@"

    text = re.sub(r"\$([^$]+)\$", repl_math, text)
    escaped = html.escape(text)
    escaped = escaped.replace("&lt;br&gt;", "<br/>")
    escaped = escaped.replace("@@MATH_START@@", '<span class="math">').replace("@@MATH_END@@", "</span>")
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    return escaped


def _md_to_html(md_text: str) -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    in_ul = False
    in_ol = False

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Skip top H1 & cover metadata block (rendered cleanly on Cover Page)
        if i == 0 and stripped.startswith("# "):
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            close_lists()
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(html.escape(lines[i]))
                i += 1
            out.append(f"<pre><code>{chr(10).join(code_lines)}</code></pre>")
            i += 1
            continue

        # Display math block $$...$$
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            close_lists()
            formula = html.escape(_pretty_math(stripped[2:-2].strip()))
            out.append(f'<div class="math-block">{formula}</div>')
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            close_lists()
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2  # skip separator row
            body_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                body_rows.append(cells)
                i += 1
            th_html = "".join(f"<th>{_inline_md(c)}</th>" for c in header_cells)
            tr_html = "".join(
                "<tr>" + "".join(f"<td>{_inline_md(c)}</td>" for c in row) + "</tr>"
                for row in body_rows
            )
            out.append(f"<table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>")
            continue

        if stripped == "---":
            close_lists()
            out.append("<hr/>")
            i += 1
            continue

        if stripped.startswith("### "):
            close_lists()
            out.append(f"<h3>{_inline_md(stripped[4:])}</h3>")
            i += 1
            continue
        if stripped.startswith("## "):
            close_lists()
            out.append(f"<h2>{_inline_md(stripped[3:])}</h2>")
            i += 1
            continue

        if re.match(r"^[-*]\s+", stripped):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{_inline_md(re.sub(r'^[-*]\s+', '', stripped))}</li>")
            i += 1
            continue

        if re.match(r"^\d+\.\s+", stripped):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{_inline_md(re.sub(r'^\d+\.\s+', '', stripped))}</li>")
            i += 1
            continue

        if not stripped:
            close_lists()
            i += 1
            continue

        close_lists()
        out.append(f"<p>{_inline_md(stripped)}</p>")
        i += 1

    close_lists()
    return "\n".join(out)


def _render_pdf(md_path: Path, pdf_path: Path, doc_badge: str, doc_title: str, doc_subtitle: str) -> None:
    body_html = _md_to_html(md_path.read_text(encoding="utf-8"))
    browser = _find_browser()

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{html.escape(doc_title)}</title>
<style>
  @page {{
    size: A4;
    margin: 18mm 18mm 18mm 18mm;
  }}
  @page :first {{
    margin: 0;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #020930;
    background: #FFFFFF;
    margin: 0;
    line-height: 1.58;
    font-size: 10.2pt;
  }}
  /* Dedicated Executive Cover Title Page */
  .cover-page {{
    width: 100%;
    height: 100vh;
    background: linear-gradient(160deg, #020930 0%, #0A154C 68%, #020930 100%);
    color: #F2F2F2;
    padding: 26mm 22mm 20mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    page-break-after: always;
    position: relative;
    overflow: hidden;
  }}
  .cover-accent-strip {{
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 7px;
    background: linear-gradient(90deg, #FF5A1F 0%, #FF8C61 100%);
  }}
  .cover-logo {{
    width: 82px;
    height: 82px;
    margin-bottom: 18px;
  }}
  .cover-logo svg {{ width: 100%; height: 100%; }}
  .cover-badge {{
    display: inline-block;
    font-family: 'Consolas', monospace;
    font-size: 8.5pt;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #FF8B61;
    background: rgba(255, 90, 31, 0.15);
    border: 1px solid rgba(255, 90, 31, 0.45);
    padding: 5px 12px;
    border-radius: 999px;
    margin-bottom: 16px;
    font-weight: 700;
  }}
  .cover-title {{
    font-size: 30pt;
    font-weight: 800;
    line-height: 1.12;
    letter-spacing: -0.02em;
    color: #FFFFFF;
    margin: 0 0 12px 0;
  }}
  .cover-sub {{
    font-size: 12.5pt;
    color: rgba(242, 242, 242, 0.80);
    max-width: 155mm;
    margin: 0 0 28px 0;
  }}
  .cover-rule {{
    width: 68px;
    height: 4px;
    background: #FF5A1F;
    border-radius: 4px;
    margin-bottom: 24px;
  }}
  .cover-card {{
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(242, 242, 242, 0.14);
    border-radius: 12px;
    padding: 18px 22px;
    margin-bottom: 14px;
  }}
  .cover-card-title {{
    font-family: 'Consolas', monospace;
    font-size: 8pt;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #FF5A1F;
    margin-bottom: 10px;
    font-weight: 700;
  }}
  .team-row {{
    display: flex;
    justify-content: space-between;
    padding: 6px 0;
    border-bottom: 1px solid rgba(242, 242, 242, 0.08);
    font-size: 10.5pt;
  }}
  .team-row:last-child {{ border-bottom: none; }}
  .roll-pill {{
    font-family: 'Consolas', monospace;
    font-size: 9.2pt;
    color: #FF8B61;
    background: rgba(255, 90, 31, 0.12);
    padding: 2px 9px;
    border-radius: 6px;
  }}
  .cover-footer {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    border-top: 1px solid rgba(242, 242, 242, 0.16);
    padding-top: 14px;
    font-size: 9.2pt;
    color: rgba(242, 242, 242, 0.78);
  }}

  /* Body Document Typography */
  .doc-body h2 {{
    font-size: 14pt;
    color: #020930;
    border-bottom: 2px solid #FF5A1F;
    padding-bottom: 4px;
    margin: 22px 0 10px;
    page-break-after: avoid;
  }}
  .doc-body h3 {{
    font-size: 11.2pt;
    color: #020930;
    margin: 14px 0 6px;
    page-break-after: avoid;
  }}
  .doc-body p {{ margin: 0 0 9px; color: #1E293B; }}
  .doc-body ul, .doc-body ol {{ margin: 4px 0 10px 20px; color: #1E293B; }}
  .doc-body li {{ margin-bottom: 4px; }}
  .doc-body code {{
    font-family: 'Consolas', monospace;
    font-size: 9pt;
    background: #F2F2F2;
    color: #020930;
    padding: 1px 5px;
    border-radius: 4px;
  }}
  .doc-body pre {{
    background: #020930;
    color: #F2F2F2;
    padding: 12px 14px;
    border-radius: 8px;
    border-left: 4px solid #FF5A1F;
    overflow-x: auto;
    font-size: 8.5pt;
    line-height: 1.45;
    break-inside: avoid;
  }}
  .doc-body pre code {{
    background: transparent;
    color: #F2F2F2;
    padding: 0;
  }}
  .math-block {{
    background: #F2F2F2;
    border-left: 4px solid #FF5A1F;
    padding: 10px 14px;
    margin: 10px 0;
    font-family: 'Consolas', monospace;
    font-size: 10pt;
    font-weight: 700;
    color: #020930;
    border-radius: 6px;
  }}
  .math {{
    font-family: 'Consolas', monospace;
    color: #020930;
    font-weight: 600;
  }}
  .doc-body table {{
    width: 100%;
    table-layout: fixed;
    word-wrap: break-word;
    overflow-wrap: anywhere;
    border-collapse: collapse;
    margin: 12px 0 16px;
    font-size: 7.8pt;
    break-inside: avoid;
  }}
  .doc-body th {{
    background: #020930;
    color: #FFFFFF;
    text-align: left;
    padding: 7px 9px;
    font-weight: 700;
  }}
  .doc-body td {{
    border: 1px solid #E2E8F0;
    padding: 6.5px 9px;
    vertical-align: top;
  }}
  .doc-body tr:nth-child(even) td {{ background: #F8FAFC; }}
  .doc-body hr {{
    border: none;
    border-top: 1px solid #E2E8F0;
    margin: 14px 0;
  }}
</style>
</head>
<body>
  <section class="cover-page">
    <div class="cover-accent-strip"></div>
    <div>
      <div class="cover-logo">{LOGO_SVG}</div>
      <div class="cover-badge">{html.escape(doc_badge)}</div>
      <h1 class="cover-title">{html.escape(doc_title)}</h1>
      <p class="cover-sub">{html.escape(doc_subtitle)}</p>
      <div class="cover-rule"></div>

      <div class="cover-card">
        <div class="cover-card-title">Project Team Members</div>
        <div class="team-row"><strong>Muhammad Abdullah</strong><span class="roll-pill">FA23-BCS-051</span></div>
        <div class="team-row"><strong>Abdul Ahad</strong><span class="roll-pill">FA23-BCS-005</span></div>
        <div class="team-row"><strong>Abdur Rehman Jadoon</strong><span class="roll-pill">FA23-BCS-006</span></div>
      </div>

      <div class="cover-card">
        <div class="cover-card-title">Course &amp; Supervision</div>
        <div class="team-row"><span>Subject</span><strong>Data Science Fundamentals</strong></div>
        <div class="team-row"><span>Instructor</span><strong>Dr. Fiaz Gul</strong></div>
        <div class="team-row"><span>Institution</span><strong>COMSATS University Islamabad, Abbottabad Campus</strong></div>
      </div>
    </div>

    <div class="cover-footer">
      <div>
        <strong style="color:#FFFFFF;">ExpenseWise</strong><br/>
        Python &middot; Pandas &middot; Scikit-learn &middot; Streamlit
      </div>
      <div style="text-align:right;font-family:'Consolas',monospace;">
        December 2026<br/>
        github.com/argentium0/ExpenseWise
      </div>
    </div>
  </section>

  <main class="doc-body">
    {body_html}
  </main>
</body>
</html>
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(full_html)
        tmp_path = Path(tmp.name)

    try:
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            tmp_path.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
        print(f"Exported PDF: {pdf_path} ({pdf_path.stat().st_size:,} bytes)")
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> None:
    specs = [
        (
            DOCS_DIR / "ExpenseWise_Technical_Report.md",
            DOCS_DIR / "ExpenseWise_Technical_Report.pdf",
            "Data Science Fundamentals · Technical Report",
            "ExpenseWise",
            "Personal Expense Analysis and Monthly Expenditure Prediction using Linear Regression",
        ),
        (
            DOCS_DIR / "ExpenseWise_Simple_Project_Guide.md",
            DOCS_DIR / "ExpenseWise_Simple_Project_Guide.pdf",
            "Supplementary Documentation · Plain-English Guide",
            "ExpenseWise Project Guide",
            "A Complete, Beginner-Friendly Walkthrough of Features, Datasets, and Setup",
        ),
        (
            DOCS_DIR / "ExpenseWise_Detailed_Technical_Guide.md",
            DOCS_DIR / "ExpenseWise_Detailed_Technical_Guide.pdf",
            "Engineering Handbook · Step-by-Step Technical Guide",
            "ExpenseWise Technical Guide",
            "End-to-End Architecture, Algorithms, IQR Outlier Engine, OLS Forecasting & Verification",
        ),
        (
            DOCS_DIR / "ExpenseWise_Viva_Voce.md",
            DOCS_DIR / "ExpenseWise_Viva_Voce.pdf",
            "Technical Assessment · Viva Voce Preparation",
            "ExpenseWise Viva Voce",
            "Complete Technical Q&A, Mathematical Foundations, Role Breakdown & Live Demo Guide",
        ),
    ]
    for md_p, pdf_p, badge, title, sub in specs:
        _render_pdf(md_p, pdf_p, badge, title, sub)


if __name__ == "__main__":
    main()
