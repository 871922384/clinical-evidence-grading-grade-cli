"""GRADE certainty rating: five downgrade and three upgrade domains.

The engine implements the standard GRADE approach as described in the
BMJ/GRADE series and the Cochrane Handbook:

* randomised trials start at **High (4)**;
* observational studies start at **Low (2)**;
* five domains can downgrade by 1 (serious) or 2 (very serious):
  risk of bias, inconsistency, indirectness, imprecision, publication bias;
* three domains can upgrade observational evidence: large effect (+1/+2),
  dose-response (+1) and plausible confounding (+1);
* the final score is clamped to the 1-4 range.

Every applied domain produces an auditable footnote with a reviewer reason or
a standard methodological explanation.
"""

from __future__ import annotations

from typing import Mapping

__all__ = [
    "DESIGNS",
    "DOWNGRADE_DOMAINS",
    "UPGRADE_DOMAINS",
    "STEP_LEVELS",
    "CERTAINTY_LEVELS",
    "START_SCORE",
    "domain_label",
    "level_word",
    "rate_certainty",
    "symbols_for",
    "label_for",
]

DESIGNS = ("rct", "observational")
DOWNGRADE_DOMAINS = (
    "risk_of_bias",
    "inconsistency",
    "indirectness",
    "imprecision",
    "publication_bias",
)
UPGRADE_DOMAINS = ("large_effect", "dose_response", "plausible_confounding")

STEP_LEVELS = {
    "risk_of_bias": (0, 1, 2),
    "inconsistency": (0, 1, 2),
    "indirectness": (0, 1, 2),
    "imprecision": (0, 1, 2),
    "publication_bias": (0, 1, 2),
    "large_effect": (0, 1, 2),
    "dose_response": (0, 1),
    "plausible_confounding": (0, 1),
}

START_SCORE = {"rct": 4, "observational": 2}

CERTAINTY_LEVELS = {
    4: ("High", "⊕⊕⊕⊕", "#1b6b3a"),
    3: ("Moderate", "⊕⊕⊕◯", "#8a6100"),
    2: ("Low", "⊕⊕◯◯", "#a84b12"),
    1: ("Very Low", "⊕◯◯◯", "#8c1d1d"),
}

_LABELS = {
    "en": {
        "risk_of_bias": "Risk of bias",
        "inconsistency": "Inconsistency",
        "indirectness": "Indirectness",
        "imprecision": "Imprecision",
        "publication_bias": "Publication bias",
        "large_effect": "Large effect",
        "dose_response": "Dose-response gradient",
        "plausible_confounding": "Plausible confounding",
        "serious": "serious",
        "very serious": "very serious",
        "no": "no serious limitation",
        "capped": "Certainty capped at High (raw score {raw})",
        "floored": "Certainty floored at Very Low (raw score {raw})",
        "upgrade_ignored": (
            "Upgrading domains were not applied because at least one domain was "
            "rated very serious; a reviewer override requires allow_upgrades=true"
        ),
        "upgrade_rct": "Upgrading domains apply to observational evidence only",
        "nnt_ois": "OIS check",
    },
    "zh": {
        "risk_of_bias": "偏倚风险",
        "inconsistency": "不一致性",
        "indirectness": "间接性",
        "imprecision": "不精确性",
        "publication_bias": "发表偏倚",
        "large_effect": "大效应",
        "dose_response": "剂量-反应梯度",
        "plausible_confounding": "可能的混杂",
        "serious": "严重",
        "very serious": "非常严重",
        "no": "无严重问题",
        "capped": "证据质量已封顶为 High（原始得分 {raw}）",
        "floored": "证据质量已下限定为 Very Low（原始得分 {raw}）",
        "upgrade_ignored": (
            "因至少一个维度被评为非常严重，未应用升级维度；"
            "如需审核者覆盖，请设置 allow_upgrades=true"
        ),
        "upgrade_rct": "升级维度仅适用于观察性证据",
        "nnt_ois": "OIS 检核",
    },
}

_DEFAULT_TEXT = {
    "en": {
        "risk_of_bias": "limitations in randomisation, allocation concealment, blinding, or missing data",
        "inconsistency": "unexplained heterogeneity in effect direction or magnitude across studies",
        "indirectness": "differences in population, intervention, comparator, or outcome measurement",
        "imprecision": "wide confidence interval or few events relative to the optimal information size",
        "publication_bias": "suspected selective reporting or small-study effects",
        "large_effect": "large magnitude of effect, approximately RR > 2 or RR < 0.5",
        "dose_response": "gradient between dose or exposure and the magnitude of effect",
        "plausible_confounding": "plausible residual confounding would reduce the observed effect",
    },
    "zh": {
        "risk_of_bias": "随机化、分配隐藏、盲法或缺失数据处理存在局限",
        "inconsistency": "研究间效应方向或大小存在无法解释的异质性",
        "indirectness": "人群、干预、对照或结局测量与临床问题存在差异",
        "imprecision": "置信区间过宽，或事件数相对最优信息量不足",
        "publication_bias": "怀疑选择性报告或小样本效应",
        "large_effect": "效应量较大，约相当于 RR > 2 或 RR < 0.5",
        "dose_response": "剂量或暴露水平与效应大小之间存在梯度",
        "plausible_confounding": "存在可能削弱观察效应的残余混杂",
    },
}

