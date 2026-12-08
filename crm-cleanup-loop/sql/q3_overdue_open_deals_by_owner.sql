-- Q3. Open deals whose close_date is before today, per deal owner.
SELECT
    owner,
    count(*)     AS overdue_deals,
    sum(amount)  AS overdue_amount
FROM read_csv('crm/deals.csv')
WHERE stage NOT IN ('Closed Won', 'Closed Lost')
  AND close_date < current_date
GROUP BY owner
ORDER BY overdue_amount DESC;
