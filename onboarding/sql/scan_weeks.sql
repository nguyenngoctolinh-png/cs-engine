-- scan_weeks: weekly True Platform and Studio signals per account. Run by all-scan-weeks-moves through Genie (read-only).
-- Parameters: {{FROM_WEEK}} {{TO_WEEK}} as yyyymmdd Mondays; {{IDS}} = a chunk of account ids from data/accounts.json (about 640 ids when pulling 2 weeks).
-- Daily/weekly run: pull only the last 2 full weeks ({{FROM_WEEK}} = previous Monday), then merge with scripts/merge_scan_weeks.py.
-- Full 12-week pull only when there is no previous scan_weeks.json, or subscription_start values changed in accounts.json.
SELECT account_id, date_id,
       true_platform_active_user, true_platform_health_score, studio_health_score, studio_account_stage_status,
       true_platform_account_stage, true_platform_account_stage_status, true_platform_license_purchased
FROM data_platform_prod.gold_obj.fct_account_usage_by_timeview
WHERE time_view = 'week'
  AND date_id BETWEEN {{FROM_WEEK}} AND {{TO_WEEK}}
  AND account_id IN ({{IDS}})
ORDER BY account_id, date_id;