_UPGRADE_WORD = {
    "en": {1: "+1", 2: "+2"},
    "zh": {1: "+1", 2: "+2"},
}


def domain_label(domain: str, lang: str = "en") -> str:
    """Human-readable domain name."""
    table = _LABELS.get(lang, _LABELS["en"])
    return table.get(domain, domain.replace("_", " ").title())


def level_word(step: int, lang: str = "en") -> str:
    table = _LABELS.get(lang, _LABELS["en"])
    if step >= 2:
        return table["very serious"]
    if step == 1:
        return table["serious"]
    return table["no"]


def symbols_for(score: int) -> str:
    return CERTAINTY_LEVELS[int(score)][1]


def label_for(score: int) -> str:
    return CERTAINTY_LEVELS[int(score)][0]


def _normalise_steps(values: Mapping[str, int] | None, domains, field: str) -> dict:
    out = {domain: 0 for domain in domains}
    if not values:
        return out
    for key, value in values.items():
        if key not in domains:
            raise ValueError(f"unknown {field} domain: {key!r}")
        try:
            level = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{field} level for {key!r} must be an integer") from None
        if level not in STEP_LEVELS[key]:
            raise ValueError(
                f"{field} level for {key!r} must be one of {STEP_LEVELS[key]}, got {level}"
            )
        out[key] = level
    return out


def rate_certainty(
    design: str,
    downgrades: Mapping[str, int] | None = None,
    upgrades: Mapping[str, int] | None = None,
    reasons: Mapping[str, str] | None = None,
    *,
    allow_upgrades: bool | None = None,
    lang: str = "en",
) -> dict:
    """Rate certainty of evidence and return an auditable result dict.

    ``allow_upgrades`` defaults to ``None``, meaning the automatic GRADE rule:
    upgrades apply only to observational bodies of evidence and only when no
    domain was rated *very serious*.  Set it to ``True`` to record an explicit
    reviewer override, or ``False`` to suppress upgrades.
    """
    design_key = str(design).strip().lower()
    if design_key not in START_SCORE:
        raise ValueError(f"design must be one of {DESIGNS}, got {design!r}")
    lang = lang if lang in _LABELS else "en"
    table = _LABELS[lang]

    down = _normalise_steps(downgrades, DOWNGRADE_DOMAINS, "downgrade")
    up = _normalise_steps(upgrades, UPGRADE_DOMAINS, "upgrade")
    reasons = dict(reasons or {})

    start = START_SCORE[design_key]
    down_total = sum(down.values())
    raw_up_total = sum(up.values())

    footnotes = []
    for domain in DOWNGRADE_DOMAINS:
        step = down[domain]
        if step:
            reason = reasons.get(domain) or _DEFAULT_TEXT[lang][domain]
            footnotes.append(
                {
                    "domain": domain,
                    "kind": "downgrade",
                    "step": step,
                    "text": f"{domain_label(domain, lang)} ({level_word(step, lang)}): {reason}",
                }
            )

    up_total = 0
    if raw_up_total:
        blocked = False
        if design_key != "observational":
            blocked = True
            footnotes.append(
                {
                    "domain": "upgrades",
                    "kind": "note",
                    "step": 0,
                    "text": table["upgrade_rct"],
                }
            )
        elif allow_upgrades is False:
            blocked = True
        elif allow_upgrades is None and any(down[d] >= 2 for d in DOWNGRADE_DOMAINS):
            blocked = True
            footnotes.append(
                {
                    "domain": "upgrades",
                    "kind": "note",
                    "step": 0,
                    "text": table["upgrade_ignored"],
                }
            )
        if not blocked:
            up_total = raw_up_total
            for domain in UPGRADE_DOMAINS:
                step = up[domain]
                if step:
                    reason = reasons.get(domain) or _DEFAULT_TEXT[lang][domain]
                    footnotes.append(
                        {
                            "domain": domain,
                            "kind": "upgrade",
                            "step": step,
                            "text": (
                                f"{domain_label(domain, lang)} ({_UPGRADE_WORD[lang][step]}): {reason}"
                            ),
                        }
                    )

    raw = start - down_total + up_total
    score = max(1, min(4, raw))
    if raw > 4:
        footnotes.append(
            {
                "domain": "cap",
                "kind": "note",
                "step": 0,
                "text": table["capped"].format(raw=raw),
            }
        )
    elif raw < 1:
        footnotes.append(
            {
                "domain": "floor",
                "kind": "note",
                "step": 0,
                "text": table["floored"].format(raw=raw),
            }
        )

    label, symbols, color = CERTAINTY_LEVELS[score]
    return {
        "score": score,
        "label": label,
        "symbols": symbols,
        "color": color,
        "start_score": start,
        "downgrades": down,
        "upgrades": up,
        "downgrade_total": down_total,
        "upgrade_total": up_total,
        "raw_score": raw,
        "capped": raw > 4,
        "floored": raw < 1,
        "footnotes": footnotes,
    }
