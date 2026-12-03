# Program definition (Linh, 1 Dec 2026)

Decided by the subscription, never by usage.
- true_automation: True Platform Enterprise account with Katalon Studio in the subscription. Studio is in the subscription when any of: (a) live root KSE in dim_license_source; (b) live TRUE_AUTOMATION allocation in dim_license_allocation; (c) active plan true_automation% or true_bundle_automation%; (d) active true_platform% plan plus active kse_% plan; (e) the subscription SKU (`accounts.json` `sku`, active subscriptions) lists a Katalon Studio Enterprise line (Annual or multi-year), even when `dim_license_source` shows no live KSE (Linh, 2 Dec 2026). An account that matches only (e) is true_automation with the internal flag `licence_mismatch`, and its email is held until Linh confirms the Studio licence on the admin page.
- true_manual: True Platform Enterprise account without Studio in the subscription, even if some users run Studio.
- studio_kre: Studio and/or Runtime Engine, no True Platform Enterprise usage.
- Two-path plan: only the 27 accounts in programs/true_platform_kse_two_paths.md.

Overrides: `data/program_overrides.json` holds programs Linh decided by hand (for example 1449573 true_automation, 2 Dec 2026). They win over the rules above; the account list agent applies them and keeps the flag `program_override`.

Internal flags (never in customer emails): licence_mismatch (only one of a, b, d matched, or only (e) matched), studio_without_licence (derived from program, Linh 2 Dec 2026: true only when program is true_manual and the account has Studio-active users; always false for every other program, so it is cleared when a rule moves an account to true_automation).

Genie check, 1 Dec 2026 (week 20261123, 4 teams, 481 accounts): 110 true_automation (74 b+c, 25 a+d, 3 abc, 1 abd, 3 a only, 3 b only, 1 d only), 371 true_manual, 7 licence_mismatch, 279 true_manual with Studio-active users, 18 accounts with no active subscription (out of scope), 16 kre_floating_annual anomalies, 1 TestCloud-only (TLC DigiTech, unknown).
Unresolved: Studio + KRE accounts not counted in this check; board `ks` flag still uses the old rule.


Rule (e) on 2 Dec 2026: 80 true_manual accounts reclassified to true_automation with licence_mismatch (79 SKU lines Katalon Studio Enterprise - Annual, 1 - 3 years). Accounts in `data/program_overrides.json` are never changed. Counts before and after are in `data/accounts.json` `_meta.rule_e_2026-12-02`.

Program overrides applied on 2 Dec 2026: 1449573 and 1618667 are true_automation with the flag `program_override` in `data/accounts.json` (they are not counted in the stage totals: no True Platform Enterprise usage).

Licence mismatch resolved on 2 Dec 2026 (`out/latest/licence_mismatch_sfdc_check_2026-12-02.md`, Salesforce latest won deals plus Linh's admin page screenshots): of the 46 held Onboarding accounts, group A (35) has a Katalon Studio Enterprise line in the current term, so they stay true_automation, `licence_mismatch` is cleared and the hold is released; group B (11: 107484, 1499624, 201215, 222304, 625952, 1656813, 1517467, 140606, 1055930, 1362337, 1265643) has no KSE line, so they are true_manual through `data/program_overrides.json` (flag `program_override`, `program_rules` empty, `licence_mismatch` false, `studio_without_licence` set where Studio-active users exist); their emails never suggest opening Studio. `licence_mismatch` stays true only for the accounts nobody has checked yet (41 on 2 Dec 2026).
