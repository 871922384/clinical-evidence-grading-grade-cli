"""Test suite for clinical-evidence-grading-grade-cli (standard library only)."""

from __future__ import annotations

import csv
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from grade_sof import (  # noqa: E402
    CERTAINTY_LEVELS,
    absolute_risk_difference,
    build_sof,
    convert_absolute_risk,
    csv_export,
    json_export,
    latex_table,
    markdown_table,
    nnt_from_ard,
    ois_two_proportions,
    per_thousand,
    rate_certainty,
    render_svg,
    risk_from_hr,
    risk_from_or,
    risk_from_rr,
    word_html,
)
from grade_sof.absolute_risk import norm_ppf  # noqa: E402
from grade_sof.sof import quantize  # noqa: E402
from grade_sof.svg_sof import wrap_text  # noqa: E402

DEMO_JSON = ROOT / "data" / "grade_sof_demo.json"
DEMO_CSV = ROOT / "data" / "grade_sof_demo.csv"
SITEMAP_DIR = Path("/Users/rex/code/astro_junshian/site-icon18/dist/jikeyan")


def _close(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


class TestAbsoluteRisk(unittest.TestCase):
    def test_rr_conversion(self):
        self.assertAlmostEqual(risk_from_rr(0.15, 0.72), 0.108, places=15)
        risks = convert_absolute_risk("RR", 0.88, 0.70, 1.10, 0.22)
        self.assertAlmostEqual(risks["risk_intervention"], 0.1936, places=15)
        self.assertAlmostEqual(risks["risk_ci_low"], 0.154, places=15)
        self.assertAlmostEqual(risks["risk_ci_high"], 0.242, places=15)

    def test_rr_clamps_to_unit_interval(self):
        self.assertEqual(risk_from_rr(0.9, 5.0), 1.0)
        self.assertEqual(risk_from_rr(0.9, 0.0), 0.0)

    def test_or_conversion_is_exact_odds_transform(self):
        self.assertEqual(risk_from_or(0.2, 1.0), 0.2)
        self.assertAlmostEqual(risk_from_or(0.2, 2.0), 1.0 / 3.0, places=15)
        # Round-trip: OR implied by two risks is recovered exactly.
        p1, p2 = 0.15, 0.112734864301
        implied = (p2 / (1 - p2)) / (p1 / (1 - p1))
        self.assertAlmostEqual(implied, 0.72, places=9)

    def test_hr_conversion(self):
        self.assertAlmostEqual(risk_from_hr(0.5, 2.0), 0.75, places=15)
        self.assertAlmostEqual(risk_from_hr(0.5, 0.5), 1.0 - math.sqrt(0.5), places=15)
        self.assertEqual(risk_from_hr(0.5, 1.0), 0.5)

    def test_continuous_has_no_absolute_risk(self):
        risks = convert_absolute_risk("MD", 3.4, 1.6, 5.2, 0.0)
        self.assertIsNone(risks["risk_intervention"])
        self.assertIsNone(absolute_risk_difference(risks)["ard"])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            convert_absolute_risk("RR", 0.5, 0.4, 0.6, 0.0)
        with self.assertRaises(ValueError):
            convert_absolute_risk("OR", -0.5, 0.4, 0.6, 0.1)
        with self.assertRaises(ValueError):
            convert_absolute_risk("XX", 0.5, 0.4, 0.6, 0.1)

    def test_per_thousand_rounds_half_away_from_zero(self):
        self.assertEqual(per_thousand(0.0825), 83)
        self.assertEqual(per_thousand(-0.0825), -83)
        self.assertEqual(per_thousand(0.112734864301), 113)


class TestNNTAltman(unittest.TestCase):
    def test_benefit_interval(self):
        result = nnt_from_ard(-0.05, -0.08, -0.02)
        self.assertEqual(result["kind"], "benefit")
        self.assertEqual(result["text"], "NNTB 20 (95% CI 13 to 50)")
        self.assertEqual(result["nntb"], 20.0)

    def test_harm_interval(self):
        result = nnt_from_ard(0.04, 0.01, 0.07)
        self.assertEqual(result["kind"], "harm")
        self.assertEqual(result["text"], "NNTH 25 (95% CI 14 to 100)")

    def test_crossing_null_uses_altman_format(self):
        result = nnt_from_ard(-0.02, -0.05, 0.03)
        self.assertTrue(result["crosses_null"])
        self.assertEqual(result["kind"], "both")
        self.assertEqual(result["text"], "NNTB 20 to ∞ to NNTH 33")
        self.assertIsNone(result["nnt"])

    def test_zero_difference_is_not_estimable(self):
        result = nnt_from_ard(0.0, -0.02, 0.02)
        self.assertEqual(result["kind"], "null")
        self.assertIn("not estimable", result["text"])


class TestOIS(unittest.TestCase):
    def test_reference_values(self):
        result = ois_two_proportions(0.22, 0.1936)
        self.assertTrue(_close(result["n_per_group"], 3690.63838903))
        self.assertTrue(_close(result["total"], 7381.27677805))
        self.assertEqual(result["n_per_group_ceiling"], 3691)
        self.assertEqual(result["total_ceiling"], 7382)
        self.assertTrue(_close(result["relative_risk_reduction"], 0.12))

    def test_norm_ppf_matches_r_qnorm(self):
        expected = {
            0.025: -1.95996398454005,
            0.05: -1.64485362695147,
            0.2: -0.841621233572914,
            0.8: 0.841621233572914,
            0.975: 1.95996398454005,
            0.999: 3.09023230616781,
        }
        for p, value in expected.items():
            self.assertTrue(_close(norm_ppf(p), value, tol=1e-12), (p, norm_ppf(p)))

    def test_smaller_alpha_needs_more_participants(self):
        strict = ois_two_proportions(0.3, 0.225, alpha=0.01)
        loose = ois_two_proportions(0.3, 0.225, alpha=0.05)
        self.assertGreater(strict["total"], loose["total"])

    def test_invalid_proportions(self):
        with self.assertRaises(ValueError):
            ois_two_proportions(0.2, 0.2)
        with self.assertRaises(ValueError):
            ois_two_proportions(0.0, 0.2)


class TestGrading(unittest.TestCase):
    def test_rct_starts_high(self):
        result = rate_certainty("rct")
        self.assertEqual(result["score"], 4)
        self.assertEqual(result["label"], "High")
        self.assertEqual(result["symbols"], "⊕⊕⊕⊕")
        self.assertEqual(result["footnotes"], [])

    def test_five_domains_and_floor(self):
        result = rate_certainty(
            "rct",
            {
                "risk_of_bias": 2,
                "inconsistency": 2,
                "indirectness": 1,
                "imprecision": 1,
                "publication_bias": 1,
            },
        )
        self.assertEqual(result["downgrade_total"], 7)
        self.assertEqual(result["score"], 1)
        self.assertEqual(result["label"], "Very Low")
        self.assertTrue(result["floored"])
        self.assertEqual(len(result["footnotes"]), 6)
        self.assertTrue(any("floored" in note["text"] for note in result["footnotes"]))

    def test_observational_upgrades_and_cap(self):
        result = rate_certainty(
            "observational",
            {},
            {"large_effect": 2, "dose_response": 1, "plausible_confounding": 1},
        )
        self.assertEqual(result["raw_score"], 6)
        self.assertEqual(result["score"], 4)
        self.assertEqual(result["label"], "High")
        self.assertTrue(result["capped"])
        self.assertEqual(result["upgrade_total"], 4)

    def test_upgrades_blocked_by_very_serious_downgrade(self):
        result = rate_certainty(
            "observational",
            {"risk_of_bias": 2},
            {"large_effect": 1},
        )
        self.assertEqual(result["upgrade_total"], 0)
        self.assertEqual(result["score"], 1)
        self.assertTrue(any("not applied" in note["text"] for note in result["footnotes"]))

    def test_upgrades_blocked_for_rct(self):
        result = rate_certainty("rct", {}, {"large_effect": 1})
        self.assertEqual(result["upgrade_total"], 0)
        self.assertEqual(result["score"], 4)

    def test_explicit_override_allows_upgrade(self):
        result = rate_certainty(
            "observational",
            {"risk_of_bias": 2},
            {"large_effect": 1},
            allow_upgrades=True,
        )
        self.assertEqual(result["upgrade_total"], 1)
        self.assertEqual(result["score"], 1)

    def test_reason_is_used_in_footnote(self):
        result = rate_certainty("rct", {"inconsistency": 1}, reasons={"inconsistency": "I-squared 70%"})
        self.assertEqual(result["footnotes"][0]["text"], "Inconsistency (serious): I-squared 70%")

    def test_invalid_domains_and_levels(self):
        with self.assertRaises(ValueError):
            rate_certainty("rct", {"random": 1})
        with self.assertRaises(ValueError):
            rate_certainty("rct", {"risk_of_bias": 3})
        with self.assertRaises(ValueError):
            rate_certainty("rct", {}, {"dose_response": 2})
        with self.assertRaises(ValueError):
            rate_certainty("cohort")

    def test_all_symbol_combinations(self):
        self.assertEqual(CERTAINTY_LEVELS[4][1], "⊕⊕⊕⊕")
        self.assertEqual(CERTAINTY_LEVELS[3][1], "⊕⊕⊕◯")
        self.assertEqual(CERTAINTY_LEVELS[2][1], "⊕⊕◯◯")
        self.assertEqual(CERTAINTY_LEVELS[1][1], "⊕◯◯◯")


class TestSofPipeline(unittest.TestCase):
    def setUp(self):
        self.table = build_sof(DEMO_JSON)

    def test_five_outcomes(self):
        self.assertEqual(len(self.table.outcomes), 5)
        ids = [row["id"] for row in self.table.outcomes]
        self.assertEqual(
            ids,
            ["MORTALITY_30D", "READMISSION_30D", "TIME_TO_INFECTION", "QOL_12M", "SEVERE_COMPLICATION"],
        )

    def test_certainty_levels(self):
        self.assertEqual([row["certainty"]["score"] for row in self.table.outcomes], [3, 2, 3, 2, 4])

    def test_csv_and_json_inputs_agree(self):
        from_csv = build_sof(DEMO_CSV)
        self.assertEqual(markdown_table(from_csv), markdown_table(self.table))
        self.assertEqual(csv_export(from_csv), csv_export(self.table))

    def test_footnote_registry_is_deduplicated(self):
        numbers = [n for row in self.table.outcomes for n in row["footnote_numbers"]]
        self.assertEqual(len(numbers), len(set(numbers)))
        self.assertEqual(len(self.table.footnotes), len(numbers))

    def test_continuous_row_has_no_risk(self):
        qol = self.table.outcomes[3]
        self.assertIsNone(qol["per_1000"])
        self.assertEqual(qol["nnt"]["text"], "—")
        self.assertIsNone(qol["risks"]["risk_intervention"])

    def test_ois_footnote_present(self):
        mortality = self.table.outcomes[0]
        self.assertIsNotNone(mortality["ois"])
        self.assertTrue(mortality["ois"]["reached"])
        self.assertTrue(any("OIS check" in note["text"] for note in self.table.footnotes))
        readmission = self.table.outcomes[1]
        self.assertFalse(readmission["ois"]["reached"])

    def test_crossing_null_is_reported(self):
        self.assertEqual(self.table.outcomes[1]["nnt"]["text"], "NNTB 15 to ∞ to NNTH 45")

    def test_duplicate_ids_rejected(self):
        payload = json.loads(DEMO_JSON.read_text(encoding="utf-8"))
        payload["outcomes"].append(dict(payload["outcomes"][0]))
        with self.assertRaises(ValueError):
            build_sof(payload)

    def test_missing_acr_rejected(self):
        payload = json.loads(DEMO_JSON.read_text(encoding="utf-8"))
        del payload["outcomes"][0]["acr"]
        with self.assertRaises(ValueError):
            build_sof(payload)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            build_sof(ROOT / "data" / "does_not_exist.json")


class TestFormatters(unittest.TestCase):
    def setUp(self):
        self.table = build_sof(DEMO_JSON)

    def test_markdown(self):
        text = markdown_table(self.table)
        self.assertIn("| Outcome |", text)
        self.assertIn("NNTB 27 (95% CI 16 to 130)", text)
        self.assertIn("⊕⊕⊕◯", text)
        self.assertIn("**Footnotes**", text)
        self.assertIn("synthetic", text.lower())
        for note in self.table.footnotes:
            self.assertIn(f"{note['number']}. ", text)

    def test_latex(self):
        text = latex_table(self.table)
        self.assertIn("\\begin{tabular}", text)
        self.assertIn("\\toprule", text)
        self.assertIn("\\bottomrule", text)
        self.assertIn("$\\oplus\\oplus\\oplus\\bigcirc$", text)
        self.assertNotIn("∞", text)
        self.assertIn("$\\infty$", text)
        self.assertIn("\\%", text)
        self.assertTrue(text.endswith("\n"))

    def test_latex_escaping(self):
        payload = json.loads(DEMO_JSON.read_text(encoding="utf-8"))
        payload["outcomes"][0]["name"] = "Mortality & 50% risk_score"
        text = latex_table(build_sof(payload))
        self.assertIn("\\& 50\\% risk\\_score", text)

    def test_word_html(self):
        text = word_html(self.table)
        self.assertTrue(text.startswith("<!DOCTYPE html>"))
        self.assertIn('<meta charset="utf-8">', text)
        self.assertIn("border-top: 2.25pt solid #000", text)
        self.assertIn("Certainty of evidence", text)
        self.assertIn("⊕⊕⊕⊕", text)
        self.assertNotIn("http://", text)
        self.assertNotIn("<link", text)

    def test_word_html_escapes_markup(self):
        payload = json.loads(DEMO_JSON.read_text(encoding="utf-8"))
        payload["outcomes"][0]["name"] = "<script>alert(1)</script>"
        text = word_html(build_sof(payload))
        self.assertNotIn("<script>", text)
        self.assertIn("&lt;script&gt;", text)

    def test_csv(self):
        text = csv_export(self.table)
        rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["certainty_label"], "Moderate")
        self.assertEqual(rows[0]["risk_intervention_per_1000"], "113")
        self.assertEqual(rows[4]["certainty_label"], "High")
        self.assertTrue(text.endswith("\n"))
        self.assertNotIn("\r\n", text)

    def test_json(self):
        text = json_export(self.table)
        payload = json.loads(text)
        self.assertEqual(payload["schema"], "grade-sof/1")
        self.assertEqual(payload["data_status"], "synthetic_demo_only")
        self.assertEqual(len(payload["outcomes"]), 5)
        self.assertEqual(payload["summary"]["certainty_counts"]["High"], 1)
        self.assertEqual(payload["outcomes"][0]["certainty"]["symbols"], "⊕⊕⊕◯")

    def test_json_is_quantized_and_deterministic(self):
        first = json_export(self.table)
        second = json_export(build_sof(DEMO_JSON))
        self.assertEqual(first, second)
        payload = json.loads(first)

        def walk(node):
            if isinstance(node, dict):
                for value in node.values():
                    yield from walk(value)
            elif isinstance(node, list):
                for value in node:
                    yield from walk(value)
            elif isinstance(node, float):
                yield node

        for value in walk(payload):
            self.assertEqual(float(f"{value:.12g}"), value)
            self.assertTrue(math.isfinite(value))

    def test_quantize_maps_non_finite_to_null(self):
        self.assertIsNone(quantize(float("nan")))
        self.assertIsNone(quantize(float("inf")))
        self.assertEqual(quantize(0.1234567890123456), 0.123456789012)
        self.assertEqual(quantize(3), 3)


