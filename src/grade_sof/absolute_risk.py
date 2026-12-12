"""Exact absolute-effect conversion, Altman (1998) NNTB/NNTH intervals and OIS.

All routines use the Python standard library only.  The formulas match the
Cochrane Handbook (Chapter 15.4.4) and the GRADEpro Summary of Findings
conventions:

* ``RR``: ``Risk_int = ACR * RR``
* ``OR``: ``Odds_int = ACR / (1 - ACR) * OR`` then ``Risk_int = Odds / (1 + Odds)``
* ``HR``: ``Risk_int = 1 - (1 - ACR) ** HR``
* ``MD`` / ``SMD``: absolute risks are not defined; the mean difference and its
  confidence interval are reported as-is.

The inverse normal CDF is Wichura's AS241 algorithm (the same algorithm used by
R's ``qnorm``), so the OIS sample size agrees with R to machine precision.
"""

from __future__ import annotations

import math

__all__ = [
    "MEASURES",
    "BINARY_MEASURES",
    "CONTINUOUS_MEASURES",
    "clamp01",
    "risk_from_rr",
    "risk_from_or",
    "risk_from_hr",
    "convert_absolute_risk",
    "absolute_risk_difference",
    "per_thousand",
    "nnt_from_ard",
    "nnt_text",
    "norm_ppf",
    "ois_two_proportions",
    "format_number",
]

MEASURES = ("OR", "RR", "HR", "MD", "SMD")
BINARY_MEASURES = ("OR", "RR", "HR")
CONTINUOUS_MEASURES = ("MD", "SMD")


def clamp01(value: float) -> float:
    """Clamp a risk into the closed interval [0, 1]."""
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def risk_from_rr(acr: float, rr: float) -> float:
    """Intervention risk from a risk ratio, clamped to [0, 1]."""
    return clamp01(acr * rr)


def risk_from_or(acr: float, odds_ratio: float) -> float:
    """Intervention risk from an odds ratio via exact odds conversion."""
    odds_int = (acr / (1.0 - acr)) * odds_ratio
    return odds_int / (1.0 + odds_int)


def risk_from_hr(acr: float, hazard_ratio: float) -> float:
    """Intervention risk from a hazard ratio (Cochrane Handbook 15.4.4.4)."""
    return clamp01(1.0 - (1.0 - acr) ** hazard_ratio)


def convert_absolute_risk(
    measure: str,
    effect: float,
    ci_low: float,
    ci_high: float,
    acr: float,
) -> dict:
    """Convert a relative effect and its CI into absolute risks.

    Returns a dict with ``risk_control``, ``risk_intervention``,
    ``risk_ci_low``, ``risk_ci_high`` and ``measure``.  Continuous measures
    return ``None`` for the risk fields.
    """
    measure = measure.upper()
    if measure not in MEASURES:
        raise ValueError(f"unsupported measure: {measure!r}")
    if measure in CONTINUOUS_MEASURES:
        return {
            "measure": measure,
            "risk_control": None,
            "risk_intervention": None,
            "risk_ci_low": None,
            "risk_ci_high": None,
            "acr": None,
        }
    if not 0.0 < acr < 1.0:
        raise ValueError("assumed control risk (ACR) must satisfy 0 < ACR < 1")
    if effect <= 0.0 or ci_low <= 0.0 or ci_high <= 0.0:
        raise ValueError("ratio measures require strictly positive effect and CI bounds")
    if measure == "RR":
        fn = risk_from_rr
    elif measure == "OR":
        fn = risk_from_or
    else:
        fn = risk_from_hr
    return {
        "measure": measure,
        "risk_control": acr,
        "risk_intervention": fn(acr, effect),
        "risk_ci_low": fn(acr, ci_low),
        "risk_ci_high": fn(acr, ci_high),
        "acr": acr,
    }


