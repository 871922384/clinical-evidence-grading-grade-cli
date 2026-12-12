"""Deterministic, dependency-free SVG Summary of Findings card.

Every coordinate is an integer, every number is rounded before formatting, and
no timestamps or random identifiers are written, so the same input always
produces a byte-identical file.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from .sof import SofTable

__all__ = ["render_svg", "wrap_text"]

WIDTH = 1360
MARGIN = 24
TITLE_H = 150
HEADER_H = 46
ROW_H = 66
FOOTNOTE_HEADER = 30
FOOTNOTE_LINE = 16
BOTTOM_PAD = 20

INK = "#1f2933"
MUTED = "#5b6770"
RULE = "#c7cdd2"
LIGHT_RULE = "#e3e7ea"
BAND = "#f7f9fa"
CARD = "#ffffff"

FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"

COL_OUTCOME = 24
COL_PARTICIPANTS = 322
COL_RELATIVE = 470
COL_ASSUMED = 660
COL_CORRESPONDING = 840
COL_ABSOLUTE = 990
COL_NNT = 1010
COL_CERTAINTY = 1152
BADGE_W = 180
BADGE_H = 30

HEADERS = {
    "en": [
        ("Outcome", COL_OUTCOME, "start"),
        ("Participants\n(studies)", COL_PARTICIPANTS, "start"),
        ("Relative effect\n(95% CI)", COL_RELATIVE, "start"),
        ("Risk with\ncontrol", COL_ASSUMED, "end"),
        ("Risk with intervention\n(95% CI, per 1,000)", COL_CORRESPONDING, "end"),
        ("Absolute effect\n(per 1,000)", COL_ABSOLUTE, "end"),
        ("NNTB / NNTH", COL_NNT, "start"),
        ("Certainty of\nevidence", COL_CERTAINTY, "start"),
    ],
    "zh": [
        ("结局指标", COL_OUTCOME, "start"),
        ("例数\n（研究数）", COL_PARTICIPANTS, "start"),
        ("相对效应\n（95% CI）", COL_RELATIVE, "start"),
        ("对照组风险", COL_ASSUMED, "end"),
        ("干预组风险\n（95% CI，每千人）", COL_CORRESPONDING, "end"),
        ("绝对效应\n（每千人）", COL_ABSOLUTE, "end"),
        ("NNTB / NNTH", COL_NNT, "start"),
        ("证据质量", COL_CERTAINTY, "start"),
    ],
}

_SUBTITLE = {
    "en": "Absolute effects per 1,000 people, GRADE certainty and audit-ready footnotes",
    "zh": "每千人绝对效应、GRADE 证据质量与可审计脚注",
}


def _esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def _q(value) -> float:
    return float(f"{float(value):.12g}")


def _num(value, digits: int = 2) -> str:
    return f"{_q(value):.{digits}f}"


def wrap_text(text: str, width: int, max_lines: int = 2) -> list[str]:
    """Deterministic greedy word wrap with an ellipsis when truncated."""
    words = str(text).split()
    if not words:
        return [""]
    lines: list[str] = []
    current = ""
    index = 0
    while index < len(words) and len(lines) < max_lines:
        word = words[index]
        candidate = word if not current else f"{current} {word}"
        if len(candidate) <= width or not current:
            current = candidate
            index += 1
        else:
            lines.append(current)
            current = ""
    if index < len(words):
        if current:
            lines.append(current)
            current = ""
        last = lines[-1]
        if len(last) > width - 1:
            last = last[: width - 1]
        lines[-1] = last.rstrip() + "\u2026"
    elif current:
        lines.append(current)
    return lines


def _split_ci(text: str) -> tuple[str, str]:
    """Split ``NNTB 27 (16 to 130)`` into a value line and a CI line."""
    if "(" in text and text.endswith(")"):
        head, tail = text.split("(", 1)
        return head.strip(), "(" + tail.strip()
    return text, ""


def _certainty_badge(level: dict, x: int, y: int) -> list[str]:
    color = level["color"]
    label = f"{level['label']} {level['symbols']}"
    return [
        f'<rect x="{x}" y="{y}" width="{BADGE_W}" height="{BADGE_H}" rx="15" '
        f'fill="{color}" />',
        f'<text x="{x + BADGE_W / 2:.1f}" y="{y + 19.5:.1f}" fill="#ffffff" '
        f'font-family="{FONT}" font-size="12.5" font-weight="600" '
        f'text-anchor="middle">{_esc(label)}</text>',
    ]


def render_svg(sof: "SofTable", lang: str = "en") -> str:
    """Render a publication-style SVG SoF card with fully deterministic output."""
    lang = lang if lang in HEADERS else "en"
    headers = HEADERS[lang]
    reviews = sof.review

    counts = {"High": 0, "Moderate": 0, "Low": 0, "Very Low": 0}
    for outcome in sof.outcomes:
        counts[outcome["certainty"]["label"]] += 1
    n_outcomes = len(sof.outcomes)
    summary = f"{n_outcomes} outcomes"
    for key in ("High", "Moderate", "Low", "Very Low"):
        if counts[key]:
            summary += f" \u00b7 {counts[key]} {key}"

    note_lines: list[str] = []
    for note in sof.footnotes:
        wrapped = wrap_text(f"{note['number']}. {note['text']}", 148, max_lines=3)
        note_lines.extend(wrapped)

    notes_block = 8 if not sof.footnotes else FOOTNOTE_HEADER + len(note_lines) * FOOTNOTE_LINE
    height = TITLE_H + HEADER_H + len(sof.outcomes) * ROW_H + notes_block + BOTTOM_PAD

    out: list[str] = []
    out.append('<?xml version="1.0" encoding="UTF-8"?>')
    out.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" '
        f'aria-label="GRADE Summary of Findings table">'
    )
    out.append(f'<rect x="0" y="0" width="{WIDTH}" height="{height}" fill="{CARD}" />')
    out.append(
        f'<rect x="0" y="0" width="{WIDTH}" height="6" fill="#1b6b3a" />'
    )

    # Title block
    out.append(
        f'<text x="{MARGIN}" y="38" fill="{MUTED}" font-family="{FONT}" font-size="10.5" '
        f'font-weight="600" letter-spacing="1.6">GRADE SUMMARY OF FINDINGS</text>'
    )
    title_lines = wrap_text(reviews.get("title") or "GRADE Summary of Findings", 62, max_lines=2)
    for i, line in enumerate(title_lines):
        out.append(
            f'<text x="{MARGIN}" y="{70 + i * 26}" fill="{INK}" font-family="{FONT}" '
            f'font-size="22" font-weight="700">{_esc(line)}</text>'
        )
    subtitle_y = 70 + (len(title_lines) - 1) * 26 + 26
    out.append(
        f'<text x="{MARGIN}" y="{subtitle_y}" fill="{MUTED}" font-family="{FONT}" '
        f'font-size="11.5">{_esc(_SUBTITLE[lang])}</text>'
    )
    out.append(
        f'<text x="{WIDTH - MARGIN}" y="38" fill="{MUTED}" font-family="{FONT}" '
        f'font-size="10.5" text-anchor="end">{_esc(summary)}</text>'
    )
    pill_w = 148
    out.append(
        f'<rect x="{WIDTH - MARGIN - pill_w}" y="54" width="{pill_w}" height="22" rx="11" '
        f'fill="#eef2f4" />'
    )
    out.append(
        f'<text x="{WIDTH - MARGIN - pill_w / 2:.1f}" y="69" fill="{MUTED}" '
        f'font-family="{FONT}" font-size="9.5" font-weight="600" '
        f'text-anchor="middle">SYNTHETIC DEMO</text>'
    )

    # Header row
    header_top = TITLE_H
    out.append(
        f'<rect x="{MARGIN}" y="{header_top}" width="{WIDTH - 2 * MARGIN}" height="{HEADER_H}" '
        f'fill="{BAND}" />'
    )
    for label, x, anchor in headers:
        lines = label.split("\n")
        for i, line in enumerate(lines):
            out.append(
                f'<text x="{x}" y="{header_top + 19 + i * 14}" fill="{MUTED}" '
                f'font-family="{FONT}" font-size="9.5" font-weight="600" '
                f'text-anchor="{anchor}" letter-spacing="0.4">{_esc(line.upper() if lang == "en" else line)}</text>'
            )
    out.append(
        f'<line x1="{MARGIN}" y1="{header_top + HEADER_H}" x2="{WIDTH - MARGIN}" '
        f'y2="{header_top + HEADER_H}" stroke="{RULE}" stroke-width="1.5" />'
    )

    # Data rows
    for index, outcome in enumerate(sof.outcomes):
        top = header_top + HEADER_H + index * ROW_H
        if index % 2 == 1:
            out.append(
                f'<rect x="{MARGIN}" y="{top}" width="{WIDTH - 2 * MARGIN}" height="{ROW_H}" '
                f'fill="#fbfcfc" />'
            )
        baseline = top + 26
        sub_baseline = top + 44

        name_lines = wrap_text(outcome["name"], 36, max_lines=2)
        for i, line in enumerate(name_lines):
            out.append(
                f'<text x="{COL_OUTCOME}" y="{baseline + i * 15}" fill="{INK}" '
                f'font-family="{FONT}" font-size="12" font-weight="600">{_esc(line)}</text>'
            )

        participants = "\u2014" if outcome.get("participants") is None else f"{outcome['participants']:,}"
        design = "RCT" if outcome["design"] == "rct" else "Observational"
        detail_bits = []
        if outcome.get("studies") is not None:
            detail_bits.append(f"{outcome['studies']} studies")
        detail_bits.append(design)
        detail = " \u00b7 ".join(detail_bits)
        out.append(
            f'<text x="{COL_PARTICIPANTS}" y="{baseline}" fill="{INK}" '
            f'font-family="{FONT}" font-size="11.5">{_esc(participants)}</text>'
        )
        out.append(
            f'<text x="{COL_PARTICIPANTS}" y="{sub_baseline}" fill="{MUTED}" '
            f'font-family="{FONT}" font-size="9.5">{_esc(detail)}</text>'
        )

        rel = outcome["relative"]
        out.append(
            f'<text x="{COL_RELATIVE}" y="{baseline}" fill="{INK}" '
            f'font-family="{FONT}" font-size="11.5">{_esc(rel["measure"])} {_num(rel["effect"])}</text>'
        )
        out.append(
            f'<text x="{COL_RELATIVE}" y="{sub_baseline}" fill="{MUTED}" '
            f'font-family="{FONT}" font-size="10">({_num(rel["ci_low"])} to {_num(rel["ci_high"])})</text>'
        )

        block = outcome.get("per_1000")
        if block:
            out.append(
                f'<text x="{COL_ASSUMED}" y="{baseline}" fill="{INK}" text-anchor="end" '
                f'font-family="{FONT}" font-size="11.5">{block["control"]}</text>'
            )
            out.append(
                f'<text x="{COL_CORRESPONDING}" y="{baseline}" fill="{INK}" text-anchor="end" '
                f'font-family="{FONT}" font-size="11.5">{block["intervention"]}</text>'
            )
            out.append(
                f'<text x="{COL_CORRESPONDING}" y="{sub_baseline}" fill="{MUTED}" text-anchor="end" '
                f'font-family="{FONT}" font-size="10">({block["ci_low"]} to {block["ci_high"]})</text>'
            )
            out.append(
                f'<text x="{COL_ABSOLUTE}" y="{baseline}" fill="{INK}" text-anchor="end" '
                f'font-family="{FONT}" font-size="11.5">{block["ard"]}</text>'
            )
            out.append(
                f'<text x="{COL_ABSOLUTE}" y="{sub_baseline}" fill="{MUTED}" text-anchor="end" '
                f'font-family="{FONT}" font-size="10">({block["ard_ci_low"]} to {block["ard_ci_high"]})</text>'
            )
        else:
            for x in (COL_ASSUMED, COL_CORRESPONDING, COL_ABSOLUTE):
                out.append(
                    f'<text x="{x}" y="{baseline}" fill="{MUTED}" text-anchor="end" '
                    f'font-family="{FONT}" font-size="11.5">\u2014</text>'
                )

        nnt_head, nnt_ci = _split_ci(outcome["nnt"].get("text") or "\u2014")
        for i, line in enumerate(wrap_text(nnt_head, 24, 2)):
            out.append(
                f'<text x="{COL_NNT}" y="{baseline + i * 15}" fill="{INK}" '
                f'font-family="{FONT}" font-size="11">{_esc(line)}</text>'
            )
        if nnt_ci:
            out.append(
                f'<text x="{COL_NNT}" y="{sub_baseline}" fill="{MUTED}" '
                f'font-family="{FONT}" font-size="10">{_esc(nnt_ci)}</text>'
            )

        out.extend(_certainty_badge(outcome["certainty"], COL_CERTAINTY, top + 18))

        if index < len(sof.outcomes) - 1:
            out.append(
                f'<line x1="{MARGIN}" y1="{top + ROW_H}" x2="{WIDTH - MARGIN}" '
                f'y2="{top + ROW_H}" stroke="{LIGHT_RULE}" stroke-width="1" />'
            )

    table_bottom = header_top + HEADER_H + len(sof.outcomes) * ROW_H
    out.append(
        f'<line x1="{MARGIN}" y1="{table_bottom}" x2="{WIDTH - MARGIN}" y2="{table_bottom}" '
        f'stroke="{INK}" stroke-width="1.75" />'
    )

    # Footnotes
    if sof.footnotes:
        y = table_bottom + 24
        out.append(
            f'<text x="{MARGIN}" y="{y}" fill="{MUTED}" font-family="{FONT}" '
            f'font-size="10" font-weight="700" letter-spacing="1.2">FOOTNOTES</text>'
        )
        y += FOOTNOTE_LINE
        for line in note_lines:
            out.append(
                f'<text x="{MARGIN}" y="{y}" fill="{MUTED}" font-family="{FONT}" '
                f'font-size="10.5">{_esc(line)}</text>'
            )
            y += FOOTNOTE_LINE

    out.append("</svg>")
    out.append("")
    return "\n".join(out)