class TestSvg(unittest.TestCase):
    def setUp(self):
        self.table = build_sof(DEMO_JSON)

    def test_well_formed(self):
        svg = render_svg(self.table)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertEqual(root.get("width"), "1360")

    def test_byte_determinism(self):
        self.assertEqual(render_svg(self.table), render_svg(build_sof(DEMO_JSON)))

    def test_contains_key_content(self):
        svg = render_svg(self.table)
        self.assertIn("SYNTHETIC DEMO", svg)
        self.assertIn("#1b6b3a", svg)
        self.assertIn("#8a6100", svg)
        self.assertIn("#a84b12", svg)
        self.assertIn("NNTB 15 to ∞ to NNTH 45", svg)
        self.assertIn("FOOTNOTES", svg)

    def test_escaping(self):
        payload = json.loads(DEMO_JSON.read_text(encoding="utf-8"))
        payload["outcomes"][0]["name"] = "A & B <test>"
        svg = render_svg(build_sof(payload))
        ET.fromstring(svg)
        self.assertNotIn("<test>", svg)
        self.assertIn("&amp;", svg)

    def test_wrap_text(self):
        self.assertEqual(wrap_text("one two three", 20, 2), ["one two three"])
        self.assertEqual(wrap_text("a" * 30, 10, 2), ["a" * 30])


class TestCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = dict(os.environ)
        cls.env["PYTHONPATH"] = str(SRC) + (
            os.pathsep + cls.env["PYTHONPATH"] if cls.env.get("PYTHONPATH") else ""
        )

    def run_cli(self, *args, expect=0):
        result = subprocess.run(
            [sys.executable, "-m", "grade_sof", *args],
            cwd=ROOT,
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, expect, result.stderr)
        return result

    def test_sof_all_formats(self):
        for fmt in ("md", "latex", "html", "csv", "json", "svg"):
            with self.subTest(fmt=fmt):
                result = self.run_cli("sof", str(DEMO_JSON), "--format", fmt)
                self.assertGreater(len(result.stdout), 200)

    def test_sof_to_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "sof.svg"
            self.run_cli("sof", str(DEMO_JSON), "--format", "svg", "--output", str(target))
            self.assertTrue(target.exists())
            ET.parse(target)

    def test_sof_csv_input(self):
        result = self.run_cli("sof", str(DEMO_CSV), "--format", "md")
        self.assertIn("All-cause mortality", result.stdout)

    def test_sof_chinese(self):
        result = self.run_cli("sof", str(DEMO_JSON), "--format", "md", "--lang", "zh")
        self.assertIn("证据质量", result.stdout)

    def test_risk_text(self):
        result = self.run_cli(
            "risk", "--measure", "or", "--effect", "0.72", "--ci-low", "0.55",
            "--ci-high", "0.94", "--acr", "0.15",
        )
        self.assertIn("113 per 1,000", result.stdout)
        self.assertIn("NNTB 27", result.stdout)

    def test_risk_json(self):
        result = self.run_cli(
            "risk", "--measure", "rr", "--effect", "0.88", "--ci-low", "0.70",
            "--ci-high", "1.10", "--acr", "0.22", "--format", "json",
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["per_1000"]["intervention"], 194)
        self.assertIn("NNTB 15 to ∞ to NNTH 45", payload["nnt"]["text"])

    def test_risk_missing_acr(self):
        result = self.run_cli(
            "risk", "--measure", "or", "--effect", "0.72", "--ci-low", "0.55",
            "--ci-high", "0.94", expect=1,
        )
        self.assertIn("--acr is required", result.stderr)

    def test_ois_text_and_json(self):
        text = self.run_cli("ois", "--p1", "0.22", "--p2", "0.1936").stdout
        self.assertIn("total OIS = 7,381.28", text)
        payload = json.loads(
            self.run_cli("ois", "--p1", "0.22", "--p2", "0.1936", "--format", "json").stdout
        )
        self.assertEqual(payload["total_ceiling"], 7382)

    def test_version(self):
        self.assertIn("1.0.0", self.run_cli("--version").stdout)

    def test_bad_input_returns_error(self):
        result = self.run_cli("sof", str(ROOT / "data" / "nope.json"), expect=1)
        self.assertIn("not found", result.stderr)

    def test_installed_console_script(self):
        binary = shutil.which("grade-sof")
        if not binary:
            self.skipTest("grade-sof console script not on PATH")
        result = subprocess.run([binary, "risk", "--measure", "hr", "--effect", "0.78",
                                 "--ci-low", "0.62", "--ci-high", "0.98", "--acr", "0.14"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("NNTB 34", result.stdout)


class TestRCrossCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which("Rscript") is None:
            raise unittest.SkipTest("Rscript not available")
        result = subprocess.run(
            ["Rscript", "examples/r_grade_cross_check.R"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise AssertionError(f"R script failed: {result.stderr}")
        cls.lines = [
            line.split("|")
            for line in result.stdout.splitlines()
            if line.startswith(("OUTCOME|", "GRADE|", "OIS|", "R_VERSION|"))
        ]
        cls.table = build_sof(DEMO_CSV)

    def test_r_version_is_reported(self):
        versions = [line for line in self.lines if line[0] == "R_VERSION"]
        self.assertEqual(len(versions), 1)
        self.assertTrue(versions[0][1].startswith("4."))

    def test_risk_and_nnt_match_r(self):
        outcomes = {line[1]: line for line in self.lines if line[0] == "OUTCOME"}
        self.assertEqual(len(outcomes), 4)
        for row in self.table.outcomes:
            if row["id"] not in outcomes:
                continue
            line = outcomes[row["id"]]
            risks = row["risks"]
            self.assertTrue(_close(risks["risk_intervention"], float(line[3])))
            self.assertTrue(_close(risks["risk_ci_low"], float(line[4])))
            self.assertTrue(_close(risks["risk_ci_high"], float(line[5])))
            self.assertTrue(_close(row["difference"]["ard"], float(line[6])))
            block = row["per_1000"]
            self.assertEqual(block["ard"], int(line[7]))
            self.assertEqual(block["ard_ci_low"], int(line[8]))
            self.assertEqual(block["ard_ci_high"], int(line[9]))
            nnt = row["nnt"]
            self.assertEqual(nnt["kind"], line[11])
            if line[10] != "NA":
                self.assertTrue(_close(nnt["nnt"], float(line[10])))
            if line[12] != "NA" and nnt.get("ci_low") is not None:
                self.assertTrue(_close(nnt["ci_low"], float(line[12])))
            if line[13] != "NA" and nnt.get("ci_high") is not None:
                self.assertTrue(_close(nnt["ci_high"], float(line[13])))

    def test_grading_matches_r(self):
        grades = {line[1]: line for line in self.lines if line[0] == "GRADE"}
        for row in self.table.outcomes:
            line = grades[row["id"]]
            certainty = row["certainty"]
            self.assertEqual(certainty["start_score"], int(line[2]))
            self.assertEqual(certainty["downgrade_total"], int(line[3]))
            self.assertEqual(certainty["upgrade_total"], int(line[4]))
            self.assertEqual(certainty["score"], int(line[5]))

    def test_ois_matches_r(self):
        ois_lines = {line[1]: line for line in self.lines if line[0] == "OIS"}
        self.assertEqual(len(ois_lines), 3)
        for row in self.table.outcomes:
            if row["id"] not in ois_lines:
                continue
            line = ois_lines[row["id"]]
            self.assertTrue(_close(row["ois"]["n_per_group"], float(line[4])))
            self.assertTrue(_close(row["ois"]["total"], float(line[5])))
            self.assertTrue(_close(row["ois"]["z_power"], float(line[6])))


class TestRepositoryGates(unittest.TestCase):
    def test_gallery_matches_fresh_render(self):
        table = build_sof(DEMO_JSON)
        expected = {
            "grade_sof_demo.md": markdown_table(table),
            "grade_sof_demo.tex": latex_table(table),
            "grade_sof_demo.html": word_html(table),
            "grade_sof_demo.svg": render_svg(table),
        }
        for name, text in expected.items():
            path = ROOT / "gallery" / name
            if not path.exists():
                self.skipTest(f"gallery artifact missing: {name}")
            self.assertEqual(path.read_text(encoding="utf-8"), text, f"{name} is stale")

    def test_jikeyan_urls_exist_in_sitemap(self):
        if not (SITEMAP_DIR / "sitemap-1.xml").exists():
            self.skipTest("local jikeyan sitemap not available")
        sitemap = set()
        for path in sorted(SITEMAP_DIR.glob("sitemap-*.xml")):
            text = path.read_text(encoding="utf-8")
            for chunk in text.split("<loc>")[1:]:
                sitemap.add(chunk.split("</loc>")[0].strip())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        urls = sorted(set(re.findall(r"https://jikeyan\.cn/[^\s)>\]]*", readme)))
        checked = 0
        for raw in urls:
            url = raw.rstrip(".,;")
            checked += 1
            self.assertIn(url, sitemap, f"fabricated or stale URL: {url}")
        self.assertGreaterEqual(checked, 10)

    def test_compliance_scan_is_clean(self):
        tokens = [
            "impact" + " factor",
            "影响" + "因子",
            "JC" + "R",
            "Journal " + "Citation Reports",
            "中" + "科院",
            "Zot" + "ero",
            "Sci" + "-Hub",
            "pay" + "wall",
            "sal" + "ary",
            "工" + "资",
            "年" + "薪",
            "医院" + "背书",
            "hospital " + "endorsement",
            "患者" + "姓名",
            "medical record " + "number",
            "身份" + "证",
            "date of " + "birth",
        ]
        suffixes = {".md", ".py", ".toml", ".json", ".csv", ".tex", ".html", ".svg", ".R", ".cff", ".yml", ".yaml", ".txt"}
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or path.suffix not in suffixes:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for token in tokens:
                if token.lower() in text:
                    offenders.append(f"{path.relative_to(ROOT)}: {token}")
        self.assertEqual(offenders, [])

    def test_demo_data_is_marked_synthetic(self):
        payload = json.loads(DEMO_JSON.read_text(encoding="utf-8"))
        self.assertEqual(payload["meta"]["data_status"], "synthetic_demo_only")
        csv_text = DEMO_CSV.read_text(encoding="utf-8")
        self.assertIn("synthetic_demo_only", csv_text.splitlines()[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
