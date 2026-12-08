-- Check: open deals an INNER JOIN drops, and why.
SELECT d.deal_id, d.account_id, d.name, d.stage, d.amount,
       'account_id not in accounts.csv' AS why
FROM read_csv('crm/deals.csv') AS d
ANTI JOIN read_csv('crm/accounts.csv') AS a
    ON d.account_id = a.account_id
WHERE d.stage NOT IN ('Closed Won', 'Closed Lost')
ORDER BY d.deal_id;
