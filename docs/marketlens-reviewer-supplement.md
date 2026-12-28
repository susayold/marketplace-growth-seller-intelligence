# MarketLens: reviewer supplement for the published analysis

**Status:** Read-only review of the historical release. These receipts and wording recommendations do not supersede the PDF, Power BI project, or any published metric. Repository evidence is pinned to [`10f1477`](https://github.com/susayold/marketplace-growth-seller-intelligence/tree/10f1477ca13a68385f0e1c8ede6ce4768c5066e6).

## Retention: what a reader can see

- The [live Activation & Retention section](https://susayold.github.io/marketplace-growth-seller-intelligence/?page=3#dashboard) opens a [static page-3 image](https://susayold.github.io/marketplace-growth-seller-intelligence/assets/dashboard/page-3.png?v=final-20260925), with a separate [seven-page PDF download](https://susayold.github.io/marketplace-growth-seller-intelligence/assets/final-market-dashboard.pdf?v=final-20260925#page=3). The image and PDF matrix show rows only through a partly visible January 2018 row. The June, July, and August rows below were **not visible** on either static surface. The browser route and links were checked at 1,400 px and 390 px; the PDF itself was rendered and inspected. Power BI Desktop was not run.
- The [README limitation](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/README.md#L21-L24) says incomplete periods and unobservable cohorts are excluded or flagged. The [Power BI matrix definition](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/deliverables/powerbi/final%20market%20dashboard.Report/definition/pages/2b3c4d5e6f708192a3b4/visuals/p3v3/visual.json#L35-L123) instead binds numeric R0–R3 directly, displayed as M0–M3. The [model import](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/deliverables/powerbi/final%20market%20dashboard.SemanticModel/definition/tables/RetentionCohort.tmdl#L37-L42) reads the [matrix CSV](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/deliverables/powerbi/source-data/release_v3_final/reports/tables/powerbi_retention_cohort.csv#L22-L24), which does not carry a follow-up flag.

### What the underlying release records

The [period audit](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/reports/qa/period_completeness.csv#L24-L26) marks August 2018 complete and September incomplete (16 raw orders, one active day). All three cells below use September as the outcome month. The [source counts](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/deliverables/powerbi/source-data/release_v3_final/reports/tables/mart_seller_cohort.csv#L142-L157) record them as eligible; they should not be interpreted as observed full-month 0% retention.

| Cohort / month of follow-up | Historical export | How to read it |
| --- | ---: | --- |
| June 2018 / M3 | 0 / 191 | Insufficient full-month follow-up |
| July 2018 / M2 | 0 / 190 | Insufficient full-month follow-up |
| August 2018 / M1 | 0 / 155 | Insufficient full-month follow-up |

The [cohort builder](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/src/build_project.py#L256-L272) gates eligibility by the last month with any seller activity; the [display table builder](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/scripts/build-powerbi-canonical-inputs.ps1#L190-L197) then pivots the rates without checking month completeness.

The linked-seller M3 analysis is a **different population**: [the June aggregate](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/reports/statistics/retention_cohort_outcome_cells.csv#L44) records 0 of 82 linked sellers, not 0 of 191. Its [eligibility code](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/src/build_consistency_repair.py#L360-L372) also admits partial follow-up and [feeds the speed comparison](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/src/build_consistency_repair.py#L451-L457). Do not quote the published 62.7% vs 22.7% M3 contrast as CV evidence until recomputed on complete windows.

### Run the retention cross-check

From the repository root with Python (standard library only):

```sh
python -B tools/marketlens_review/marketlens_retention_observability_audit.py \
  --reports-root deliverables/powerbi/source-data/release_v3_final/reports
python -B -m unittest discover -s tests/reviewer_marketlens -p 'test_*.py'
```

The audit prints a receipt on stdout with SHA-256 digests of its five inputs. It reconciles counts and rates to the published Power BI pivot, then applies the executive completeness flag as a **conservative reviewer rule** for M1–M3, not proof of full source capture. It identifies seven candidates to show as missing: three with a September 2018 target, two with a flagged December 2016 target, and two with no November 2016 calendar row. It keeps two 0-of-1 cells whose target months are complete, while recording that their cohort origin month was incomplete. It does not change inputs, refresh Power BI, or recompute the linked-seller M3 statistics.

## Two separate CV receipts: GMV proxy and first-sale activation

- **GMV proxy:** The [fanout audit](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/reports/qa/fanout_audit.csv#L1-L2) records **R$13,591,643.70** at order-item grain versus **R$14,209,115.34** after the naive join to payment rows. The **R$617,471.64 (4.54%)** difference is overstatement against the grain-safe total, not revenue, sales growth, or gains achieved by the project. The [reconciliation SQL](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/sql/06_quality/q07_gmv_reconciliation.sql) sums item prices and payments independently before comparing totals.
- **30-day activation:** The [fixed-window receipt](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/reports/statistics/activation_fixed_window.csv#L3) records **130 of 825 closed sellers with known day-30 status (15.8%)**. The [eligibility rule](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/src/build_consistency_repair.py#L141-L148) counts a first sale at or after the win and by day 30, or evidence that the observation reached day 30. An early sale already resolves the outcome; a seller without a sale and only 29 observed days is excluded. This is historical timing, not an onboarding intervention lift.

## Customer experience: keep monthly and all-period rates separate

The [website KPI](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/dist/index.html#L71) and [PDF page 5](https://susayold.github.io/marketplace-growth-seller-intelligence/assets/final-market-dashboard.pdf#page=5) place the all-period delivery rate (**8.1%**) beside the latest monthly change (**+5.9 pp**). Both figures are supported, but do not cover the same period.

| Period | Late / delivered orders | Rate |
| --- | ---: | ---: |
| Jul 2018 | 276 / 6,159 | 4.5% |
| Aug 2018 (last complete month) | 660 / 6,351 | 10.4% |
| All analysis periods | 7,826 / 96,478 | 8.1% |

**Suggested label (not published):** “Late delivery rate · Aug 2018: **10.4%**, up **5.9 percentage points** from Jul 2018 (**4.5%**).” Compute the difference from unrounded [monthly rates](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/deliverables/powerbi/source-data/release_v3_final/reports/tables/mart_marketplace_monthly.csv#L23-L24). If the all-period figure is retained, label it separately using the [delivery-status mart](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/deliverables/powerbi/source-data/release_v3_final/reports/tables/mart_order_experience.csv).

The [review comparison](https://github.com/susayold/marketplace-growth-seller-intelligence/blob/10f1477ca13a68385f0e1c8ede6ce4768c5066e6/deliverables/powerbi/source-data/release_v3_final/reports/statistics/late_review_effect.csv) uses a separate sample of **95,830** orders with usable delivery dates and review scores. An average order score of 2 or below occurred for **4,136 / 7,662** late orders (54.0%) versus **8,104 / 88,168** on-time or early orders (9.2%). That difference is observational, not a causal effect or evidence about repeat purchases.

## Release preservation

The live PDF and both checked-in copies match publication commit [`87de2a3`](https://github.com/susayold/marketplace-growth-seller-intelligence/commit/87de2a32c2ff7561771ee9eebc8cfba307a3bf19), SHA-256 `488e30011814bde5eb0749014c63dbeacca448aa0fae6884f0b10a7efc3a5f34`. The [historical tag](https://github.com/susayold/marketplace-growth-seller-intelligence/tree/v1.0-final) points to an earlier commit (`3002422`), not to this download. Keep the original PDF, PBIP, source tables, and release inventory as published. This note makes no new metric or release claim.

## Suggested website caveat (not published)

> **Retention follow-up.** Three cells in the Power BI data—June 2018 M3, July M2, and August M1—are stored as 0%, but all depend on an incomplete September. Read them as insufficient follow-up, not zero retention. These rows are outside the static page-3 preview. The M3 comparison by activation speed also includes partial follow-up and should not be used as a benchmark until recalculated. The 30-day first-sale metric is separate.
