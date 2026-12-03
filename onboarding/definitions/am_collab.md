# AM collaboration cases (Linh, 30 Nov 2026)

Goal: every account reaches Operating. Some blockers are not ours to fix: they sit in the customer's licence set-up or in their account management. These cases go to the Account Manager (AM), who raises them with the customer. Linh sends nothing to the customer about licences or seats; the AM does.

Scope: accounts in `data/accounts.json` (True Platform Enterprise, Global LT, Mid touch, Mid-High touch, High touch).

## Case 1: `trial_user_active`
- Signal: a user whose `fct_user_usage.true_platform_license_type` is `TRIAL` inside an Enterprise account, and who was active (`is_true_platform_active = TRUE` on any day) in the last 28 days.
- Alert only when the trial user is active. A trial user with no activity is not reported (30 Nov 2026: 2 trial users, none active).
- Brief for the AM: which group the user belongs to (role from `dim_user_account`, project role, what they do: tests, reviews, AI), the evidence of their activity, the current Account Admin(s), and the ask: the Account Admin grants this user a licence from the account's existing seats.
- Never tell the customer how many seats exist or are used.

## Case 2: `low_licence_use`
- Signal: `assigned_licences >= 3` and `active_users_4w / assigned_licences < 0.5`.
  - `assigned_licences`: distinct users with a live True Platform or True Automation allocation (`dim_license_allocation`: `license_status = 'ACTIVE'`, `is_live`, not `is_archived`).
  - `active_users_4w`: licensed users with `is_true_platform_active = TRUE` on any day in the last 28 days.
- Sub-case `only_1_or_2_active`: `active_users_4w <= 2` while many users hold licences.
- Flag `assigned_over_purchased`: assigned is higher than purchased. Katalon migrated packages, so the ratio can be distorted; the AM is told.
- Brief for the AM: bring the topic up in the next QBR. Find why licences are not used, and whether to assign them to people who need them. The AM decides; the agent gives evidence only.

## Rules
- Every number has its source (table, filter, window, value). Unknown stays "unknown".
- Read-only. No email, Slack or Salesforce writes. Linh sends every message herself.
- Never put licence or seat counts in anything meant for the customer.
