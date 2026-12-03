-- Size check by account-id bucket before pulling rows. Params: {{IDS}}.
SELECT floor(ua.account_id/100000) AS bucket, count(*) AS member_rows, count(DISTINCT ua.account_id) AS accounts
FROM data_platform_prod.gold_obj.dim_user_account ua
WHERE ua.account_id IN ({{IDS}}) GROUP BY 1 ORDER BY 1
