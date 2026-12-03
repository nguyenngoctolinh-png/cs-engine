# Stages: when an account is Onboarding, Adopting or Operating

Source: `katalon-onboarding-framework` skill (stage mapping, milestones M1-M10). Linh owns these rules; agents never change them.

## Rule
| Stage | Enters when | Leaves when | Agent focus |
|---|---|---|---|
| Onboarding | Subscription active (includes "not started": no first test yet) | Create, Execute and Review all met | Next program milestone and its video |
| Adopting | Create (M3) + Execute (M5) + Review (M7) met and repeating | Loop sustained over 7, 30 and 90 days (M10) | Feature depth and best practice by signal |
| Operating | M10 met | A signal turns negative (see below) | Watch only |

## Signals behind each check (exact names in `signal_dictionary.md`)
| Check | Signal | Window |
|---|---|---|
| Create (M3) | test case created or Studio import / local-agent run | 180 days |
| Execute (M5) | rows in `fct_testops_execution`, `is_deleted = false` | 180 days |
| Review (M7) | strong result-review actions, report exports, API/CI reads | 180 days |
| Sustained (M10) | full loop present in each of 7, 30 and 90 days | 7/30/90 days |

## Moving back
- Operating -> Adopting: the loop is missing in the last 30 days.
- Adopting -> Onboarding: no execution in the last 90 days.
- TODO(Linh): confirm both thresholds.

## Not in scope
- Accounts with no active subscription.
- Removed, disabled or system users (service, CI/CD, API) never count as participants.

## Notes
- Capability is proven by one occurrence. Low participation never fails a stage; it is reported separately.
- Denominator for participation: assigned licensed users in `fct_user_usage`, capped at 100%.

## Studio + KRE only accounts (Linh, 30 Nov 2026)
- Accounts that own only Katalon Studio and Runtime Engine (no True Platform Enterprise licence) take part in Onboarding, with the Studio + KRE program (`programs/studio_kre_videos.md`).
- They are left out of every Adopting and Operating count and list. Adopting and Operating are measured for True Platform Enterprise accounts only (`fct_account_usage_by_timeview`, `true_platform_license_type = 'ENTERPRISE'`).
- When such an account starts using True Platform Enterprise, it enters the True Platform stages from then on.
- Onboarding is done when every milestone of the account's program is met (Linh, 30 Nov 2026). For Studio + KRE that is milestones 1 to 4 in `programs/studio_kre_videos.md`. A milestone whose signal cannot be pulled (for example KRE in CI, milestone 3) is `unknown`, so the account is not reported as done.
