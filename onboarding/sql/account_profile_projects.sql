-- Account profile: project names (non-deleted) and project-scope role assignments.
-- Params: {{IDS}} = comma list of account ids. Part 1 = projects, part 2 = project roles (separate queries).
-- dim_testops_project.is_deleted = false; bridge_account_user.is_project_scope = true (no deleted flag on bridge).
-- Part 1: projects
SELECT p.account_id, p.project_id, p.project_name, p.is_sample_project
FROM data_platform_prod.gold_obj.dim_testops_project p
WHERE p.account_id IN ({{IDS}}) AND p.is_deleted = false
ORDER BY p.account_id, p.project_id;

-- Part 2: project roles
SELECT b.account_id, lower(ep.email) AS email, b.project_id, b.role_name
FROM data_platform_prod.gold_obj.bridge_account_user b
LEFT JOIN data_platform_prod.identity.email_pool ep ON ep.user_id = b.user_id
WHERE b.account_id IN ({{IDS}}) AND b.is_project_scope = true
ORDER BY b.account_id, b.project_id, email;
