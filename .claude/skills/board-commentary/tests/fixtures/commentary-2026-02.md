<!--period:2026-02-->
# Board commentary: 2026-02

*Fictional company. Source: `board-metrics/output/`, check.py passed on 2026-12-09. Definitions: `board-metrics/DEFINITIONS.md`.*

## Headline

ARR ended the month at <!--src:bridge.end_arr@2026-02-->$2,550,000, with <!--src:bridge.new_arr@2026-02-->$154,800 of new ARR. Reported NRR was <!--src:retention.nrr_pct@2026-02-->14.1%. GRR was <!--src:retention.grr_pct@2026-02-->12.4%: before any expansion, the <!--src:retention.cohort_customers@2026-02-->4 customers paying a year ago still pay <!--src:retention.cohort_arr_now_capped@2026-02-->$25,200 of the <!--src:retention.cohort_arr_then@2026-02-->$204,000 they paid then.
Two open data flags change this month's figures. The C015 one-month spike (E00004, E00006) sits in the retention base month and drags NRR and GRR down. A mis-keyed balance for C150 (E00075) overstates start ARR and end ARR.

## ARR bridge

| Start | New | Reactivation | Expansion | Contraction | Churn | End |
|---:|---:|---:|---:|---:|---:|---:|
| <!--src:bridge.start_arr@2026-02-->$2,454,000 | <!--src:bridge.new_arr@2026-02-->$154,800 | <!--src:bridge.reactivation_arr@2026-02-->$0 | <!--src:bridge.expansion_arr@2026-02-->$3,600 | <!--src:bridge.contraction_arr@2026-02-->-$30,000 | <!--src:bridge.churn_arr@2026-02-->-$32,400 | <!--src:bridge.end_arr@2026-02-->$2,550,000 |

## What moved

- New ARR (<!--src:bridge.new_arr@2026-02-->$154,800) carried the month.
- Churn (<!--src:bridge.churn_arr@2026-02-->-$32,400) and contraction (<!--src:bridge.contraction_arr@2026-02-->-$30,000) were each far larger than expansion (<!--src:bridge.expansion_arr@2026-02-->$3,600).
- No reactivations (<!--src:bridge.reactivation_arr@2026-02-->$0).

## Retention

The <!--src:retention.cohort_customers@2026-02-->4 customers paying at the end of <!--src:retention.base_month@2026-02-->2025-02 paid <!--src:retention.cohort_arr_then@2026-02-->$204,000 of ARR then. Counting no customer above what they paid then, they pay <!--src:retention.cohort_arr_now_capped@2026-02-->$25,200 now: that's what's left before any expansion, and it gives GRR of <!--src:retention.grr_pct@2026-02-->12.4%. With expansion they pay <!--src:retention.cohort_arr_now@2026-02-->$28,800, an NRR of <!--src:retention.nrr_pct@2026-02-->14.1%. The cohort is measured on what those same customers pay now. With a cohort this small, and one of the four carrying the C015 spike in its base, the reported NRR and GRR shouldn't be read as a trend.

## Open data flags

The what-ifs rerun the same queries on a corrected copy of the log. Reported figures and `events.csv` are unchanged, and every flag stays open in the log.

**One-month spike, C015, E00004 and E00006.** <!--src:flags.note@E00004-->MRR up to 10800 on 2025-02-24 (E00004), back to 900 on 2025-03-24 (E00006): 12.0x; possible annual contract posted as one month<!--/src-->.

| Metric | Reported | If corrected | Change |
|---|---:|---:|---:|
| NRR | <!--src:flag_impact.reported@one_month_spike:C015|nrr_pct|2026-02-->14.1% | <!--src:flag_impact.if_corrected@one_month_spike:C015|nrr_pct|2026-02-->33.8% | <!--src:flag_impact.change@one_month_spike:C015|nrr_pct|2026-02-->+19.7 pts |
| GRR | <!--src:flag_impact.reported@one_month_spike:C015|grr_pct|2026-02-->12.4% | <!--src:flag_impact.if_corrected@one_month_spike:C015|grr_pct|2026-02-->29.6% | <!--src:flag_impact.change@one_month_spike:C015|grr_pct|2026-02-->+17.2 pts |

**mrr_after mismatch, C150, E00075.** <!--src:flags.note@E00075-->mrr_after is 23500 but the running total of mrr_change is 22500 (off by 1000)<!--/src-->.

| Metric | Reported | If corrected | Change |
|---|---:|---:|---:|
| Start ARR | <!--src:flag_impact.reported@mrr_after_mismatch:C150|start_arr|2026-02-->$2,454,000 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|start_arr|2026-02-->$2,442,000 | <!--src:flag_impact.change@mrr_after_mismatch:C150|start_arr|2026-02-->-$12,000 |
| End ARR | <!--src:flag_impact.reported@mrr_after_mismatch:C150|end_arr|2026-02-->$2,550,000 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|end_arr|2026-02-->$2,538,000 | <!--src:flag_impact.change@mrr_after_mismatch:C150|end_arr|2026-02-->-$12,000 |

- C004 cancel + new on the same day (E00276, E00277): no effect on 2026-02 figures.
- C140 mrr_after mismatch (E00146): no effect on 2026-02 figures.
- C032 duplicate (E00102): no effect on 2026-02 figures.
- C146 duplicate (E00228): no effect on 2026-02 figures.
