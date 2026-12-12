"""Command-line interface for GRADE certainty rating and SoF tables."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .absolute_risk import (
    CONTINUOUS_MEASURES,
    absolute_risk_difference,
    convert_absolute_risk,
    nnt_from_ard,
    ois_two_proportions,
    per_thousand,
)
from .formatters import (
    csv_export,
    json_export,
    latex_table,
    markdown_table,
    text_summary,
    word_html,
)
from .sof import build_sof, quantize
from .svg_sof import render_svg

__all__ = ["main", "build_parser"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grade-sof",
        description=(
            "GRADE certainty rating and Summary of Findings (SoF) tables. "
            "Zero third-party dependencies. All bundled data are synthetic."
        ),
    )
    parser.add_argument("--version", action="version", version=f"grade-sof {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sof = sub.add_parser("sof", help="render a multi-outcome GRADE Summary of Findings table")
    sof.add_argument("input", help="input .json or .csv SoF specification")
    sof.add_argument(
        "--format",
        default="md",
        choices=("md", "latex", "html", "csv", "json", "svg"),
        help="output format (default: md)",
    )
    sof.add_argument("--output", "-o", help="write to this file instead of stdout")
    sof.add_argument("--lang", default="en", choices=("en", "zh"), help="table language")
    sof.add_argument("--title", help="override the review title")

    risk = sub.add_parser("risk", help="convert one relative effect into absolute risks")
    risk.add_argument("--measure", required=True, choices=("or", "rr", "hr", "md", "smd"))
    risk.add_argument("--effect", type=float, required=True, help="point estimate")
    risk.add_argument("--ci-low", type=float, required=True, help="lower 95%% confidence bound")
    risk.add_argument("--ci-high", type=float, required=True, help="upper 95%% confidence bound")
    risk.add_argument("--acr", type=float, help="assumed control risk, 0 < ACR < 1")
    risk.add_argument(
        "--direction",
        default="lower_is_benefit",
        choices=("lower_is_benefit", "higher_is_benefit"),
        help="whether a lower event risk is beneficial (default: yes)",
    )
    risk.add_argument("--format", default="text", choices=("text", "json"))
    risk.add_argument("--output", "-o", help="write to this file instead of stdout")

    ois = sub.add_parser("ois", help="compute the Optimal Information Size for two proportions")
    ois.add_argument("--p1", type=float, required=True, help="control event risk")
    ois.add_argument("--p2", type=float, required=True, help="intervention event risk")
    ois.add_argument("--alpha", type=float, default=0.05, help="two-sided alpha (default 0.05)")
    ois.add_argument("--power", type=float, default=0.80, help="power (default 0.80)")
    ois.add_argument("--format", default="text", choices=("text", "json"))
    ois.add_argument("--output", "-o", help="write to this file instead of stdout")

    return parser


def _write(text: str, output: str | None) -> None:
    if output:
        path = Path(output)
        if path.parent and not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"wrote {path}", file=sys.stderr)
    else:
        sys.stdout.write(text)


def _risk_payload(args: argparse.Namespace) -> dict:
    measure = args.measure.upper()
    if measure in CONTINUOUS_MEASURES:
        payload = {
            "measure": measure,
            "effect": args.effect,
            "ci_low": args.ci_low,
            "ci_high": args.ci_high,
            "risk_control": None,
            "risk_intervention": None,
            "risk_ci_low": None,
            "risk_ci_high": None,
            "ard": None,
            "ard_ci_low": None,
            "ard_ci_high": None,
            "per_1000": None,
            "nnt": None,
        }
        return quantize(payload)

    if args.acr is None:
        raise ValueError("--acr is required for ratio measures (or, rr, hr)")
    if not 0.0 < args.acr < 1.0:
        raise ValueError("--acr must satisfy 0 < ACR < 1")

    risks = convert_absolute_risk(measure, args.effect, args.ci_low, args.ci_high, args.acr)
    diff = absolute_risk_difference(risks)
    if args.direction == "higher_is_benefit":
        nnt = nnt_from_ard(-diff["ard"], -diff["ard_ci_high"], -diff["ard_ci_low"])
    else:
        nnt = nnt_from_ard(diff["ard"], diff["ard_ci_low"], diff["ard_ci_high"])

    return quantize(
        {
            "measure": measure,
            "effect": args.effect,
            "ci_low": args.ci_low,
            "ci_high": args.ci_high,
            "acr": args.acr,
            "risk_control": risks["risk_control"],
            "risk_intervention": risks["risk_intervention"],
            "risk_ci_low": risks["risk_ci_low"],
            "risk_ci_high": risks["risk_ci_high"],
            "ard": diff["ard"],
            "ard_ci_low": diff["ard_ci_low"],
            "ard_ci_high": diff["ard_ci_high"],
            "per_1000": {
                "control": per_thousand(risks["risk_control"]),
                "intervention": per_thousand(risks["risk_intervention"]),
                "ci_low": per_thousand(risks["risk_ci_low"]),
                "ci_high": per_thousand(risks["risk_ci_high"]),
                "ard": per_thousand(diff["ard"]),
                "ard_ci_low": per_thousand(diff["ard_ci_low"]),
                "ard_ci_high": per_thousand(diff["ard_ci_high"]),
            },
            "nnt": nnt,
            "direction": args.direction,
        }
    )


def _risk_text(payload: dict) -> str:
    measure = payload["measure"]
    lines = [
        f"GRADE absolute-effect conversion - {measure} "
        f"{payload['effect']:.4g} (95% CI {payload['ci_low']:.4g} to {payload['ci_high']:.4g})"
    ]
    if payload["per_1000"] is None:
        lines.append("Continuous measure: absolute risks and NNT are not defined.")
        return "\n".join(lines) + "\n"
    block = payload["per_1000"]
    lines.append(f"Assumed control risk: {block['control']} per 1,000")
    lines.append(
        f"Corresponding intervention risk: {block['intervention']} per 1,000 "
        f"(95% CI {block['ci_low']} to {block['ci_high']})"
    )
    lines.append(
        f"Absolute risk difference: {block['ard']} per 1,000 "
        f"(95% CI {block['ard_ci_low']} to {block['ard_ci_high']})"
    )
    lines.append(payload["nnt"]["text"])
    return "\n".join(lines) + "\n"


def _ois_text(payload: dict) -> str:
    lines = [
        f"Optimal Information Size ({payload['power'] * 100:.0f}% power, "
        f"two-sided alpha {payload['alpha']:g})",
        f"p1 (control) = {payload['p1']:.4g}, p2 (intervention) = {payload['p2']:.4g}, "
        f"relative risk reduction = {payload['relative_risk_reduction'] * 100:.2f}%",
        f"n per group = {payload['n_per_group']:,.2f} (rounded up: {payload['n_per_group_ceiling']:,})",
        f"total OIS = {payload['total']:,.2f} (rounded up: {payload['total_ceiling']:,})",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "sof":
            table = build_sof(args.input, lang=args.lang, title=args.title)
            if args.format == "md":
                text = markdown_table(table, args.lang)
            elif args.format == "latex":
                text = latex_table(table, args.lang)
            elif args.format == "html":
                text = word_html(table, args.lang)
            elif args.format == "csv":
                text = csv_export(table)
            elif args.format == "json":
                text = json_export(table)
            elif args.format == "svg":
                text = render_svg(table, args.lang)
            else:  # pragma: no cover - argparse guards this
                raise ValueError(f"unsupported format {args.format!r}")
            _write(text, args.output)
            return 0

        if args.command == "risk":
            payload = _risk_payload(args)
            if args.format == "json":
                text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
            else:
                text = _risk_text(payload)
            _write(text, args.output)
            return 0

        if args.command == "ois":
            if not 0.0 < args.p1 < 1.0 or not 0.0 < args.p2 < 1.0:
                raise ValueError("--p1 and --p2 must satisfy 0 < p < 1")
            payload = quantize(ois_two_proportions(args.p1, args.p2, args.alpha, args.power))
            if args.format == "json":
                text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
            else:
                text = _ois_text(payload)
            _write(text, args.output)
            return 0

        parser.error(f"unknown command {args.command!r}")
        return 2
    except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
        print(f"grade-sof: error: {exc}", file=sys.stderr)
        return 1
    except BrokenPipeError:  # pragma: no cover - shell pipeline closed early
        return 0
