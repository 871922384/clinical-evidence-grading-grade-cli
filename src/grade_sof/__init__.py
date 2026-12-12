"""GRADE certainty rating and Summary of Findings (SoF) tables, zero dependencies.

Public API::

    from grade_sof import build_sof, markdown_table, render_svg

    table = build_sof("data/grade_sof_demo.json")
    print(markdown_table(table))
"""

from __future__ import annotations

from .absolute_risk import (
    absolute_risk_difference,
    convert_absolute_risk,
    nnt_from_ard,
    nnt_text,
    ois_two_proportions,
    per_thousand,
    risk_from_hr,
    risk_from_or,
    risk_from_rr,
)
from .formatters import (
    csv_export,
    json_export,
    latex_table,
    markdown_table,
    text_summary,
    word_html,
)
from .grading import (
    CERTAINTY_LEVELS,
    DOWNGRADE_DOMAINS,
    UPGRADE_DOMAINS,
    rate_certainty,
)
from .sof import SCHEMA, SofTable, build_sof, load_source
from .svg_sof import render_svg

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "SCHEMA",
    "SofTable",
    "build_sof",
    "load_source",
    "CERTAINTY_LEVELS",
    "DOWNGRADE_DOMAINS",
    "UPGRADE_DOMAINS",
    "rate_certainty",
    "convert_absolute_risk",
    "absolute_risk_difference",
    "risk_from_rr",
    "risk_from_or",
    "risk_from_hr",
    "nnt_from_ard",
    "nnt_text",
    "per_thousand",
    "ois_two_proportions",
    "markdown_table",
    "latex_table",
    "word_html",
    "csv_export",
    "json_export",
    "text_summary",
    "render_svg",
]
