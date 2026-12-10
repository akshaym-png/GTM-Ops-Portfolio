-- Suspected data issues in events.csv, one row per flagged event.
-- This only flags. Nothing here changes or drops events, and bridge.sql / retention.sql
-- run on the raw log. Planted issues are listed in generate_events.py's header.

WITH events AS (
    SELECT * FROM read_csv('events.csv', header = true, columns = {
        'event_id': 'VARCHAR', 'customer_id': 'VARCHAR', 'customer_name': 'VARCHAR',
        'event_date': 'DATE', 'event_type': 'VARCHAR', 'mrr_change': 'BIGINT',
        'mrr_after': 'BIGINT', 'plan': 'VARCHAR'})
),

-- 1. Duplicates: same as an earlier event in every column except event_id.
dup_ranked AS (
    SELECT *,
        row_number()  OVER same_event AS copy_no,
        first_value(event_id) OVER same_event AS original_id
    FROM events
    WINDOW same_event AS (
        PARTITION BY customer_id, event_date, event_type, mrr_change, mrr_after, plan
        ORDER BY event_id)
),
duplicates AS (
    SELECT event_id, customer_id, 'duplicate' AS issue,
        format('same customer, date, type, amounts and plan as {}', original_id) AS note
    FROM dup_ranked
    WHERE copy_no > 1
),

-- The remaining checks run on the log with duplicates set aside.
deduped AS (
    SELECT * EXCLUDE (copy_no, original_id) FROM dup_ranked WHERE copy_no = 1
),

-- 2. A cancel and a new for the same customer on the same day: a suspected mis-coded
--    downgrade (D3 says flag before netting). Both events are flagged.
cancel_new AS (
    SELECT c.customer_id, c.event_date,
        c.event_id AS cancel_id, n.event_id AS new_id,
        -c.mrr_change AS mrr_before, n.mrr_after AS mrr_after
    FROM deduped c
    JOIN deduped n
      ON n.customer_id = c.customer_id
     AND n.event_date  = c.event_date
     AND c.event_type  = 'cancel'
     AND n.event_type  = 'new'
),
cancel_new_flags AS (
    SELECT unnest([cancel_id, new_id]) AS event_id, customer_id,
        'cancel_new_same_day' AS issue,
        format('cancel + new on {}: MRR {} -> {}, looks like a downgrade of {} ({} and {})',
               event_date, mrr_before, mrr_after, mrr_after - mrr_before, cancel_id, new_id) AS note
    FROM cancel_new
),

-- 3. One-month spike: an increase whose very next event, in the following calendar month,
--    takes MRR back down to a third or less of the peak while the customer keeps paying.
--    That is the shape of an annual contract posted as one month at 12x. Both events flagged.
sequenced AS (
    SELECT *,
        lead(event_id)   OVER by_customer AS next_id,
        lead(event_date) OVER by_customer AS next_date,
        lead(mrr_change) OVER by_customer AS next_change,
        lead(mrr_after)  OVER by_customer AS next_after
    FROM deduped
    WINDOW by_customer AS (PARTITION BY customer_id ORDER BY event_date, event_id)
),
spikes AS (
    SELECT * FROM sequenced
    WHERE mrr_change > 0
      AND next_change < 0
      AND next_after > 0
      AND date_diff('month', date_trunc('month', event_date), date_trunc('month', next_date)) = 1
      AND mrr_after >= 3 * next_after
),
spike_flags AS (
    SELECT unnest([event_id, next_id]) AS event_id, customer_id,
        'one_month_spike' AS issue,
        format('MRR up to {} on {} ({}), back to {} on {} ({}): {:.1f}x; possible annual contract posted as one month',
               mrr_after, event_date, event_id, next_after, next_date, next_id,
               mrr_after / next_after) AS note
    FROM spikes
),

-- 4. mrr_after doesn't match the running total: the customer's cumulative sum of
--    mrr_change (duplicates excluded) up to and including this event.
running AS (
    SELECT *,
        sum(mrr_change) OVER (PARTITION BY customer_id ORDER BY event_date, event_id
                              ROWS UNBOUNDED PRECEDING) AS running_total
    FROM deduped
),
mismatch_flags AS (
    SELECT event_id, customer_id, 'mrr_after_mismatch' AS issue,
        format('mrr_after is {} but the running total of mrr_change is {} (off by {})',
               mrr_after, running_total, mrr_after - running_total) AS note
    FROM running
    WHERE mrr_after <> running_total
)

SELECT * FROM duplicates
UNION ALL SELECT * FROM cancel_new_flags
UNION ALL SELECT * FROM spike_flags
UNION ALL SELECT * FROM mismatch_flags
ORDER BY event_id, issue;
