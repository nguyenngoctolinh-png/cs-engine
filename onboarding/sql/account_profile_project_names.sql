-- Account-level True Platform project names only (no member, user, email, role or member-project data).
-- Table: data_platform_prod.gold_obj.dim_testops_project (account_id, project_id, project_name, is_deleted). Only this table is read.
-- Params: {{IDS}} = comma list of account ids from data/accounts.json (one query).
-- has_table_row = the account has at least one row in the table (any is_deleted); false means the account is missing from the table.
-- project_name is null on rows for deleted projects; a name is returned only when is_deleted = false.
WITH ids AS (SELECT explode(array({{IDS}})) AS account_id)
SELECT DISTINCT i.account_id,
  CASE WHEN p.is_deleted = false THEN p.project_name END AS project_name,
  (p.account_id IS NOT NULL) AS has_table_row
FROM ids i
LEFT JOIN data_platform_prod.gold_obj.dim_testops_project p ON p.account_id = i.account_id
ORDER BY i.account_id, project_name;
