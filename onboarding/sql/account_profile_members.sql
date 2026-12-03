-- Account profile: members, account roles, licence status, last True Platform sign-in.
-- Render: python3 scripts/render_sql.py sql/account_profile_members.sql IDS=<comma list of account ids from data/accounts.json, one part per range>
-- Tables (confirmed with DESCRIBE 2 Dec 2026): gold_obj.dim_user_account (account_id, user_id, role array),
-- identity.email_pool (user_id, email), gold_obj.dim_user (first_name, last_name),
-- gold_obj.fct_user_usage (account_id, user_id, date_id, true_platform_license_type, studio_license_type, first_true_platform_login_at).
-- Deleted/active flags: dim_user_account and fct_user_usage have none; none applied.
WITH ids AS (SELECT explode(array({{IDS}})) AS account_id),
u AS (
  SELECT f.account_id, f.user_id,
         MAX_BY(f.true_platform_license_type, f.date_id) AS tp_licence,
         MAX_BY(f.studio_license_type, f.date_id) AS studio_licence,
         MAX(CASE WHEN f.first_true_platform_login_at IS NOT NULL THEN f.date_id END) AS last_tp_login_date_id
  FROM data_platform_prod.gold_obj.fct_user_usage f JOIN ids ON ids.account_id = f.account_id
  GROUP BY f.account_id, f.user_id
)
SELECT ua.account_id, lower(ep.email) AS email,
       trim(concat_ws(' ', du.first_name, du.last_name)) AS name,
       array_join(ua.role, ';') AS account_role,
       u.tp_licence, u.studio_licence, u.last_tp_login_date_id
FROM data_platform_prod.gold_obj.dim_user_account ua
JOIN ids ON ids.account_id = ua.account_id
LEFT JOIN data_platform_prod.identity.email_pool ep ON ep.user_id = ua.user_id
LEFT JOIN data_platform_prod.gold_obj.dim_user du ON du.user_id = ua.user_id
LEFT JOIN u ON u.account_id = ua.account_id AND u.user_id = ua.user_id
ORDER BY ua.account_id, email
