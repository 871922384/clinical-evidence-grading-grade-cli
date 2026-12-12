"""Publication formatters: Markdown, LaTeX booktabs, Word HTML, CSV and JSON."""

from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING

from .absolute_risk import BINARY_MEASURES, CONTINUOUS_MEASURES

if TYPE_CHECKING:  # pragma: no cover
    from .sof import SofTable

__all__ = [
    "LABELS",
    "markdown_table",
    "latex_table",
    "word_html",
    "csv_export",
    "json_export",
    "text_summary",
    "FORMATS",
]

FORMATS = ("md", "latex", "html", "csv", "json", "svg")

LABELS = {
    "en": {
        "outcome": "Outcome",
        "participants": "Participants (studies)",
        "relative": "Relative effect (95% CI)",
        "assumed": "Risk with control (per 1,000)",
        "corresponding": "Risk with intervention (95% CI, per 1,000)",
        "absolute": "Absolute effect (per 1,000)",
        "nnt": "NNTB / NNTH",
        "certainty": "Certainty of evidence",
        "footnotes": "Footnotes",
        "caption": "GRADE Summary of Findings",
        "no_data": "\u2014",
        "population": "Population",
        "intervention": "Intervention",
        "comparator": "Comparator",
        "synthetic": "Synthetic demonstration data only; no patient records.",
    },
    "zh": {
        "outcome": "结局指标",
        "participants": "例数（研究数）",
        "relative": "相对效应（95% CI）",
        "assumed": "对照组风险（每 1,000 例）",
        "corresponding": "干预组风险（95% CI，每 1,000 例）",
        "absolute": "绝对效应（每 1,000 例）",
        "nnt": "NNTB / NNTH",
        "certainty": "证据质量",
        "footnotes": "脚注",
        "caption": "GRADE 证据概要表",
        "no_data": "\u2014",
        "population": "人群",
        "intervention": "干预",
        "comparator": "对照",
        "synthetic": "仅为合成演示数据，不含患者记录。",
    },
}


def _labels(lang: str) -> dict:
    return LABELS.get(lang, LABELS["en"])


def _f(value, digits: int = 2) -> str:
    if value is None:
        return "\u2014"
    return f"{value:.{digits}f}"


def relative_text(outcome: dict) -> str:
    rel = outcome["relative"]
    measure = rel["measure"]
    if measure in CONTINUOUS_MEASURES:
        unit = f" {rel['unit']}" if rel.get("unit") else ""
        return f"{measure} {_f(rel['effect'])} ({_f(rel['ci_low'])} to {_f(rel['ci_high'])}){unit}"
    return f"{measure} {_f(rel['effect'])} ({_f(rel['ci_low'])} to {_f(rel['ci_high'])})"


def certainty_text(outcome: dict, marker: str = "sup") -> str:
    level = outcome["certainty"]
    numbers = outcome.get("footnote_numbers") or []
    suffix = ""
    if numbers:
        joined = ",".join(str(n) for n in numbers)
        if marker == "sup":
            suffix = f"<sup>{joined}</sup>"
        elif marker == "latex":
            suffix = "\\textsuperscript{" + joined + "}"
        elif marker == "plain":
            suffix = f"[{joined}]"
    return f"{level['label']} {level['symbols']}{suffix}"


def _participants_text(outcome: dict) -> str:
    parts = []
    if outcome.get("participants") is not None:
        parts.append(f"n = {outcome['participants']:,}")
    if outcome.get("studies") is not None:
        parts.append(f"{outcome['studies']} studies")
    if not parts:
        parts.append("\u2014")
    return "; ".join(parts)


def _assumed_text(outcome: dict) -> str:
    block = outcome.get("per_1000")
    return "\u2014" if block is None else str(block["control"])


def _corresponding_text(outcome: dict) -> str:
    block = outcome.get("per_1000")
    if block is None:
        return "\u2014"
    return f"{block['intervention']} ({block['ci_low']} to {block['ci_high']})"


def _absolute_text(outcome: dict) -> str:
    block = outcome.get("per_1000")
    if block is None:
        return "\u2014"
    return f"{block['ard']} ({block['ard_ci_low']} to {block['ard_ci_high']})"


