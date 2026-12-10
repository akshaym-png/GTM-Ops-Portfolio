-- Monthly ARR bridge, in dollars of ARR (MRR x 12). Definitions: DEFINITIONS.md.
--   start_arr + new + reactivation + expansion + contraction + churn = end_arr
--   (contraction and churn are negative).
-- D3: each customer's movement is netted per calendar month: compare their MRR at the end
-- of last month with their MRR at the end of this month, then classify the difference.
-- D1: a customer at 0 who had paid before counts as reactivation, not new.
-- Runs on the raw log. Flagged events (flags.sql) are included as recorded.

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

-- Each customer's last event in each month they had events (same-day ties by event_id).
last_in_month AS (
    SELECT customer_id, date_trunc('month', event_date)::DATE AS month, mrr_after
    FROM events
    QUALIFY row_number() OVER (
        PARTITION BY customer_id, date_trunc('month', event_date)
        ORDER BY event_date DESC, event_id DESC) = 1
),

first_month AS (
    SELECT customer_id, min(date_trunc('month', event_date))::DATE AS first_month
    FROM events GROUP BY customer_id
),

-- MRR at each month end: the latest event's mrr_after, carried forward; 0 before any event.
mrr_by_month AS (
    SELECT f.customer_id, m.month, f.first_month,
        coalesce(last_value(l.mrr_after IGNORE NULLS) OVER (
            PARTITION BY f.customer_id ORDER BY m.month
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 0) AS end_mrr
    FROM first_month f
    CROSS JOIN months m
    LEFT JOIN last_in_month l ON l.customer_id = f.customer_id AND l.month = m.month
),

with_start AS (
    SELECT *,
        coalesce(lag(end_mrr) OVER (PARTITION BY customer_id ORDER BY month), 0) AS start_mrr
    FROM mrr_by_month
),

classified AS (
    SELECT month, start_mrr, end_mrr, end_mrr - start_mrr AS delta,
        CASE
            WHEN end_mrr = start_mrr               THEN NULL
            WHEN start_mrr = 0 AND month = first_month THEN 'new'
            WHEN start_mrr = 0                     THEN 'reactivation'
            WHEN end_mrr = 0                       THEN 'churn'
            WHEN end_mrr > start_mrr               THEN 'expansion'
            ELSE                                        'contraction'
        END AS movement
    FROM with_start
)

SELECT
    strftime(month, '%Y-%m') AS month,
    12 * sum(start_mrr)                                                   AS start_arr,
    12 * coalesce(sum(delta) FILTER (WHERE movement = 'new'), 0)          AS new_arr,
    12 * coalesce(sum(delta) FILTER (WHERE movement = 'reactivation'), 0) AS reactivation_arr,
    12 * coalesce(sum(delta) FILTER (WHERE movement = 'expansion'), 0)    AS expansion_arr,
    12 * coalesce(sum(delta) FILTER (WHERE movement = 'contraction'), 0)  AS contraction_arr,
    12 * coalesce(sum(delta) FILTER (WHERE movement = 'churn'), 0)        AS churn_arr,
    12 * sum(end_mrr)                                                     AS end_arr
FROM classified
GROUP BY month
ORDER BY month;
