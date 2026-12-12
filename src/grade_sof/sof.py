"""Summary of Findings model: input loading, outcome analysis, footnote registry."""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

from .absolute_risk import (
    BINARY_MEASURES,
    CONTINUOUS_MEASURES,
    MEASURES,
    absolute_risk_difference,
    convert_absolute_risk,
    nnt_from_ard,
    ois_two_proportions,
    per_thousand,
)
from .grading import DOWNGRADE_DOMAINS, UPGRADE_DOMAINS, rate_certainty

__all__ = [
    "SCHEMA",
    "OutcomeSpec",
    "OutcomeResult",
    "SofTable",
    "FootnoteRegistry",
    "quantize",
    "load_source",
    "build_sof",
    "analyse_outcome",
]

SCHEMA = "grade-sof/1"

_REQUIRED = ("id", "name", "design", "measure", "effect", "ci_low", "ci_high")


def quantize(value: Any) -> Any:
    """Round a float to 12 significant digits; non-finite values become None.

    Cross-platform libm differences in ``pow`` and ``log`` can perturb the last
    bits of a float, which breaks byte-level determinism of JSON exports.  All
    serialised floats pass through this function so macOS, glibc and Windows
    produce identical files.
    """
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return float(f"{value:.12g}")
    if isinstance(value, dict):
        return {key: quantize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [quantize(item) for item in value]
    return value


def _as_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{name} must be numeric")
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        raise ValueError(f"{name} must be numeric")
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{name} must be numeric, got {value!r}") from None


def _as_int(value: Any, name: str, default: int | None = None) -> int | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    try:
        return int(float(str(value).strip())) if isinstance(value, str) else int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be an integer, got {value!r}") from None


def _as_bool(value: Any, name: str) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("true", "1", "yes", "y"):
        return True
    if text in ("false", "0", "no", "n", ""):
        return False
    raise ValueError(f"{name} must be a boolean, got {value!r}")


@dataclass
class OutcomeSpec:
    id: str
    name: str
    design: str
    measure: str
    effect: float
    ci_low: float
    ci_high: float
    acr: float | None = None
    studies: int | None = None
    participants: int | None = None
    downgrades: dict = field(default_factory=dict)
    upgrades: dict = field(default_factory=dict)
    reasons: dict = field(default_factory=dict)
    ois_p1: float | None = None
    ois_p2: float | None = None
    ois_alpha: float = 0.05
    ois_power: float = 0.80
    baseline_mean: float | None = None
    baseline_sd: float | None = None
    unit: str | None = None
    direction: str = "lower_is_benefit"
    allow_upgrades: bool | None = None
    comment: str | None = None


def _spec_from_mapping(data: Mapping[str, Any], index: int) -> OutcomeSpec:
    missing = [key for key in _REQUIRED if data.get(key) in (None, "")]
    if missing:
        raise ValueError(f"outcome #{index + 1} is missing fields: {', '.join(missing)}")
    measure = str(data["measure"]).strip().upper()
    if measure not in MEASURES:
        raise ValueError(f"outcome #{index + 1}: measure must be one of {MEASURES}, got {measure!r}")
    acr_value = data.get("acr")
    acr = None if acr_value in (None, "") else _as_float(acr_value, "acr")
    if measure in BINARY_MEASURES:
        if acr is None:
            raise ValueError(f"outcome #{index + 1}: acr is required for {measure}")
        if not 0.0 < acr < 1.0:
            raise ValueError(f"outcome #{index + 1}: acr must satisfy 0 < acr < 1")

    downgrades = data.get("downgrades") or {}
    upgrades = data.get("upgrades") or {}
    if not isinstance(downgrades, Mapping) or not isinstance(upgrades, Mapping):
        raise ValueError(f"outcome #{index + 1}: downgrades/upgrades must be objects")

    reasons = data.get("reasons") or {}
    if not isinstance(reasons, Mapping):
        raise ValueError(f"outcome #{index + 1}: reasons must be an object")
    reasons = {str(k): str(v) for k, v in reasons.items() if v}

    ois = data.get("ois") or {}
    if isinstance(ois, Mapping):
        ois_p1 = ois.get("p1", data.get("ois_p1"))
        ois_p2 = ois.get("p2", data.get("ois_p2"))
    else:
        ois_p1, ois_p2 = data.get("ois_p1"), data.get("ois_p2")

    allow = data.get("allow_upgrades")
    allow_upgrades = None if allow is None or allow == "" else _as_bool(allow, "allow_upgrades")

    direction = str(data.get("direction", "lower_is_benefit")).strip()
    if direction not in ("lower_is_benefit", "higher_is_benefit"):
        raise ValueError(
            f"outcome #{index + 1}: direction must be 'lower_is_benefit' or "
            f"'higher_is_benefit'"
        )

    return OutcomeSpec(
        id=str(data["id"]).strip(),
        name=str(data["name"]).strip(),
        design=str(data["design"]).strip().lower(),
        measure=measure,
        effect=_as_float(data["effect"], "effect"),
        ci_low=_as_float(data["ci_low"], "ci_low"),
        ci_high=_as_float(data["ci_high"], "ci_high"),
        acr=acr,
        studies=_as_int(data.get("studies"), "studies"),
        participants=_as_int(data.get("participants"), "participants"),
        downgrades={str(k): _as_int(v, f"downgrade {k}", 0) for k, v in downgrades.items()},
        upgrades={str(k): _as_int(v, f"upgrade {k}", 0) for k, v in upgrades.items()},
        reasons=reasons,
        ois_p1=None if ois_p1 in (None, "") else _as_float(ois_p1, "ois p1"),
        ois_p2=None if ois_p2 in (None, "") else _as_float(ois_p2, "ois p2"),
        ois_alpha=_as_float(data.get("ois_alpha", 0.05) or 0.05, "ois_alpha"),
        ois_power=_as_float(data.get("ois_power", 0.80) or 0.80, "ois_power"),
        baseline_mean=(
            None if data.get("baseline_mean") in (None, "") else _as_float(data["baseline_mean"], "baseline_mean")
        ),
        baseline_sd=(
            None if data.get("baseline_sd") in (None, "") else _as_float(data["baseline_sd"], "baseline_sd")
        ),
        unit=None if data.get("unit") in (None, "") else str(data["unit"]),
        direction=direction,
        allow_upgrades=allow_upgrades,
        comment=None if data.get("comment") in (None, "") else str(data["comment"]),
    )


def _read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError("top-level JSON must be an object")
    return payload


_CSV_DOMAIN_COLUMNS = {d: d for d in DOWNGRADE_DOMAINS + UPGRADE_DOMAINS}


def _read_csv(path: Path) -> dict:
    with path.open("r", encoding="utf-8", newline="") as handle:
        raw_lines = [line for line in handle if not line.lstrip().startswith("#")]
    reader = csv.DictReader(raw_lines)
    if not reader.fieldnames:
        raise ValueError("CSV input has no header row")
    outcomes = []
    for row in reader:
        if not any((value or "").strip() for value in row.values() if isinstance(value, str)):
            continue
        item: dict[str, Any] = {}
        for key, value in row.items():
            if key is None:
                continue
            clean = key.strip()
            if clean.startswith("reason_"):
                item.setdefault("reasons", {})[clean[len("reason_"):]] = value
            elif clean in _CSV_DOMAIN_COLUMNS:
                item.setdefault(
                    "downgrades" if clean in DOWNGRADE_DOMAINS else "upgrades", {}
                )[clean] = value
            else:
                item[clean] = value
        outcomes.append(item)

    review = {}
    for row in outcomes:
        for key in ("review_title", "review_population", "review_intervention", "review_comparison"):
            if row.get(key):
                review[key.replace("review_", "")] = row[key]
    return {
        "meta": {
            "schema": SCHEMA,
            "data_status": "synthetic_demo_only",
            "source_format": "csv",
        },
        "review": review,
        "outcomes": outcomes,
    }


def load_source(source: str | Path | Mapping[str, Any]) -> dict:
    """Load a SoF specification from JSON, CSV, a path, or an in-memory dict."""
    if isinstance(source, Mapping):
        return dict(source)
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"input not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".json":
        return _read_json(path)
    if suffix == ".csv":
        return _read_csv(path)
    raise ValueError(f"unsupported input format {suffix!r}; use .json or .csv")


class FootnoteRegistry:
    """Assigns global, stable footnote numbers and de-duplicates identical text."""

    def __init__(self) -> None:
        self._items: list[dict] = []
        self._index: dict[str, int] = {}

    def add(self, text: str, domains: Iterable[str], outcome_id: str) -> int:
        clean = " ".join(str(text).split())
        if clean in self._index:
            entry = self._items[self._index[clean] - 1]
            if outcome_id not in entry["outcome_ids"]:
                entry["outcome_ids"].append(outcome_id)
            return self._index[clean]
        number = len(self._items) + 1
        self._items.append(
            {
                "number": number,
                "text": clean,
                "domains": sorted({str(d) for d in domains}),
                "outcome_ids": [outcome_id],
            }
        )
        self._index[clean] = number
        return number

    def as_list(self) -> list[dict]:
        return [dict(item, outcome_ids=list(item["outcome_ids"])) for item in self._items]


def _per_thousand_block(risks: dict, diff: dict) -> dict | None:
    if risks["risk_intervention"] is None:
        return None
    return {
        "control": per_thousand(risks["risk_control"]),
        "intervention": per_thousand(risks["risk_intervention"]),
        "ci_low": per_thousand(risks["risk_ci_low"]),
        "ci_high": per_thousand(risks["risk_ci_high"]),
        "ard": per_thousand(diff["ard"]),
        "ard_ci_low": per_thousand(diff["ard_ci_low"]),
        "ard_ci_high": per_thousand(diff["ard_ci_high"]),
    }


def analyse_outcome(spec: OutcomeSpec, lang: str = "en") -> dict:
    """Compute risks, NNT, OIS and certainty for one outcome."""
    risks = convert_absolute_risk(spec.measure, spec.effect, spec.ci_low, spec.ci_high, spec.acr or 0.0)
    diff = absolute_risk_difference(risks)

    nnt = {"kind": "na", "text": "\u2014", "nntb": None, "nnth": None, "crosses_null": False}
    if diff["ard"] is not None:
        if spec.direction == "higher_is_benefit":
            nnt = nnt_from_ard(-diff["ard"], -diff["ard_ci_high"], -diff["ard_ci_low"])
            nnt["direction_applied"] = "higher_is_benefit"
        else:
            nnt = nnt_from_ard(diff["ard"], diff["ard_ci_low"], diff["ard_ci_high"])
            nnt["direction_applied"] = "lower_is_benefit"

    certainty = rate_certainty(
        spec.design,
        spec.downgrades,
        spec.upgrades,
        spec.reasons,
        allow_upgrades=spec.allow_upgrades,
        lang=lang,
    )

    ois = None
    if spec.ois_p1 is not None and spec.ois_p2 is not None:
        ois = ois_two_proportions(spec.ois_p1, spec.ois_p2, spec.ois_alpha, spec.ois_power)
        ois["available"] = spec.participants
        ois["reached"] = (
            None if spec.participants is None else spec.participants >= ois["total_ceiling"]
        )
        ois["text"] = _ois_text(ois, spec.participants, lang)
        certainty["footnotes"].append(
            {
                "domain": "imprecision",
                "kind": "note",
                "step": 0,
                "text": ois["text"],
            }
        )

    relative = {
        "measure": spec.measure,
        "effect": spec.effect,
        "ci_low": spec.ci_low,
        "ci_high": spec.ci_high,
    }
    if spec.measure in CONTINUOUS_MEASURES:
        relative["unit"] = spec.unit

    return {
        "id": spec.id,
        "name": spec.name,
        "design": spec.design,
        "measure": spec.measure,
        "studies": spec.studies,
        "participants": spec.participants,
        "unit": spec.unit,
        "baseline": (
            {"mean": spec.baseline_mean, "sd": spec.baseline_sd, "unit": spec.unit}
            if spec.baseline_mean is not None
            else None
        ),
        "relative": relative,
        "risks": risks,
        "difference": diff,
        "per_1000": _per_thousand_block(risks, diff),
        "nnt": nnt,
        "certainty": certainty,
        "ois": ois,
        "comment": spec.comment,
    }


def _ois_text(ois: dict, available: int | None, lang: str) -> str:
    alpha = f"{ois['alpha']:g}"
    power = f"{ois['power'] * 100:.0f}%"
    required = f"{ois['total_ceiling']:,}"
    if available is None:
        return (
            f"OIS check ({power} power, two-sided alpha {alpha}): "
            f"{required} participants required; the available sample size was not supplied."
        )
    verdict = "reached" if available >= ois["total_ceiling"] else "not reached"
    return (
        f"OIS check ({power} power, two-sided alpha {alpha}): "
        f"{required} participants required, {available:,} available - OIS {verdict}."
    )


@dataclass
class SofTable:
    review: Mapping[str, Any]
    outcomes: list[dict]
    footnotes: list[dict]
    meta: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self, *, include_meta: bool = True) -> dict:
        counts = {label: 0 for label in ("High", "Moderate", "Low", "Very Low")}
        for outcome in self.outcomes:
            counts[outcome["certainty"]["label"]] += 1
        payload: dict[str, Any] = {
            "schema": SCHEMA,
            "data_status": self.meta.get("data_status", "reviewer_supplied"),
            "review": dict(self.review),
            "outcomes": self.outcomes,
            "footnotes": self.footnotes,
            "summary": {
                "n_outcomes": len(self.outcomes),
                "certainty_counts": counts,
            },
        }
        if include_meta:
            payload["tool"] = self.meta.get("tool")
            payload["title"] = self.meta.get("title") or self.review.get("title")
        return quantize(payload)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent) + "\n"


