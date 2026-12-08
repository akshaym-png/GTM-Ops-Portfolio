-- Check: Q1 with INNER JOIN and LEFT JOIN side by side.
WITH open AS (
    SELECT * FROM read_csv('crm/deals.csv')
    WHERE stage NOT IN ('Closed Won', 'Closed Lost')
), acc AS (SELECT * FROM read_csv('crm/accounts.csv')),
inner_q AS (
    SELECT a.region, count(*) AS deals, sum(o.amount) AS amount
    FROM open o JOIN acc a ON o.account_id = a.account_id GROUP BY a.region
), left_q AS (
    SELECT a.region, count(*) AS deals, sum(o.amount) AS amount
    FROM open o LEFT JOIN acc a ON o.account_id = a.account_id GROUP BY a.region
)
SELECT l.region,
       i.deals  AS inner_deals, i.amount AS inner_amount,
       l.deals  AS left_deals,  l.amount AS left_amount
FROM left_q l LEFT JOIN inner_q i ON l.region IS NOT DISTINCT FROM i.region
ORDER BY l.amount DESC;