def absolute_risk_difference(risks: dict) -> dict:
    """Absolute risk difference (intervention minus control) with 95% CI."""
    if risks["risk_intervention"] is None:
        return {"ard": None, "ard_ci_low": None, "ard_ci_high": None}
    acr = risks["risk_control"]
    return {
        "ard": risks["risk_intervention"] - acr,
        "ard_ci_low": risks["risk_ci_low"] - acr,
        "ard_ci_high": risks["risk_ci_high"] - acr,
    }


def _round_half_away(value: float) -> int:
    if value >= 0:
        return int(math.floor(value + 0.5))
    return -int(math.floor(-value + 0.5))


def per_thousand(risk: float) -> int:
    """Round a probability to an integer count per 1,000 (half away from zero)."""
    return _round_half_away(risk * 1000.0)


def _fmt_nnt(value: float) -> str:
    if not math.isfinite(value):
        return "∞"
    return str(_round_half_away(value))


def nnt_from_ard(ard: float, ard_ci_low: float, ard_ci_high: float) -> dict:
    """Number needed to treat for benefit/harm with an Altman (1998) interval.

    ``ard`` is the absolute risk difference (intervention minus control) for an
    undesirable outcome, so negative values indicate benefit.  When the 95% CI
    crosses the null line the discontinuous interval is reported as
    ``NNTB X to infinity to NNTH Y`` exactly as recommended by Altman (1998,
    BMJ 317:1309-1312).
    """
    result = {
        "kind": "null",
        "nnt": None,
        "nntb": None,
        "nnth": None,
        "ci_low": None,
        "ci_high": None,
        "text": "not estimable (no absolute difference)",
        "crosses_null": False,
    }
    if ard is None or not math.isfinite(ard):
        return result
    if ard == 0.0:
        result["text"] = "not estimable (ARD = 0)"
        return result

    low = ard_ci_low
    high = ard_ci_high
    crosses = low is not None and high is not None and low < 0.0 < high
    result["crosses_null"] = bool(crosses)

    if crosses:
        nntb = 1.0 / abs(low) if low != 0.0 else math.inf
        nnth = 1.0 / high if high != 0.0 else math.inf
        result.update(
            {
                "kind": "both",
                "nntb": nntb,
                "nnth": nnth,
                "ci_low": None,
                "ci_high": None,
                "text": f"NNTB {_fmt_nnt(nntb)} to ∞ to NNTH {_fmt_nnt(nnth)}",
            }
        )
        return result

    if ard < 0.0:
        nntb = 1.0 / abs(ard)
        result.update({"kind": "benefit", "nnt": nntb, "nntb": nntb})
        if high is not None and high < 0.0 and low is not None and low < 0.0:
            lo = 1.0 / abs(low)
            hi = 1.0 / abs(high)
            result.update({"ci_low": lo, "ci_high": hi})
            result["text"] = f"NNTB {_fmt_nnt(nntb)} (95% CI {_fmt_nnt(lo)} to {_fmt_nnt(hi)})"
        else:
            result["text"] = f"NNTB {_fmt_nnt(nntb)}"
        return result

    nnth = 1.0 / ard
    result.update({"kind": "harm", "nnt": nnth, "nnth": nnth})
    if low is not None and low > 0.0 and high is not None and high > 0.0:
        lo = 1.0 / high
        hi = 1.0 / low
        result.update({"ci_low": lo, "ci_high": hi})
        result["text"] = f"NNTH {_fmt_nnt(nnth)} (95% CI {_fmt_nnt(lo)} to {_fmt_nnt(hi)})"
    else:
        result["text"] = f"NNTH {_fmt_nnt(nnth)}"
    return result


def nnt_text(ard: float, ard_ci_low: float, ard_ci_high: float) -> str:
    """Convenience wrapper returning only the Altman-formatted string."""
    return nnt_from_ard(ard, ard_ci_low, ard_ci_high)["text"]


