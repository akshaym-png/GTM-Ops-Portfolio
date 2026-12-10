<!--period:{YYYY-MM}-->
# Board commentary: {YYYY-MM}

*Fictional company. Source: `board-metrics/output/`, check.py passed on {run date}. Definitions: `board-metrics/DEFINITIONS.md`.*

## Headline

{Two or three sentences: end ARR, new ARR and NRR, each tagged. Then GRR and its meaning in dollars: tagged grr_pct, cohort_arr_now_capped and cohort_arr_then (SKILL.md section 4).}
{One sentence per flag group that changes this month's figures: its event_ids and the affected lines, by name. Omit if none.}

## ARR bridge

| Start | New | Reactivation | Expansion | Contraction | Churn | End |
|---:|---:|---:|---:|---:|---:|---:|
| {tagged bridge.* cells for the month} |

## What moved

- {3 or 4 bullets: largest and zero lines, in words, quoting tagged figures. No causes the data doesn't show. Negative lines take "was", never a loss verb.}

## Retention

{All tagged: cohort_customers paying at the end of base_month; cohort_arr_then (paid then); cohort_arr_now_capped (left before any expansion, gives GRR); cohort_arr_now (with expansion, gives NRR). One plain sentence on how the cohort is chosen, from DEFINITIONS.md. No D-codes.}

## Open data flags

{One line: what-ifs only; reported figures and events.csv are unchanged; every flag stays open in the log.}

{One block per flag group that changes this month's figures:}

**{issue}, {customer}, {event_ids}.** <!--src:flags.note@{event_id}-->{note}<!--/src-->

| Metric | Reported | If corrected | Change |
|---|---:|---:|---:|
| {only non-zero rows for the month, each cell tagged flag_impact.reported / if_corrected / change} |

- {One line per flag group with no effect this month: customer, event_ids, "no effect on {YYYY-MM} figures", and a reason of 12 words or fewer. No flags.csv note.}
