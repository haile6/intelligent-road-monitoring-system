"""
Build RoadEye_Final_Report.docx from verified LaTeX chapters in docs/final_report/chapters/
with exact Section 9 formatting:
- A4 paper (210mm x 297mm), 25mm margins
- Times New Roman 12pt body, 1.5 line spacing, justified paragraphs
- Heading 1: 16pt bold, Heading 2: 14pt bold, Heading 3: 13pt bold
- Real Word tables, formatted equations, and pseudocode algorithm blocks
"""

import re
from pathlib import Path
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls


def _set_run_font(run, size_pt=12, bold=False, italic=False, font_name="Times New Roman", color=None):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color


def _add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    _set_run_font(run, size_pt=10)
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def _clean_latex_inline(text: str) -> str:
    """Convert inline LaTeX commands and math symbols to clean readable Unicode text."""
    s = text
    # Macros
    repls = [
        (r"\\PCI", "PCI"), (r"\\IRI", "IRI"), (r"\\TTC", "TTC"),
        (r"\\API", "API"), (r"\\CDV", "CDV"), (r"\\TDV", "TDV"),
        (r"\\MAE", "MAE"), (r"\\RMSE", "RMSE"),
        (r"\\Delta", "Δ"), (r"\\alpha", "α"), (r"\\beta", "β"),
        (r"\\phi", "φ"), (r"\\theta", "θ"), (r"\\epsilon", "ε"),
        (r"\\kappa", "κ"), (r"\\mu", "μ"), (r"\\sigma", "σ"),
        (r"\\rho", "ρ"), (r"\\lambda", "λ"), (r"\\pi", "π"),
        (r"\\sum", "∑"), (r"\\prod", "∏"), (r"\\infty", "∞"),
        (r"\\le", "≤"), (r"\\ge", "≥"), (r"\\neq", "≠"),
        (r"\\approx", "≈"), (r"\\sim", "~"), (r"\\times", "×"),
        (r"\\cdot", "·"), (r"\\rightarrow", "→"), (r"\\longrightarrow", "→"),
        (r"\\in", "∈"), (r"\\emptyset", "∅"), (r"\\mid", "|"),
        (r"\\oplus", "⊕"), (r"\\dots", "..."), (r"\\cdots", "..."),
        (r"\\mathbb\{I\}", "I"), (r"\\mathbb\{R\}", "ℝ"),
        (r"\\hat\{q\}_\{0\.95\}", "q̂₀.₉₅"), (r"\\hat\{y\}", "ŷ"),
        (r"\\hat\{p\}", "p̂"), (r"\\bar\{y\}", "ȳ"),
        (r"\\bar\{\\phi\}", "φ̄"), (r"\\bar\{\\lambda\}", "λ̄"),
        (r"\\,", " "), (r"\\;", " "), (r"\\!", ""), (r"\\quad", "  "),
        (r"\\left\(", "("), (r"\\right\)", ")"),
        (r"\\left\[", "["), (r"\\right\]", "]"),
        (r"\\lceil", "⌈"), (r"\\rceil", "⌉"),
        (r"\\\{", "{"), (r"\\\}", "}"),
        (r"\\&", "&"), (r"\\%", "%"), (r"\\\$", "$"), (r"\\_", "_"),
        (r"\\ ", " "), (r"~", " "),
        (r"---", "—"), (r"--", "–"), (r"``", "“"), (r"''", "”"),
        (r"\\textdegree", "°"), (r"\^\{\\circ\}", "°"),
    ]
    for pat, val in repls:
        s = re.sub(pat, val, s)

    # Convert \frac{a}{b} and \sqrt{x} cleanly
    for _ in range(3):
        s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1) / (\2)", s)
        s = re.sub(r"\\sqrt\{([^{}]*)\}", r"√(\1)", s)
        s = re.sub(r"\\(?:textbf|textit|texttt|mathrm|operatorname|emph|url|small|mathbf)\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\(?:text|mathcal)\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"Table\s*\\ref\{[^}]*\}", "the summary table below", s)
    s = re.sub(r"Figure\s*\\ref\{[^}]*\}", "Figure 1", s)
    s = re.sub(r"Algorithm\s*\\ref\{[^}]*\}", "the algorithm below", s)
    s = re.sub(r"\\(?:ref|eqref|cite)\{([^}]*)\}", r"[\1]", s)
    s = re.sub(r"\\label\{[^}]*\}", "", s)
    s = re.sub(r"\\Comment\{([^}]*)\}", r"  // \1", s)
    s = re.sub(r"\\underline\{\\hspace\{[^}]*\}\}", "______________________________", s)
    s = s.replace("$", "").replace("&=", "=")
    s = re.sub(r"[{}]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _add_styled_paragraph(doc, text, size_pt=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    _set_run_font(run, size_pt=size_pt, bold=bold, italic=italic)
    return p


def _add_heading(doc, text, level=1, page_break=False):
    if page_break:
        doc.add_page_break()
    size_map = {1: 16, 2: 14, 3: 13}
    size_pt = size_map.get(level, 12)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(12 if level > 1 else 6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    _set_run_font(run, size_pt=size_pt, bold=True)
    return p


def _add_table(doc, headers, rows, caption=None):
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(8)
        cp.paragraph_format.space_after = Pt(4)
        cp.paragraph_format.keep_with_next = True
        cr = cp.add_run(caption)
        _set_run_font(cr, size_pt=10.5, bold=True)

    ncols = len(headers)
    table = doc.add_table(rows=1 + len(rows), cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Header row
    hdr_cells = table.rows[0].cells
    for j, h in enumerate(headers):
        hdr_cells[j].text = ""
        p = hdr_cells[j].paragraphs[0]
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(_clean_latex_inline(h))
        _set_run_font(r, size_pt=10.5, bold=True)
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>')
        hdr_cells[j]._tc.get_or_add_tcPr().append(shading)

    # Body rows
    for i, row_data in enumerate(rows):
        row_cells = table.rows[i + 1].cells
        for j in range(ncols):
            val = row_data[j] if j < len(row_data) else ""
            row_cells[j].text = ""
            p = row_cells[j].paragraphs[0]
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(_clean_latex_inline(val))
            _set_run_font(r, size_pt=10.0)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def _add_algorithm_box(doc, title, lines):
    tbl = doc.add_table(rows=2, cols=1)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    c0 = tbl.rows[0].cells[0]
    p0 = c0.paragraphs[0]
    r0 = p0.add_run(title)
    _set_run_font(r0, size_pt=11, bold=True)
    c0._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="E2E8F0"/>'))

    c1 = tbl.rows[1].cells[0]
    p1 = c1.paragraphs[0]
    p1.paragraph_format.line_spacing = 1.2
    for idx, ln in enumerate(lines):
        if idx > 0:
            p1.add_run("\n")
        r = p1.add_run(ln)
        _set_run_font(r, size_pt=10, font_name="Consolas")
    c1._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>'))

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def _parse_latex_table_rows(block: str):
    lines = [l.strip() for l in block.splitlines() if l.strip()]
    headers = []
    rows = []
    skip_cmds = ("\\toprule", "\\midrule", "\\bottomrule", "\\endfirsthead", "\\endhead", "\\centering", "\\small")
    buf = ""
    for ln in lines:
        if any(ln.startswith(c) for c in skip_cmds) or ln.startswith("\\caption") or ln.startswith("\\label") or ln.startswith("\\begin{tabular") or ln.startswith("\\end{tabular"):
            continue
        buf += (" " + ln)
        if "\\\\" in buf:
            row_str = buf.split("\\\\")[0]
            buf = ""
            cols = [c.strip() for c in row_str.split("&")]
            if not headers:
                headers = cols
            else:
                rows.append(cols)
    return headers, rows


def build_docx(chapters_dir: Path, out_path: Path):
    doc = Document()

    # Configure A4 & 25mm margins
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(25)
    sec.bottom_margin = Mm(25)
    sec.left_margin = Mm(25)
    sec.right_margin = Mm(25)
    _add_page_number_footer(sec)

    # Default Normal style
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)

    # Title Page
    _add_styled_paragraph(doc, "[INSERT INSTITUTION / UNIVERSITY NAME]", size_pt=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    _add_styled_paragraph(doc, "[INSERT COLLEGE / FACULTY NAME]", size_pt=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    _add_styled_paragraph(doc, "[INSERT DEPARTMENT NAME]", size_pt=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=36)

    _add_styled_paragraph(
        doc,
        "RoadEye™: Intelligent Road Surface Monitoring, 3D Volumetric Distress Quantification, and Mechanism-Based Predictive Pavement Maintenance System",
        size_pt=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10
    )
    _add_styled_paragraph(
        doc,
        "Pilot Data-Collection & Evaluation Corridor: Debre Berhan Highway Segment (Route A2)",
        size_pt=12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=36
    )
    _add_styled_paragraph(
        doc,
        "A Final Project Report Submitted in Partial Fulfillment of the Requirements for the Degree of [INSERT DEGREE TITLE]",
        size_pt=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=36
    )
    _add_table(doc, ["Field", "Details"], [
        ["Prepared By", "[INSERT STUDENT NAME(S) AND ID NUMBER(S)]"],
        ["Advisor", "[INSERT ADVISOR NAME AND ACADEMIC TITLE]"],
        ["Repository Release", "Branch: main (Verified & Pushed on GitHub)"],
        ["Date", "December 2026"],
    ])

    chapter_files = [
        "00_frontmatter.tex",
        "01_introduction.tex",
        "02_literature.tex",
        "03_methodology.tex",
        "04_design_implementation.tex",
        "05_results_evaluation.tex",
        "06_conclusion.tex",
        "07_references.tex",
        "08_appendices.tex",
    ]

    ch_num = 0
    sec_num = 0
    sub_num = 0
    alg_num = 0
    tbl_num = 0
    in_appendix = False

    for fname in chapter_files:
        fpath = chapters_dir / fname
        if not fpath.exists():
            continue
        raw = fpath.read_text(encoding="utf-8")

        # Skip titlepage block in 00_frontmatter since we rendered a clean Word title page
        if fname == "00_frontmatter.tex":
            raw = re.sub(r"\\begin\{titlepage\}.*?\\end\{titlepage\}", "", raw, flags=re.DOTALL)

        if fname == "08_appendices.tex":
            in_appendix = True
            ch_num = 0

        # Process line-by-line / block-by-block
        lines = raw.splitlines()
        i = 0
        while i < len(lines):
            ln = lines[i].strip()
            i += 1
            if not ln or ln.startswith("%") or ln in ("\\tableofcontents", "\\listoffigures", "\\listoftables", "\\listofalgorithms", "\\addcontentsline{toc}{chapter}{References}"):
                continue
            if ln.startswith("\\addcontentsline") or ln.startswith("\\vspace") or ln == "\\noindent":
                continue

            # Chapter
            m_ch = re.match(r"\\chapter\*?\{(.+)\}", ln)
            if m_ch:
                title = _clean_latex_inline(m_ch.group(1))
                if "\\chapter*{" in ln:
                    _add_heading(doc, title, level=1, page_break=True)
                else:
                    ch_num += 1
                    sec_num = 0
                    sub_num = 0
                    prefix = f"Appendix {chr(64 + ch_num)}: " if in_appendix else f"Chapter {ch_num}: "
                    _add_heading(doc, prefix + title, level=1, page_break=True)
                continue

            # Section
            m_sec = re.match(r"\\section\{(.+)\}", ln)
            if m_sec:
                sec_num += 1
                sub_num = 0
                prefix = f"{chr(64 + ch_num)}.{sec_num} " if in_appendix else f"{ch_num}.{sec_num} "
                _add_heading(doc, prefix + _clean_latex_inline(m_sec.group(1)), level=2)
                continue

            # Subsection
            m_sub = re.match(r"\\subsection\{(.+)\}", ln)
            if m_sub:
                sub_num += 1
                prefix = f"{ch_num}.{sec_num}.{sub_num} "
                _add_heading(doc, prefix + _clean_latex_inline(m_sub.group(1)), level=3)
                continue

            # Algorithm block
            if ln.startswith("\\begin{algorithm}"):
                alg_num += 1
                alg_lines = []
                alg_title = f"Algorithm {alg_num}"
                step = 1
                while i < len(lines):
                    aln = lines[i].strip()
                    i += 1
                    if aln.startswith("\\end{algorithm}"):
                        break
                    mc = re.match(r"\\caption\{(.+)\}", aln)
                    if mc:
                        alg_title = f"Algorithm {alg_num}: {_clean_latex_inline(mc.group(1))}"
                    elif aln.startswith("\\Require"):
                        alg_lines.append("Require: " + _clean_latex_inline(aln[8:]))
                    elif aln.startswith("\\Ensure"):
                        alg_lines.append("Ensure:  " + _clean_latex_inline(aln[7:]))
                    elif aln.startswith("\\State"):
                        alg_lines.append(f"{step:2d}. " + _clean_latex_inline(aln[6:]))
                        step += 1
                    elif aln.startswith("\\ForAll{"):
                        cond = _clean_latex_inline(aln[8:-1])
                        alg_lines.append(f"{step:2d}. FOR ALL {cond} DO")
                        step += 1
                    elif aln.startswith("\\If{"):
                        cond = _clean_latex_inline(aln[4:-1])
                        alg_lines.append(f"{step:2d}.   IF {cond} THEN")
                        step += 1
                    elif aln.startswith("\\ElsIf{"):
                        cond = _clean_latex_inline(aln[7:-1])
                        alg_lines.append(f"{step:2d}.   ELSE IF {cond} THEN")
                        step += 1
                    elif aln.startswith("\\Else"):
                        alg_lines.append(f"{step:2d}.   ELSE")
                        step += 1
                    elif aln.startswith("\\EndIf") or aln.startswith("\\EndFor"):
                        alg_lines.append("      END")
                _add_algorithm_box(doc, alg_title, alg_lines)
                continue

            # Table / Longtable block
            if ln.startswith("\\begin{table}") or ln.startswith("\\begin{longtable}") or ln.startswith("\\begin{tabular"):
                end_tag = "\\end{table}" if ln.startswith("\\begin{table}") else ("\\end{longtable}" if ln.startswith("\\begin{longtable}") else "\\end{tabularx}")
                if ln.startswith("\\begin{tabular}"):
                    end_tag = "\\end{tabular}"
                tbl_buf = []
                cap = None
                while i < len(lines):
                    tln = lines[i].strip()
                    i += 1
                    if tln.startswith("\\caption{"):
                        tbl_num += 1
                        raw_cap = _clean_latex_inline(tln[9:].rstrip("} \\"))
                        cap = f"Table {tbl_num}: {raw_cap}"
                    if tln.startswith(end_tag):
                        break
                    tbl_buf.append(tln)
                headers, rows = _parse_latex_table_rows("\n".join(tbl_buf))
                if headers:
                    _add_table(doc, headers, rows, caption=cap)
                continue

            # Equation / Align block
            if ln.startswith("\\begin{equation}") or ln.startswith("\\begin{align}"):
                end_eq = "\\end{equation}" if "equation" in ln else "\\end{align}"
                eq_lines = []
                while i < len(lines):
                    eln = lines[i].strip()
                    i += 1
                    if eln.startswith(end_eq):
                        break
                    eq_lines.append(_clean_latex_inline(eln.replace("\\\\", "")))
                eq_text = "   |   ".join([e for e in eq_lines if e])
                if eq_text:
                    _add_styled_paragraph(doc, eq_text, size_pt=11.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
                continue

            # TikZ Figure placeholder
            if ln.startswith("\\begin{figure}"):
                cap = "Figure: System Architecture"
                while i < len(lines):
                    fln = lines[i].strip()
                    i += 1
                    if fln.startswith("\\caption{"):
                        cap = "Figure: " + _clean_latex_inline(fln[9:-1])
                    if fln.startswith("\\end{figure}"):
                        break
                _add_styled_paragraph(doc, f"[{cap} — Insert architecture diagram / system screenshot here]", size_pt=11, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
                continue

            # Bibliography
            if ln.startswith("\\begin{thebibliography}") or ln.startswith("\\end{thebibliography}"):
                continue
            if ln.startswith("\\bibitem{"):
                ref_lines = []
                while i < len(lines) and not lines[i].strip().startswith("\\bibitem{") and not lines[i].strip().startswith("\\end{thebibliography}"):
                    ref_lines.append(lines[i].strip())
                    i += 1
                _add_styled_paragraph(doc, "• " + _clean_latex_inline(" ".join(ref_lines)), size_pt=11.5, space_after=4)
                continue

            # List items
            if ln in ("\\begin{itemize}", "\\end{itemize}", "\\begin{enumerate}", "\\end{enumerate}"):
                continue
            if ln.startswith("\\item "):
                _add_styled_paragraph(doc, "• " + _clean_latex_inline(ln[6:]), size_pt=12, space_after=4)
                continue

            # Regular paragraph line accumulation
            para_lines = [ln]
            while i < len(lines):
                nxt = lines[i].strip()
                if not nxt or nxt.startswith("\\chapter") or nxt.startswith("\\section") or nxt.startswith("\\subsection") or nxt.startswith("\\begin{") or nxt.startswith("\\item ") or nxt.startswith("\\end{"):
                    break
                para_lines.append(nxt)
                i += 1
            clean_p = _clean_latex_inline(" ".join(para_lines))
            if clean_p:
                _add_styled_paragraph(doc, clean_p, size_pt=12, space_after=6)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"Generated {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    build_docx(base / "chapters", base / "RoadEye_Final_Report.docx")