def norm_ppf(p: float) -> float:
    """Inverse standard normal CDF (Wichura AS241, matches R ``qnorm``)."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must be in (0, 1)")
    q = p - 0.5
    if abs(q) <= 0.425:
        r = 0.180625 - q * q
        num = (
            ((((((r * 2509.0809287301226727 + 33430.575583588128105) * r + 67265.770927008700853)
                * r + 45921.953931549871457) * r + 13731.693765509461125)
                * r + 1971.5909503065514427) * r + 133.14166789178437745) * r
            + 3.387132872796366608
        )
        den = (
            ((((((r * 5226.4952788525459255 + 28729.085735721942674) * r + 39307.89580009271061)
                * r + 21213.794301586595867) * r + 5394.1960214247511077)
                * r + 687.1870074920579083) * r + 42.313330701600911252) * r
            + 1.0
        )
        return q * num / den

    r = p if q < 0 else 1.0 - p
    r = math.sqrt(-math.log(r))
    if r <= 5.0:
        r -= 1.6
        num = (
            ((((((r * 7.7454501427834140764e-4 + 0.0227238449892691845833) * r
                  + 0.24178072517745061177) * r + 1.27045825245236838258)
                * r + 3.64784832476320460504) * r + 5.7694972214606914055)
                * r + 4.6303378461565452959) * r + 1.42343711074968357734
        )
        den = (
            ((((((r * 1.05075007164441684324e-9 + 5.475938084995344946e-4) * r
                  + 0.0151986665636164571966) * r + 0.14810397642748007459)
                * r + 0.68976733498510000455) * r + 1.6763848301838038494)
                * r + 2.05319162663775882187) * r + 1.0
        )
    else:
        r -= 5.0
        num = (
            ((((((r * 2.01033439929228813265e-7 + 2.71155556874348757815e-5) * r
                  + 0.0012426609473880784386) * r + 0.026532189526576123093)
                * r + 0.29656057182850489123) * r + 1.7848265399172913358)
                * r + 5.4637849111641143699) * r + 6.6579046435011037772
        )
        den = (
            ((((((r * 2.04426310338993978564e-15 + 1.4215117583164458887e-7) * r
                  + 1.8463183175100546818e-5) * r + 7.868691311456132591e-4)
                * r + 0.0148753612908506148525) * r + 0.13692988092273580531)
                * r + 0.59983220655508799248) * r + 1.0
        )
    value = num / den
    return -value if q < 0 else value


def ois_two_proportions(
    p1: float,
    p2: float,
    alpha: float = 0.05,
    power: float = 0.80,
) -> dict:
    """Optimal Information Size for two independent proportions.

    Uses the GRADE/Pogue-Yusuf closed form for equal allocation::

        n_per_group = (z(1-alpha/2) + z(power))**2
                      * (p1*(1-p1) + p2*(1-p2)) / (p1-p2)**2

    ``p1`` is the control event risk, ``p2`` the intervention event risk.
    Returns the unrounded and ceiling values, plus the total two-arm OIS.
    """
    for name, value in (("p1", p1), ("p2", p2)):
        if not 0.0 < value < 1.0:
            raise ValueError(f"{name} must satisfy 0 < {name} < 1")
    if p1 == p2:
        raise ValueError("p1 and p2 must differ")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be in (0, 1)")
    if not 0.0 < power < 1.0:
        raise ValueError("power must be in (0, 1)")

    z_alpha = norm_ppf(1.0 - alpha / 2.0)
    z_power = norm_ppf(power)
    delta = p1 - p2
    variance = p1 * (1.0 - p1) + p2 * (1.0 - p2)
    n_per_group = (z_alpha + z_power) ** 2 * variance / (delta * delta)
    total = 2.0 * n_per_group
    return {
        "p1": p1,
        "p2": p2,
        "alpha": alpha,
        "power": power,
        "relative_risk_reduction": (p1 - p2) / p1,
        "z_alpha": z_alpha,
        "z_power": z_power,
        "n_per_group": n_per_group,
        "n_per_group_ceiling": int(math.ceil(n_per_group)),
        "total": total,
        "total_ceiling": int(math.ceil(total)),
    }


def format_number(value, digits: int = 2, dash: str = "\u2014") -> str:
    """Format a number for tables; ``None`` becomes an em dash by default."""
    if value is None:
        return dash
    if isinstance(value, float) and not math.isfinite(value):
        return "∞"
    return f"{value:.{digits}f}"
