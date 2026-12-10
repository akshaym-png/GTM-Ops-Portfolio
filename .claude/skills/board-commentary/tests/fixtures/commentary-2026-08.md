<!--period:2026-08-->
# Board commentary: 2026-08

*Fictional company. Source: `board-metrics/output/`, check.py passed on 2026-12-09. Definitions: `board-metrics/DEFINITIONS.md`.*

## Headline

ARR ended the month at <!--src:bridge.end_arr@2026-08-->$5,023,200, down from <!--src:bridge.start_arr@2026-08-->$5,361,600, on only <!--src:bridge.new_arr@2026-08-->$25,200 of new ARR. NRR was <!--src:retention.nrr_pct@2026-08-->69.8%. GRR was <!--src:retention.grr_pct@2026-08-->54.1%: before any expansion, the customers paying a year ago still pay <!--src:retention.cohort_arr_now_capped@2026-08-->$548,400 of the <!--src:retention.cohort_arr_then@2026-08-->$1,014,000 they paid then.
Two open data flags change this month's figures. A mis-keyed balance for C140 (E00146) overstates start ARR, understates expansion and overstates contraction. A mis-keyed balance for C150 (E00075) overstates start ARR and end ARR. Neither affects NRR or GRR this month.

## ARR bridge

| Start | New | Reactivation | Expansion | Contraction | Churn | End |
|---:|---:|---:|---:|---:|---:|---:|
| <!--src:bridge.start_arr@2026-08-->$5,361,600 | <!--src:bridge.new_arr@2026-08-->$25,200 | <!--src:bridge.reactivation_arr@2026-08-->$7,200 | <!--src:bridge.expansion_arr@2026-08-->$432,000 | <!--src:bridge.contraction_arr@2026-08-->-$370,800 | <!--src:bridge.churn_arr@2026-08-->-$432,000 | <!--src:bridge.end_arr@2026-08-->$5,023,200 |

## What moved

- Churn (<!--src:bridge.churn_arr@2026-08-->-$432,000) and contraction (<!--src:bridge.contraction_arr@2026-08-->-$370,800) together outweighed expansion (<!--src:bridge.expansion_arr@2026-08-->$432,000) and new ARR.
- Most of the reported contraction is the C140 data flag below, not a real downgrade.
- Reactivations brought back <!--src:bridge.reactivation_arr@2026-08-->$7,200, reported on its own line, apart from new ARR, which counts first-time customers only.

## Retention

The <!--src:retention.cohort_customers@2026-08-->25 customers paying at the end of <!--src:retention.base_month@2026-08-->2025-08 paid <!--src:retention.cohort_arr_then@2026-08-->$1,014,000 of ARR then. Counting no customer above what they paid then, they pay <!--src:retention.cohort_arr_now_capped@2026-08-->$548,400 now: that's what's left before any expansion, and it gives GRR of <!--src:retention.grr_pct@2026-08-->54.1%. With expansion they pay <!--src:retention.cohort_arr_now@2026-08-->$708,000, an NRR of <!--src:retention.nrr_pct@2026-08-->69.8%. The cohort is measured on what those same customers pay now. It's a small cohort, so one or two customers move these a lot.

## Open data flags

The what-ifs rerun the same queries on a corrected copy of the log. Reported figures and `events.csv` are unchanged, and every flag stays open in the log.

**mrr_after mismatch, C140, E00146.** <!--src:flags.note@E00146-->mrr_after is 73500 but the running total of mrr_change is 37500 (off by 36000)<!--/src-->. The next event, E00195 on 2026-08-20, resets the balance, so the bridge books the drop as contraction.

| Metric | Reported | If corrected | Change |
|---|---:|---:|---:|
| Start ARR | <!--src:flag_impact.reported@mrr_after_mismatch:C140|start_arr|2026-08-->$5,361,600 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C140|start_arr|2026-08-->$4,929,600 | <!--src:flag_impact.change@mrr_after_mismatch:C140|start_arr|2026-08-->-$432,000 |
| Expansion | <!--src:flag_impact.reported@mrr_after_mismatch:C140|expansion_arr|2026-08-->$432,000 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C140|expansion_arr|2026-08-->$522,000 | <!--src:flag_impact.change@mrr_after_mismatch:C140|expansion_arr|2026-08-->+$90,000 |
| Contraction | <!--src:flag_impact.reported@mrr_after_mismatch:C140|contraction_arr|2026-08-->-$370,800 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C140|contraction_arr|2026-08-->-$28,800 | <!--src:flag_impact.change@mrr_after_mismatch:C140|contraction_arr|2026-08-->+$342,000 |

**mrr_after mismatch, C150, E00075.** <!--src:flags.note@E00075-->mrr_after is 23500 but the running total of mrr_change is 22500 (off by 1000)<!--/src-->. The wrong balance carries forward from January.

| Metric | Reported | If corrected | Change |
|---|---:|---:|---:|
| Start ARR | <!--src:flag_impact.reported@mrr_after_mismatch:C150|start_arr|2026-08-->$5,361,600 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|start_arr|2026-08-->$5,349,600 | <!--src:flag_impact.change@mrr_after_mismatch:C150|start_arr|2026-08-->-$12,000 |
| End ARR | <!--src:flag_impact.reported@mrr_after_mismatch:C150|end_arr|2026-08-->$5,023,200 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|end_arr|2026-08-->$5,011,200 | <!--src:flag_impact.change@mrr_after_mismatch:C150|end_arr|2026-08-->-$12,000 |

- C004 cancel + new on the same day (E00276, E00277): no effect on 2026-08 figures.
- C015 one-month spike (E00004, E00006): no effect on 2026-08 figures.
- C032 duplicate (E00102): no effect on 2026-08 figures.
- C146 duplicate (E00228): no effect on 2026-08 figures.
