-- Q2. Win rate by deal owner, closed deals only (open deals excluded).
-- win_rate = Closed Won count / (Closed Won + Closed Lost) count.
-- won_missing_amount counts Closed Won deals with no amount (they add 0 to won_amount).
SELECT
    owner,
    count(*) FILTER (WHERE stage = 'Closed Won')                      AS won,
    count(*) FILTER (WHERE stage = 'Closed Lost')                     AS lost,
    round(count(*) FILTER (WHERE stage = 'Closed Won') / count(*), 3) AS win_rate,
    sum(amount) FILTER (WHERE stage = 'Closed Won')                   AS won_amount,
    count(*) FILTER (WHERE stage = 'Closed Won' AND amount IS NULL)   AS won_missing_amount
FROM read_csv('crm/deals.csv')
WHERE stage IN ('Closed Won', 'Closed Lost')
GROUP BY owner
ORDER BY win_rate DESC, won_amount DESC;