def _nnt_text(outcome: dict) -> str:
    nnt = outcome.get("nnt") or {}
    return nnt.get("text") or "\u2014"


def _escape_md(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def markdown_table(sof: "SofTable", lang: str = "en") -> str:
    """GitHub-flavoured Markdown SoF table with numbered footnotes."""
    lab = _labels(lang)
    lines = []
    title = sof.review.get("title") or lab["caption"]
    lines.append(f"### {title}")
    lines.append("")
    context = []
    for key in ("population", "intervention", "comparison"):
        if sof.review.get(key):
            heading = lab["comparator"] if key == "comparison" else lab.get(key, key.title())
            context.append(f"**{heading}:** {sof.review[key]}")
    if context:
        lines.append("  \n".join(context))
        lines.append("")
    header = (
        f"| {lab['outcome']} | {lab['participants']} | {lab['relative']} | "
        f"{lab['assumed']} | {lab['corresponding']} | {lab['absolute']} | "
        f"{lab['nnt']} | {lab['certainty']} |"
    )
    divider = "|" + "|".join([" --- "] * 8) + "|"
    lines.append(header)
    lines.append(divider)
    for outcome in sof.outcomes:
        row = [
            _escape_md(outcome["name"]),
            _participants_text(outcome),
            _escape_md(relative_text(outcome)),
            _assumed_text(outcome),
            _corresponding_text(outcome),
            _absolute_text(outcome),
            _escape_md(_nnt_text(outcome)),
            certainty_text(outcome, "sup"),
        ]
        lines.append("| " + " | ".join(row) + " |")
    if sof.footnotes:
        lines.append("")
        lines.append(f"**{lab['footnotes']}**")
        lines.append("")
        for note in sof.footnotes:
            text = _escape_md(note["text"])
            lines.append(f"{note['number']}. {text}")
    lines.append("")
    lines.append(f"> {lab['synthetic']}")
    lines.append("")
    return "\n".join(lines)


_LATEX_SPECIAL = {
    "\\": "\\textbackslash{}",
    "&": "\\&",
    "%": "\\%",
    "$": "\\$",
    "#": "\\#",
    "_": "\\_",
    "{": "\\{",
    "}": "\\}",
    "~": "\\textasciitilde{}",
    "^": "\\textasciicircum{}",
    "\u2014": "--",
    "\u2013": "--",
    "\u2019": "'",
    "\u2212": "-",
    "\u221e": "@@INFINITY@@",
}


def _latex_escape(text: str) -> str:
    escaped = "".join(_LATEX_SPECIAL.get(char, char) for char in str(text))
    return escaped.replace("@@INFINITY@@", "$\\infty$")


def _latex_certainty(outcome: dict) -> str:
    level = outcome["certainty"]
    filled = level["score"]
    body = "$" + "\\oplus" * filled + "\\bigcirc" * (4 - filled) + "$"
    numbers = outcome.get("footnote_numbers") or []
    if numbers:
        body += "\\textsuperscript{" + ",".join(str(n) for n in numbers) + "}"
    return f"{level['label']} {body}"


def _latex_stack(main: str, sub: str = "") -> str:
    if not sub:
        return _latex_escape(main)
    return "\\shortstack[l]{" + _latex_escape(main) + "\\\\" + _latex_escape(sub) + "}"


def _latex_split_cell(text: str) -> tuple[str, str]:
    if "(" in text and text.endswith(")"):
        head, tail = text.split("(", 1)
        return head.strip(), "(" + tail.strip()
    return text, ""


def latex_table(sof: "SofTable", lang: str = "en") -> str:
    """LaTeX ``booktabs`` table sized to the text width via ``graphicx``."""
    lab = _labels(lang)
    title = _latex_escape(sof.review.get("title") or lab["caption"])
    lines = [
        "% Requires: \\usepackage{booktabs,graphicx}",
        "\\begin{table}[htbp]",
        "\\centering",
        "\\small",
        "\\renewcommand{\\arraystretch}{1.2}",
        f"\\caption{{{title}}}",
        "\\label{tab:grade-sof}",
        "\\resizebox{\\textwidth}{!}{%",
        "\\begin{tabular}{@{}p{4.6cm}lrlllll@{}}",
        "\\toprule",
        " & ".join(
            f"\\textbf{{{_latex_escape(label)}}}"
            for label in (
                lab["outcome"],
                "N (studies)",
                lab["relative"],
                "Control risk",
                lab["corresponding"],
                "Absolute effect",
                lab["nnt"],
                "Certainty",
            )
        )
        + " \\\\",
        "\\midrule",
    ]
    for outcome in sof.outcomes:
        participants = "\u2014" if outcome.get("participants") is None else f"{outcome['participants']:,}"
        studies = "" if outcome.get("studies") is None else f"{outcome['studies']} studies"
        rel_main, rel_sub = _latex_split_cell(relative_text(outcome))
        nnt_main, nnt_sub = _latex_split_cell(_nnt_text(outcome))
        block = outcome.get("per_1000")
        if block:
            control = str(block["control"])
            inter_main, inter_sub = str(block["intervention"]), f"({block['ci_low']} to {block['ci_high']})"
            abs_main, abs_sub = str(block["ard"]), f"({block['ard_ci_low']} to {block['ard_ci_high']})"
        else:
            control = "--"
            inter_main, inter_sub = "--", ""
            abs_main, abs_sub = "--", ""
        level = outcome["certainty"]
        filled = level["score"]
        symbols = "$" + "\\oplus" * filled + "\\bigcirc" * (4 - filled) + "$"
        numbers = outcome.get("footnote_numbers") or []
        marker = "\\textsuperscript{" + ",".join(str(n) for n in numbers) + "}" if numbers else ""
        row = [
            _latex_escape(outcome["name"]),
            _latex_stack(participants, studies),
            _latex_stack(rel_main, rel_sub),
            control,
            _latex_stack(inter_main, inter_sub),
            _latex_stack(abs_main, abs_sub),
            _latex_stack(nnt_main, nnt_sub),
            _latex_escape(level["label"]) + " " + symbols + marker,
        ]
        lines.append(" & ".join(row) + " \\\\")
    lines.append("\\bottomrule")
    lines.append("\\end{tabular}}")
    if sof.footnotes:
        lines.append("\\begin{flushleft}")
        lines.append("\\footnotesize")
        for note in sof.footnotes:
            lines.append(f"\\textsuperscript{{{note['number']}}} {_latex_escape(note['text'])}\\\\")
        lines.append("\\end{flushleft}")
    lines.append(
        "\\par\\footnotesize\\textit{" + _latex_escape(lab["synthetic"]) + "}"
    )
    lines.append("\\end{table}")
    lines.append("")
    return "\n".join(lines)


def _html_escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


_HTML_STYLE = """
  body { font-family: Calibri, "Segoe UI", Arial, sans-serif; font-size: 10pt; color: #1f2933; }
  table.grade-sof { border-collapse: collapse; width: 100%; table-layout: fixed; margin: 8pt 0 10pt 0; }
  table.grade-sof th, table.grade-sof td {
    border: none; padding: 5pt 6pt; vertical-align: top; text-align: left; font-size: 9pt;
  }
  table.grade-sof thead th {
    border-top: 2.25pt solid #000; border-bottom: 1pt solid #000;
    background: #f4f6f8; font-weight: bold;
  }
  table.grade-sof tbody tr:last-child td { border-bottom: 2.25pt solid #000; }
  td.num, th.num { text-align: right; }
  td.sub, span.sub { color: #5b6770; font-size: 8.5pt; }
  .certainty { white-space: nowrap; font-weight: bold; }
  .notes { font-size: 8.5pt; color: #333; margin-top: 4pt; }
  .notes p { margin: 2pt 0; }
  .synthetic { font-size: 8pt; color: #666; font-style: italic; }
  h2 { font-size: 13pt; margin: 0 0 2pt 0; }
  .review-context { font-size: 9pt; color: #444; margin-bottom: 6pt; }
"""


def word_html(sof: "SofTable", lang: str = "en") -> str:
    """Standalone Word-friendly HTML three-line table (paste keeps formatting)."""
    lab = _labels(lang)
    title = _html_escape(sof.review.get("title") or lab["caption"])
    context_bits = []
    for key, heading in (
        ("population", lab["population"]),
        ("intervention", lab["intervention"]),
        ("comparison", lab["comparator"]),
    ):
        if sof.review.get(key):
            context_bits.append(f"<strong>{heading}:</strong> {_html_escape(sof.review[key])}")

    rows = []
    for outcome in sof.outcomes:
        participants = "\u2014" if outcome.get("participants") is None else f"{outcome['participants']:,}"
        studies = "" if outcome.get("studies") is None else f"{outcome['studies']} studies"
        rel = outcome["relative"]
        rel_head = f"{rel['measure']} {rel['effect']:.2f}"
        rel_sub = f"({rel['ci_low']:.2f} to {rel['ci_high']:.2f})"
        block = outcome.get("per_1000")
        if block:
            inter_head, inter_sub = str(block["intervention"]), f"({block['ci_low']} to {block['ci_high']})"
            abs_head, abs_sub = str(block["ard"]), f"({block['ard_ci_low']} to {block['ard_ci_high']})"
            control = str(block["control"])
        else:
            inter_head, inter_sub, abs_head, abs_sub, control = "\u2014", "", "\u2014", "", "\u2014"
        nnt = outcome["nnt"].get("text") or "\u2014"
        if "(" in nnt and nnt.endswith(")"):
            nnt_head, nnt_sub = nnt.split("(", 1)
            nnt_html = f"{_html_escape(nnt_head.strip())}<br><span class=\"sub\">({_html_escape(nnt_sub)}</span>"
        elif " to \u221e to " in nnt:
            nnt_head, nnt_tail = nnt.split(" to \u221e to ", 1)
            nnt_html = f"{_html_escape(nnt_head)} to \u221e<br>to {_html_escape(nnt_tail)}"
        else:
            nnt_html = _html_escape(nnt)
        rows.append(
            "      <tr>"
            f"<td>{_html_escape(outcome['name'])}</td>"
            f'<td class="num">{participants}<br><span class="sub">{_html_escape(studies)}</span></td>'
            f'<td class="num">{rel_head}<br><span class="sub">{rel_sub}</span></td>'
            f'<td class="num">{control}</td>'
            f'<td class="num">{inter_head}<br><span class="sub">{inter_sub}</span></td>'
            f'<td class="num">{abs_head}<br><span class="sub">{abs_sub}</span></td>'
            f"<td>{nnt_html}</td>"
            f'<td class="certainty">{certainty_text(outcome, "sup")}</td>'
            "</tr>"
        )
    notes = []
    for note in sof.footnotes:
        notes.append(
            f"      <p><sup>{note['number']}</sup> {_html_escape(note['text'])}</p>"
        )

    widths = ["18%", "12%", "13%", "9%", "12%", "10%", "14%", "12%"]
    header = "".join(
        f'<th scope="col" style="width:{width}" class="{cls}">{label}</th>'
        for width, cls, label in zip(
            widths,
            ("", "num", "num", "num", "num", "num", "", ""),
            (
                lab["outcome"],
                lab["participants"],
                lab["relative"],
                lab["assumed"],
                lab["corresponding"],
                lab["absolute"],
                lab["nnt"],
                lab["certainty"],
            ),
        )
    )

    return "\n".join(
        [
            "<!DOCTYPE html>",
            '<html lang="en">',
            "<head>",
            '<meta charset="utf-8">',
            f"<title>{title}</title>",
            "<style>" + _HTML_STYLE.strip("\n") + "</style>",
            "</head>",
            "<body>",
            f"  <h2>{title}</h2>",
            f'  <div class="review-context">{" &middot; ".join(context_bits)}</div>',
            '  <table class="grade-sof">',
            "    <colgroup>",
            "      " + "".join(f'<col style="width:{w}">' for w in widths),
            "    </colgroup>",
            "    <thead>",
            f"      <tr>{header}</tr>",
            "    </thead>",
            "    <tbody>",
            "\n".join(rows),
            "    </tbody>",
            "  </table>",
            '  <div class="notes">',
            "\n".join(notes),
            f'    <p class="synthetic">{_html_escape(lab["synthetic"])}</p>',
            "  </div>",
            "</body>",
            "</html>",
            "",
        ]
    )


def csv_export(sof: "SofTable") -> str:
    """Deterministic CSV export (LF line endings, RFC 4180 quoting)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "outcome_id",
            "outcome",
            "design",
            "measure",
            "effect",
            "ci_low",
            "ci_high",
            "acr",
            "studies",
            "participants",
            "risk_control_per_1000",
            "risk_intervention_per_1000",
            "risk_ci_low_per_1000",
            "risk_ci_high_per_1000",
            "ard_per_1000",
            "ard_ci_low_per_1000",
            "ard_ci_high_per_1000",
            "nnt_text",
            "nnt_kind",
            "certainty_score",
            "certainty_label",
            "certainty_symbols",
            "footnotes",
            "ois_required",
            "ois_available",
            "ois_reached",
        ]
    )
    for outcome in sof.outcomes:
        block = outcome.get("per_1000") or {}
        ois = outcome.get("ois") or {}
        writer.writerow(
            [
                outcome["id"],
                outcome["name"],
                outcome["design"],
                outcome["measure"],
                f"{outcome['relative']['effect']:.6f}",
                f"{outcome['relative']['ci_low']:.6f}",
                f"{outcome['relative']['ci_high']:.6f}",
                "" if outcome["risks"].get("acr") is None else f"{outcome['risks']['acr']:.6f}",
                "" if outcome.get("studies") is None else outcome["studies"],
                "" if outcome.get("participants") is None else outcome["participants"],
                block.get("control", ""),
                block.get("intervention", ""),
                block.get("ci_low", ""),
                block.get("ci_high", ""),
                block.get("ard", ""),
                block.get("ard_ci_low", ""),
                block.get("ard_ci_high", ""),
                outcome["nnt"].get("text", ""),
                outcome["nnt"].get("kind", ""),
                outcome["certainty"]["score"],
                outcome["certainty"]["label"],
                outcome["certainty"]["symbols"],
                ",".join(str(n) for n in outcome.get("footnote_numbers", [])),
                "" if not ois else ois["total_ceiling"],
                "" if not ois or ois.get("available") is None else ois["available"],
                "" if not ois or ois.get("reached") is None else ("yes" if ois["reached"] else "no"),
            ]
        )
    return buffer.getvalue()


def json_export(sof: "SofTable", indent: int = 2) -> str:
    """Deterministic, quantised JSON export."""
    return sof.to_json(indent=indent)


def text_summary(sof: "SofTable") -> str:
    """Plain-text rendering for terminals and agent logs."""
    lines = [sof.review.get("title") or "GRADE Summary of Findings", "=" * 72]
    for outcome in sof.outcomes:
        level = outcome["certainty"]
        lines.append("")
        lines.append(f"{outcome['name']} ({outcome['id']})")
        lines.append(f"  Design: {outcome['design']}   Studies: {outcome.get('studies', '-')}"
                     f"   Participants: {outcome.get('participants', '-')}")
        lines.append(f"  Relative effect: {relative_text(outcome)}")
        block = outcome.get("per_1000")
        if block:
            lines.append(
                f"  Risk per 1,000: control {block['control']} -> intervention "
                f"{block['intervention']} ({block['ci_low']} to {block['ci_high']})"
            )
            lines.append(
                f"  Absolute effect: {block['ard']} per 1,000 "
                f"({block['ard_ci_low']} to {block['ard_ci_high']})"
            )
            lines.append(f"  {outcome['nnt']['text']}")
        lines.append(f"  Certainty: {level['label']} {level['symbols']}")
        if outcome.get("ois"):
            lines.append(f"  {outcome['ois']['text']}")
    if sof.footnotes:
        lines.append("")
        lines.append("Footnotes")
        for note in sof.footnotes:
            lines.append(f"  {note['number']}. {note['text']}")
    return "\n".join(lines) + "\n"
