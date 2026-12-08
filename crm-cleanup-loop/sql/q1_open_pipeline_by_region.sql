-- Q1. Open pipeline (stage not Closed Won / Closed Lost) by account region.
-- region lives on accounts, so deals are joined to accounts.
-- LEFT JOIN so deals whose account doesn't exist stay in (region shows as NULL).
SELECT
    a.region,
    count(*)       AS open_deals,
    sum(d.amount)  AS open_amount
FROM read_csv('crm/deals.csv') AS d
LEFT JOIN read_csv('crm/accounts.csv') AS a
    ON d.account_id = a.account_id
WHERE d.stage NOT IN ('Closed Won', 'Closed Lost')
GROUP BY a.region
ORDER BY open_amount DESC;
