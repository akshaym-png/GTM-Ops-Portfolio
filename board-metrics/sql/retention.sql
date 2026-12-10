-- Trailing-12-month NRR and GRR, cohort snapshot (DEFINITIONS.md, D2).
-- Cohort: customers paying at the end of the month 12 months earlier (base_month).
--   NRR = their ARR now / their ARR then
--   GRR = their ARR now, each capped at what it was then / their ARR then
-- One row per month that has a base month 12 months back inside the data.
-- MRR at month end is worked out exactly as in bridge.sql. Runs on the raw log.

WITH events AS (
    SELECT * FROM read_csv('events.csv', header = true, columns = {
        'event_id': 'VARCHAR', 'customer_id': 'VARCHAR', 'customer_name': 'VARCHAR',
        'event_date': 'DATE', 'event_type': 'VARCHAR', 'mrr_change': 'BIGINT',
        'mrr_after': 'BIGINT', 'plan': 'VARCHAR'})
),

months AS (
    SELECT unnest(generate_series(
        (SELECT date_trunc('month', min(event_date)) FROM events),
        (SELECT date_trunc('month', max(event_date)) FROM events),
        INTERVAL 1 MONTH))::DATE AS month
),

last_in_month AS (
    SELECT customer_id, date_trunc('month', event_date)::DATE AS month, mrr_after
    FROM events
    QUALIFY row_number() OVER (
        PARTITION BY customer_id, date_trunc('month', event_date)
        ORDER BY event_date DESC, event_id DESC) = 1
),

customers AS (SELECT DISTINCT customer_id FROM events),

mrr_by_month AS (
    SELECT c.customer_id, m.month,
        coalesce(last_value(l.mrr_after IGNORE NULLS) OVER (
            PARTITION BY c.customer_id ORDER BY m.month
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 0) AS end_mrr
    FROM customers c
    CROSS JOIN months m
    LEFT JOIN last_in_month l ON l.customer_id = c.customer_id AND l.month = m.month
)

SELECT
    strftime(now.month, '%Y-%m')                    AS month,
    strftime(base.month, '%Y-%m')                   AS base_month,
    count(*)                                        AS cohort_customers,
    12 * sum(base.end_mrr)                          AS cohort_arr_then,
    12 * sum(now.end_mrr)                           AS cohort_arr_now,
    12 * sum(least(now.end_mrr, base.end_mrr))      AS cohort_arr_now_capped,
    round(100.0 * sum(now.end_mrr) / sum(base.end_mrr), 1)                     AS nrr_pct,
    round(100.0 * sum(least(now.end_mrr, base.end_mrr)) / sum(base.end_mrr), 1) AS grr_pct
FROM mrr_by_month base
JOIN mrr_by_month now
  ON now.customer_id = base.customer_id
 AND now.month = base.month + INTERVAL 12 MONTH
WHERE base.end_mrr > 0
GROUP BY now.month, base.month
ORDER BY now.month;
