-- Check: won + lost summed across owners must equal closed deals in the deals file.
WITH by_owner AS (
    SELECT owner,
           count(*) FILTER (WHERE stage = 'Closed Won')  AS won,
           count(*) FILTER (WHERE stage = 'Closed Lost') AS lost
    FROM read_csv('crm/deals.csv')
    WHERE stage IN ('Closed Won', 'Closed Lost')
    GROUP BY owner
), totals AS (
    SELECT
        (SELECT sum(won + lost) FROM by_owner) AS won_plus_lost_across_owners,
        (SELECT count(*) FROM read_csv('crm/deals.csv')
         WHERE stage IN ('Closed Won', 'Closed Lost')) AS closed_in_deals_file
)
SELECT *, won_plus_lost_across_owners = closed_in_deals_file AS match FROM totals;
