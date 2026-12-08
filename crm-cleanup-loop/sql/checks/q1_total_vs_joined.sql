-- Check: open pipeline total from deals alone vs. after INNER and LEFT JOIN to accounts.
WITH open AS (
    SELECT * FROM read_csv('crm/deals.csv')
    WHERE stage NOT IN ('Closed Won', 'Closed Lost')
), acc AS (SELECT * FROM read_csv('crm/accounts.csv'))
SELECT 'deals file alone' AS source, count(*) AS open_deals, sum(amount) AS open_amount FROM open
UNION ALL
SELECT 'inner join', count(*), sum(o.amount) FROM open o JOIN acc a ON o.account_id = a.account_id
UNION ALL
SELECT 'left join',  count(*), sum(o.amount) FROM open o LEFT JOIN acc a ON o.account_id = a.account_id;
