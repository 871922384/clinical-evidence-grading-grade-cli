# clinical-evidence-grading-grade-cli

[![CI](https://github.com/871922384/clinical-evidence-grading-grade-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/871922384/clinical-evidence-grading-grade-cli/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![GRADE](https://img.shields.io/badge/GRADE-certainty%20of%20evidence-1b6b3a)](https://jikeyan.cn/en/stats/grade-evidence-certainty/)

A mathematically rigorous, **zero-dependency** Python library and `grade-sof` CLI for
**GRADE certainty rating** and **Summary of Findings (SoF)** tables. It converts pooled
OR / RR / HR into absolute risk per 1,000 at an assumed control risk, computes Altman
(1998) NNTB/NNTH intervals, rates evidence across five downgrade and three upgrade
domains with numbered footnotes, checks the Optimal Information Size, and exports the
same table as **Markdown, LaTeX `booktabs`, Word-ready HTML, CSV, JSON and a built-in
publication-grade SVG card**.

Everything runs on the Python standard library (no NumPy, SciPy, pandas or plotting
packages). The numeric core is aligned with a live **R 4.6.1** cross-check at exact
double precision.

> **Methodological tool only.** All bundled data are fabricated teaching examples
> (`synthetic_demo_only`) and contain no patient records. This project supports
> systematic-review methodology and evidence-table typesetting. It does not provide
> diagnosis, treatment advice, guideline recommendations, or patient-level data
> collection, and it is not a medical device.

---

## Visual preview

![GRADE Summary of Findings card](gallery/grade_sof_demo.svg)

*`gallery/grade_sof_demo.svg` — rendered by `grade-sof` from the synthetic demo dataset,
with no plotting library. Byte-identical on every run.*

The same table as Markdown (GitHub, Obsidian, Notion):

| Outcome | Participants (studies) | Relative effect (95% CI) | Risk with control (per 1,000) | Risk with intervention (95% CI, per 1,000) | Absolute effect (per 1,000) | NNTB / NNTH | Certainty of evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| All-cause mortality within 30 days | n = 4,200; 8 studies | OR 0.72 (0.55 to 0.94) | 150 | 113 (88 to 142) | -37 (-62 to -8) | NNTB 27 (95% CI 16 to 130) | Moderate ⊕⊕⊕◯<sup>1,2</sup> |
| Unplanned hospital readmission within 30 days | n = 3,100; 6 studies | RR 0.88 (0.70 to 1.10) | 220 | 194 (154 to 242) | -26 (-66 to 22) | NNTB 15 to ∞ to NNTH 45 | Low ⊕⊕◯◯<sup>3,4,5</sup> |
| Time to first healthcare-associated infection | n = 2,800; 5 studies | HR 0.78 (0.62 to 0.98) | 140 | 111 (89 to 137) | -29 (-51 to -3) | NNTB 34 (95% CI 20 to 385) | Moderate ⊕⊕⊕◯<sup>6</sup> |
| Health-related quality of life at 12 months | n = 1,600; 4 studies | MD 3.40 (1.60 to 5.20) points (0-100 scale) | — | — | — | — | Low ⊕⊕◯◯<sup>7,8</sup> |
| Severe postoperative complication (observational cohort) | n = 12,500; 9 studies | OR 0.42 (0.28 to 0.63) | 120 | 54 (37 to 79) | -66 (-83 to -41) | NNTB 15 (95% CI 12 to 24) | High ⊕⊕⊕⊕<sup>9,10,11</sup> |

**Footnotes**

1. Risk of bias (serious): allocation concealment was unclear in 3 of 8 trials
2. OIS check (80% power, two-sided alpha 0.05): 1,992 participants required, 4,200 available - OIS reached.
3. Inconsistency (serious): direction of effect differed in 2 of 6 trials (I-squared 58%)
4. Imprecision (serious): the interval includes both a 30% relative reduction and a 10% relative increase
5. OIS check (80% power, two-sided alpha 0.05): 7,382 participants required, 3,100 available - OIS not reached.
6. Indirectness (serious): trial populations excluded adults receiving immunosuppressive therapy
7. Risk of bias (serious): participants and outcome assessors were not blinded
8. Imprecision (serious): the interval spans both a trivial and a clinically important difference
9. Large effect (+1): adjusted risk ratio approximately 0.45, below the 0.5 threshold
10. Dose-response gradient (+1): complication risk decreased across increasing pathway-adherence quartiles
11. OIS check (80% power, two-sided alpha 0.05): 565 participants required, 12,500 available - OIS reached.

More rendered files: [`gallery/grade_sof_demo.tex`](gallery/grade_sof_demo.tex) (booktabs),
[`gallery/grade_sof_demo.html`](gallery/grade_sof_demo.html) (Word-ready), and
[`gallery/grade_sof_demo.md`](gallery/grade_sof_demo.md).

---

## Language guide / 多语种导览

| Language | Entry point |
|---|---|
| English | [jikeyan.cn/en](https://jikeyan.cn/en/) |
| 简体中文 | [jikeyan.cn](https://jikeyan.cn/) |
| 日本語 | [jikeyan.cn/ja](https://jikeyan.cn/ja/) |
| Español | [jikeyan.cn/es](https://jikeyan.cn/es/) |
| Deutsch | [jikeyan.cn/de](https://jikeyan.cn/de/) |
| 한국어 | [jikeyan.cn/ko](https://jikeyan.cn/ko/) |
| Français | [jikeyan.cn/fr](https://jikeyan.cn/fr/) |
| Português | [jikeyan.cn/pt](https://jikeyan.cn/pt/) |

---

## English

### Why this library

- **Exact absolute effects.** OR, RR and HR are converted with the Cochrane Handbook
  formulas, not approximations, and clamped to `[0, 1]`.
- **Altman NNT intervals.** When the risk-difference interval crosses the null line the
  result is reported as `NNTB X to ∞ to NNTH Y`, following Altman (1998, *BMJ*).
- **Full GRADE engine.** Five downgrade domains with 0/-1/-2 levels, three upgrade
  domains, an explicit audit trail, and a clamped 1-4 score.
- **OIS screening.** An 80%-power Optimal Information Size check that flags
  underpowered bodies of evidence when the `imprecision` domain is considered.
- **Publication-ready output.** One table, six formats, including a Word-friendly HTML
  three-line table and a vector SVG card.
- **Deterministic by construction.** All exported floats are quantised to 12 significant
  digits, the SVG uses integer geometry, and CI diffs the gallery artifacts.
- **Agent-friendly.** A small, predictable CLI and a typed Python API.

### Installation

```bash
# from GitHub
pip install "git+https://github.com/871922384/clinical-evidence-grading-grade-cli.git"

# or from a clone
git clone https://github.com/871922384/clinical-evidence-grading-grade-cli.git
cd clinical-evidence-grading-grade-cli
pip install -e .
grade-sof --version
```

Python 3.10, 3.11 and 3.12 are supported. There are no runtime dependencies.

### CLI

Three subcommands: `sof`, `risk`, `ois`.

#### `grade-sof sof` — full Summary of Findings table

```bash
grade-sof sof data/grade_sof_demo.json --format md
grade-sof sof data/grade_sof_demo.csv  --format latex --output sof.tex
grade-sof sof data/grade_sof_demo.json --format html  --output sof.html
grade-sof sof data/grade_sof_demo.json --format svg   --output sof.svg
grade-sof sof data/grade_sof_demo.json --format json  --output sof.json
grade-sof sof data/grade_sof_demo.json --format csv   --output sof.csv
```

Options: `--format {md,latex,html,csv,json,svg}`, `--output/-o`, `--lang {en,zh}`,
`--title`.

The LaTeX export requires `\usepackage{booktabs,graphicx}` and wraps the tabular in
`\resizebox{\textwidth}{!}`, so long outcome labels and wide confidence intervals never
overflow the page.

#### `grade-sof risk` — one outcome, instant conversion

```bash
grade-sof risk --measure or --effect 0.72 --ci-low 0.55 --ci-high 0.94 --acr 0.15
```

```text
GRADE absolute-effect conversion - OR 0.72 (95% CI 0.55 to 0.94)
Assumed control risk: 150 per 1,000
Corresponding intervention risk: 113 per 1,000 (95% CI 88 to 142)
Absolute risk difference: -37 per 1,000 (95% CI -62 to -8)
NNTB 27 (95% CI 16 to 130)
```

A CI that crosses no effect:

```bash
grade-sof risk --measure rr --effect 0.88 --ci-low 0.70 --ci-high 1.10 --acr 0.22
```

```text
Absolute risk difference: -26 per 1,000 (95% CI -66 to 22)
NNTB 15 to ∞ to NNTH 45
```

#### `grade-sof ois` — Optimal Information Size

```bash
grade-sof ois --p1 0.22 --p2 0.1936 --alpha 0.05 --power 0.80
```

```text
Optimal Information Size (80% power, two-sided alpha 0.05)
p1 (control) = 0.22, p2 (intervention) = 0.1936, relative risk reduction = 12.00%
n per group = 3,690.64 (rounded up: 3,691)
total OIS = 7,381.28 (rounded up: 7,382)
```

`risk` and `ois` also support `--format json`.

### Input formats

**JSON** — the canonical form:

```json
{
  "meta": {"schema": "grade-sof/1", "data_status": "synthetic_demo_only"},
  "review": {
    "title": "Review title",
    "population": "Adults ...",
    "intervention": "Intervention",
    "comparison": "Comparator"
  },
  "outcomes": [
    {
      "id": "MORTALITY_30D",
      "name": "All-cause mortality within 30 days",
      "design": "rct",
      "measure": "OR",
      "effect": 0.72, "ci_low": 0.55, "ci_high": 0.94,
      "acr": 0.15,
      "studies": 8, "participants": 4200,
      "downgrades": {"risk_of_bias": 1},
      "upgrades": {},
      "reasons": {"risk_of_bias": "allocation concealment unclear in 3 of 8 trials"},
      "ois": {"p1": 0.15, "p2": 0.108}
    }
  ]
}
```

Required outcome fields: `id`, `name`, `design` (`rct` or `observational`), `measure`
(`OR`/`RR`/`HR`/`MD`/`SMD`), `effect`, `ci_low`, `ci_high`, and `acr` for ratio measures.
Optional: `studies`, `participants`, `downgrades`, `upgrades`, `reasons`, `ois`,
`baseline_mean`, `baseline_sd`, `unit`, `direction` (`lower_is_benefit` by default,
`higher_is_benefit` for desirable outcomes), `allow_upgrades`, `comment`.

**CSV** — one row per outcome, with `#` comment lines allowed. Domain columns are
`risk_of_bias`, `inconsistency`, `indirectness`, `imprecision`, `publication_bias`,
`large_effect`, `dose_response`, `plausible_confounding`; reasons go in
`reason_<domain>`; OIS in `ois_p1` / `ois_p2`. See
[`data/grade_sof_demo.csv`](data/grade_sof_demo.csv). Both inputs render identically.

### Python API

```python
from grade_sof import build_sof, markdown_table, render_svg, risk_from_or, nnt_from_ard

table = build_sof("data/grade_sof_demo.json")
print(markdown_table(table))
open("sof.svg", "w", encoding="utf-8").write(render_svg(table))

# single-value helpers
risk = risk_from_or(0.15, 0.72)          # 0.11273486430062633
print(nnt_from_ard(-0.05, -0.08, -0.02)["text"])   # NNTB 20 (95% CI 13 to 50)
```

`build_sof` returns a `SofTable`; each row exposes `risks`, `difference`, `per_1000`,
`nnt`, `certainty` (with `score`, `label`, `symbols` and footnotes) and `ois`.

### GRADE rating rules

| Design | Start |
|---|---|
| Randomised trials | High (4) |
| Observational studies | Low (2) |

Downgrade domains (`0`, `-1` serious, `-2` very serious): risk of bias, inconsistency,
indirectness, imprecision, publication bias.

Upgrade domains: large effect (`0`/`+1`/`+2`), dose-response (`0`/`+1`), plausible
confounding (`0`/`+1`).

Upgrades apply only to observational bodies of evidence and are withheld automatically
when any domain is rated very serious; `"allow_upgrades": true` records an explicit
reviewer override. The final score is clamped to `[1, 4]` and capped at High when the
raw score exceeds 4; every applied domain gets a numbered footnote.

### R 4.6.1 cross-check

[`examples/r_grade_cross_check.R`](examples/r_grade_cross_check.R) re-implements the same
formulas in base R (no packages), reads the same synthetic CSV, and prints
machine-readable lines. The Python test suite parses them and requires agreement at
1e-9; the table below reports the observed difference for the demo data.

| Quantity | Python | R 4.6.1 | \|Δ\| |
|---|---|---|---|
| OR risk_int (MORTALITY_30D) | 0.11273486430062633 | 0.11273486430062633 | 0 |
| RR risk_int (READMISSION_30D) | 0.1936 | 0.1936 | 0 |
| HR risk_int (TIME_TO_INFECTION) | 0.11098560743999264 | 0.11098560743999264 | 0 |
| ARD per 1,000 (OR) | -37 | -37 | 0 |
| NNTB (MORTALITY_30D) | 26.834733893557448 | 26.834733893557448 | 0 |
| NNTB lower limit | 16.252723311546845 | 16.252723311546845 | 0 |
| OIS per group (READMISSION_30D) | 3690.6383890271113 | 3690.6383890271113 | 0 |
| GRADE score (SEVERE_COMPLICATION) | 4 | 4 | 0 |

All **34 float comparisons** are bit-identical (Δ = 0.0), and all integer GRADE scores
agree. Inverse-normal quantiles use Wichura's AS241 algorithm — the same algorithm as R's
`qnorm` — so no approximation error enters the OIS.

### Determinism and CI

- JSON floats are rounded to 12 significant digits and non-finite values become `null`.
- The SVG uses integer coordinates and fixed-decimal labels; no timestamps or IDs.
- `ci.yml` runs the unit suite on Python 3.10/3.11/3.12, re-renders the gallery and fails
  on any diff, builds and installs the wheel in a clean venv, and runs the R job.
- `gallery/` is generated, not hand-edited.

### Repository layout

```text
src/grade_sof/absolute_risk.py   RR/OR/HR conversion, Altman NNT, AS241, OIS
src/grade_sof/grading.py         five downgrade + three upgrade domains
src/grade_sof/sof.py             input loading, outcome analysis, footnote registry
src/grade_sof/formatters.py      Markdown, LaTeX, Word HTML, CSV, JSON
src/grade_sof/svg_sof.py         deterministic SVG SoF card
src/grade_sof/cli.py             grade-sof command
data/                            synthetic JSON and CSV teaching datasets
gallery/                         rendered demo artifacts (CI-diffed)
examples/r_grade_cross_check.R   base-R formula verification
tests/                           unittest suite
```

### Ecosystem and further reading

21 repositories around clinical research methods and open science:

- [clinical-evidence-grading-grade-cli](https://github.com/871922384/clinical-evidence-grading-grade-cli)
  — this repository: GRADE certainty and SoF tables.
- [meta-analysis-calculator-cli](https://github.com/871922384/meta-analysis-calculator-cli)
  — OR/RR/RD/MD/Hedges' g/HR pooling, heterogeneity, Egger, forest and funnel plots.
- [clinical-table1-baseline-cli](https://github.com/871922384/clinical-table1-baseline-cli)
  — Table 1 summaries and baseline comparisons.
- [clinical-regression-models-cli](https://github.com/871922384/clinical-regression-models-cli)
  — Table 2 regression models with forest plots.
- [clinical-agreement-reliability-cli](https://github.com/871922384/clinical-agreement-reliability-cli)
  — kappa, ICC, CCC, Bland-Altman.
- [clinical-trial-randomization-cli](https://github.com/871922384/clinical-trial-randomization-cli)
  — randomisation schemes with SHA-256 audit.
- [propensity-score-matching-cli](https://github.com/871922384/propensity-score-matching-cli)
  — PSM, IPTW and balance diagnostics.
- [survival-analysis-km-logrank-cli](https://github.com/871922384/survival-analysis-km-logrank-cli)
  — Kaplan-Meier, log-rank, Cox, C-index, RMST.
- [diagnostic-test-accuracy-cli](https://github.com/871922384/diagnostic-test-accuracy-cli)
  — 2x2 accuracy, DeLong AUC, decision curves.
- [medical-sample-size-calculator](https://github.com/871922384/medical-sample-size-calculator)
  — sample size and power formulas.
- [clinical-research-figure-templates](https://github.com/871922384/clinical-research-figure-templates)
  — publication-grade figure templates.
- [clinical-biostatistics-and-reporting-checklists](https://github.com/871922384/clinical-biostatistics-and-reporting-checklists)
  — CONSORT, STROBE, PRISMA, STARD, CARE, TRIPOD.
- [pubmed-doi-open-access-cli](https://github.com/871922384/pubmed-doi-open-access-cli)
  — DOI/PMID/PMCID metadata and open-access search.
- [open-biomedical-oa-journals](https://github.com/871922384/open-biomedical-oa-journals)
  — open-access biomedical journal dataset.
- [jikeyan-research-mcp](https://github.com/871922384/jikeyan-research-mcp)
  — MCP server and datasets for research workflows.
- [jikeyan-agent-skills](https://github.com/871922384/jikeyan-agent-skills)
  — agent skills for clinical research.
- [jikeyan-api](https://github.com/871922384/jikeyan-api) — research API service.
- [clinical-research-and-shift-templates](https://github.com/871922384/clinical-research-and-shift-templates)
  — project and submission templates.
- [awesome-free-clinical-research-tools](https://github.com/871922384/awesome-free-clinical-research-tools)
  — curated directory of free research tools.
- [global-shift-calendars-2027-ics](https://github.com/871922384/global-shift-calendars-2027-ics)
  — RFC 5545 shift calendars.
- [awesome-shift-work-schedules-and-ics-templates](https://github.com/871922384/awesome-shift-work-schedules-and-ics-templates)
  — shift-pattern reference and calendar templates.

Methodology pages on jikeyan.cn:

- [GRADE and certainty of evidence](https://jikeyan.cn/en/stats/grade-evidence-certainty/)
- [NNT, ARR and clinical significance](https://jikeyan.cn/en/stats/nnt-arr-clinical-significance/)
- [PRISMA 2020 systematic review guide](https://jikeyan.cn/en/stats/prisma-2020-systematic-review/)
- [Fixed vs random effects](https://jikeyan.cn/en/stats/meta-fixed-vs-random-effects/)
- [Heterogeneity, I² and the Egger test](https://jikeyan.cn/en/stats/meta-heterogeneity-i2-eggertest/)
- [PRISMA checklist](https://jikeyan.cn/checklists/prisma/)
- [PRISMA 2020 checklist guide](https://jikeyan.cn/en/guides/prisma-2020-checklist/)
- [Two-proportion calculator](https://jikeyan.cn/en/calculators/two-proportions/)
- [Survival log-rank calculator](https://jikeyan.cn/en/calculators/survival-logrank/)
- [Biostatistics decision library](https://jikeyan.cn/biostatistics/)

Glossary: [GRADE certainty](https://jikeyan.cn/en/glossary/grade-certainty/),
[number needed to treat](https://jikeyan.cn/en/glossary/number-needed-to-treat/),
[absolute risk reduction](https://jikeyan.cn/en/glossary/absolute-risk-reduction/),
[odds ratio](https://jikeyan.cn/en/glossary/odds-ratio/),
[relative risk](https://jikeyan.cn/en/glossary/relative-risk/),
[publication bias](https://jikeyan.cn/en/glossary/publication-bias/),
[I² heterogeneity](https://jikeyan.cn/en/glossary/i-squared-heterogeneity/),
[forest plot](https://jikeyan.cn/en/glossary/forest-plot/),
[power analysis](https://jikeyan.cn/en/glossary/power-analysis/),
[confidence interval](https://jikeyan.cn/en/glossary/confidence-interval/).

### Methodological boundaries

- **Aggregate data only.** The tool consumes review-level effects, not individual
  participant data, and performs no patient-level collection.
- **OIS is a screening aid.** It uses the standard two-proportion normal approximation
  with equal allocation; it is not a substitute for a trial-specific power calculation,
  and it does not model clustering, stratification or loss to follow-up.
- **GRADE judgements remain human.** Domain levels and reasons must come from the review
  team; the library only applies, documents and formats them.
- **No recommendations.** The output is an evidence summary, not a guideline decision,
  diagnosis, or treatment instruction.
- **No journal evaluation.** The project reports no journal metrics, rankings or
  submission endorsements, and does not bypass access controls.
- **Synthetic demo data.** Every bundled row is fabricated; no protected health
  information is present.

### References

- Guyatt GH, Oxman AD, Vist GE, et al. GRADE: an emerging consensus on rating quality of
  evidence and strength of recommendations. *BMJ*. 2008;336(7650):924-926.
- Guyatt GH, Oxman AD, Kunz R, et al. GRADE guidelines 6: rating the quality of evidence
  — imprecision. *J Clin Epidemiol*. 2011;64(12):1283-1293.
- Altman DG. Confidence intervals for the number needed to treat. *BMJ*.
  1998;317(7168):1309-1312.
- Higgins JPT, Thomas J, Chandler J, et al., eds. *Cochrane Handbook for Systematic
  Reviews of Interventions*, version 6.x. Chapters 15.4.4 and 12.5.
- Pogue JM, Yusuf S. Cumulating evidence from randomized trials: utilizing sequential
  monitoring boundaries. *Control Clin Trials*. 1997;18(6):580-593.
- Wichura MJ. Algorithm AS 241: the percentage points of the normal distribution.
  *Applied Statistics*. 1988;37(3):477-484.

Citation metadata: [`CITATION.cff`](CITATION.cff). License: MIT.

---

## 中文

### 这是什么

一个**零第三方依赖**的 Python 库与 `grade-sof` 命令行工具，用于 **GRADE 证据质量分级**
和 **Summary of Findings（证据概要表）** 的自动生成：

- 依据对照组基线风险 `ACR`，把合并 **OR / RR / HR** 精确换算为每 1,000 例的绝对风险；
- 计算绝对风险差与 **NNTB / NNTH**，置信区间跨越无效线时按 Altman (1998) 规范输出
  `NNTB X to ∞ to NNTH Y`；
- 5 个降级维度（偏倚风险、不一致性、间接性、不精确性、发表偏倚）与 3 个升级维度
  （大效应、剂量-反应、可能的混杂），带编号脚注，最终级别夹限在 `[1, 4]`；
- 可选 **OIS（最优信息量）** 检核，辅助 `imprecision` 判断；
- 一次输入，导出 **Markdown / LaTeX booktabs / Word HTML / CSV / JSON / SVG** 六种格式。

> **仅用于方法学研究与排版。** 仓库内所有数据均为合成示例，不含真实患者记录；
> 不构成诊断、治疗建议或指南推荐，也不用于采集患者数据。

### 安装

```bash
git clone https://github.com/871922384/clinical-evidence-grading-grade-cli.git
cd clinical-evidence-grading-grade-cli
pip install -e .
grade-sof --version
```

### 快速开始

```bash
# 完整证据概要表
grade-sof sof data/grade_sof_demo.json --format md
grade-sof sof data/grade_sof_demo.json --format latex -o sof.tex
grade-sof sof data/grade_sof_demo.json --format svg   -o gallery/grade_sof_demo.svg

# 单结局绝对风险
grade-sof risk --measure or --effect 0.72 --ci-low 0.55 --ci-high 0.94 --acr 0.15

# 最优信息量
grade-sof ois --p1 0.22 --p2 0.1936 --alpha 0.05 --power 0.80
```

`sof` 支持 `--lang zh` 输出中文表头。输入可以是 JSON 或 CSV，二者渲染结果完全一致。

### 与 R 4.6.1 对账

[`examples/r_grade_cross_check.R`](examples/r_grade_cross_check.R) 仅使用 R base
（不加载任何第三方包），独立实现同一套公式，读取同一份合成 CSV 并输出机器可读结果。
测试套件解析该输出并要求误差 ≤ 1e-9；实测 **34 项浮点比较全部逐位相同（Δ = 0）**，
GRADE 整数分级也完全一致。逆正态分位数采用 Wichura AS241 算法，与 R 的 `qnorm`
使用同一算法，因此 OIS 不引入近似误差。

### 方法学边界

- 只处理聚合数据（研究级效应量），不处理个体数据，也不采集患者信息。
- OIS 是筛查工具，采用两组等样本量的正态近似，不能替代针对具体试验的样本量估算。
- 降级/升级的判断必须由研究团队给出，本库负责计算、记录与排版，不替使用者做判断。
- 输出是证据概要，不是诊断、治疗或指南推荐。
- 不提供期刊评价、投稿背书，也不绕过任何访问控制。
- 全部示例数据为合成数据。

### 生态仓库

- [clinical-evidence-grading-grade-cli](https://github.com/871922384/clinical-evidence-grading-grade-cli)（本仓库）
- [meta-analysis-calculator-cli](https://github.com/871922384/meta-analysis-calculator-cli)
- [clinical-table1-baseline-cli](https://github.com/871922384/clinical-table1-baseline-cli)
- [clinical-regression-models-cli](https://github.com/871922384/clinical-regression-models-cli)
- [clinical-agreement-reliability-cli](https://github.com/871922384/clinical-agreement-reliability-cli)
- [clinical-trial-randomization-cli](https://github.com/871922384/clinical-trial-randomization-cli)
- [propensity-score-matching-cli](https://github.com/871922384/propensity-score-matching-cli)
- [survival-analysis-km-logrank-cli](https://github.com/871922384/survival-analysis-km-logrank-cli)
- [diagnostic-test-accuracy-cli](https://github.com/871922384/diagnostic-test-accuracy-cli)
- [medical-sample-size-calculator](https://github.com/871922384/medical-sample-size-calculator)
- [clinical-research-figure-templates](https://github.com/871922384/clinical-research-figure-templates)
- [clinical-biostatistics-and-reporting-checklists](https://github.com/871922384/clinical-biostatistics-and-reporting-checklists)
- [pubmed-doi-open-access-cli](https://github.com/871922384/pubmed-doi-open-access-cli)
- [open-biomedical-oa-journals](https://github.com/871922384/open-biomedical-oa-journals)
- [jikeyan-research-mcp](https://github.com/871922384/jikeyan-research-mcp)
- [jikeyan-agent-skills](https://github.com/871922384/jikeyan-agent-skills)
- [jikeyan-api](https://github.com/871922384/jikeyan-api)
- [clinical-research-and-shift-templates](https://github.com/871922384/clinical-research-and-shift-templates)
- [awesome-free-clinical-research-tools](https://github.com/871922384/awesome-free-clinical-research-tools)
- [global-shift-calendars-2027-ics](https://github.com/871922384/global-shift-calendars-2027-ics)
- [awesome-shift-work-schedules-and-ics-templates](https://github.com/871922384/awesome-shift-work-schedules-and-ics-templates)

站内延伸阅读：[GRADE 与证据质量](https://jikeyan.cn/en/stats/grade-evidence-certainty/)、
[NNT 与临床意义](https://jikeyan.cn/en/stats/nnt-arr-clinical-significance/)、
[PRISMA 2020 指南](https://jikeyan.cn/en/stats/prisma-2020-systematic-review/)、
[固定效应与随机效应](https://jikeyan.cn/en/stats/meta-fixed-vs-random-effects/)、
[异质性 I² 与 Egger 检验](https://jikeyan.cn/en/stats/meta-heterogeneity-i2-eggertest/)、
[PRISMA 清单](https://jikeyan.cn/checklists/prisma/)、
[PRISMA 2020 清单指南](https://jikeyan.cn/en/guides/prisma-2020-checklist/)、
[两样本率计算器](https://jikeyan.cn/en/calculators/two-proportions/)、
[生存 log-rank 计算器](https://jikeyan.cn/en/calculators/survival-logrank/)、
[生物统计决策库](https://jikeyan.cn/biostatistics/)。

### 引用与许可

引用信息见 [`CITATION.cff`](CITATION.cff)。MIT License，详见 [LICENSE](LICENSE)。