def build_sof(
    source: str | Path | Mapping[str, Any],
    *,
    lang: str = "en",
    title: str | None = None,
) -> SofTable:
    """Build a complete Summary of Findings table from JSON, CSV or a mapping."""
    payload = load_source(source)
    outcomes_raw = payload.get("outcomes")
    if not isinstance(outcomes_raw, list) or not outcomes_raw:
        raise ValueError("input must contain a non-empty 'outcomes' array")

    review = payload.get("review") or {}
    if not isinstance(review, Mapping):
        raise ValueError("'review' must be an object")
    review = dict(review)
    if title:
        review["title"] = title
    if not review.get("title"):
        review["title"] = "GRADE Summary of Findings"

    registry = FootnoteRegistry()
    results: list[dict] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(outcomes_raw):
        if not isinstance(item, Mapping):
            raise ValueError(f"outcome #{index + 1} must be an object")
        spec = _spec_from_mapping(item, index)
        if spec.id in seen_ids:
            raise ValueError(f"duplicate outcome id: {spec.id!r}")
        seen_ids.add(spec.id)
        result = analyse_outcome(spec, lang=lang)
        numbers = [
            registry.add(note["text"], [note["domain"]], spec.id)
            for note in result["certainty"]["footnotes"]
        ]
        result["footnote_numbers"] = numbers
        results.append(result)

    meta = dict(payload.get("meta") or {})
    meta.setdefault("schema", SCHEMA)
    if title:
        meta["title"] = title
    return SofTable(review=review, outcomes=results, footnotes=registry.as_list(), meta=meta)
