# Issues (Linh, 3 Dec 2026)

One meaning of "issue" for every agent, report and email draft. Nothing here sends email or holds an account.

## Definition
- An "issue" is only a Katalon system problem (product, licence, access) that stops the customer reaching the goal: the account reaching Operating.
- A customer's failed or errored tests are their own work. They are never an issue for Katalon.
- Count an issue only if it affects the goal directly or indirectly. An unrelated issue never opens a conversation with the customer.
- "Blocked by issue" is one frame. It collects signals from Katalon Studio, Runtime Engine, TestCloud and TestOps.
- Alarm window: 5 days (October 2026 signal design). Linh confirmed it on 3 Dec 2026 for support cases: a case counts as `may_block` only from 5 to 180 days open; older cases need Linh review. Other signals: not yet a filter.
- An issue stays open until the customer confirms the fix works. A developer saying "fixed" is not enough to close it.
- While a customer waits for an answer on an issue, send no new onboarding step. The next email follows up only on that issue.

## Source 1: support cases
SFDC `Case`, read only, built by `scripts/build_support_issues.py` (agent `all-scan-support-issues`).
- Status groups: Pending (awaiting customer); Open (New, Open); On-Hold waiting on engineering (Bug Report, Collaboration, Dev is Verifying, Bug-fix-planning).
- `may_block` is true for an open case with status Open, New, Pending, On-Hold Bug Report or On-Hold (Bug Report) (both labels exist in SFDC), and the case has been open from 5 to 180 days (Linh, 3 Dec 2026; `--min-age-days` 5, `--max-age-days` 180). A case open more than 180 days is `stale_review`: "needs Linh review", not `may_block`, still shown in the drawer with its age in bold. Other statuses never set it.
- `may_block_issue` on an account is true if any open case has `may_block`.
- Pending Internal: skip, no topic and no hint.
- On-Hold (User Request): "needs Linh review" until Linh defines it.
- On-hold (Bug-fix-planning): an engineering topic only if the linked KSR has an ETA (Jira `duedate` or `fixVersions`). No ETA means do not use it. Jira is not connected yet, so ETA is `none` for now. Never infer an ETA from free-text notes in `Jira__c`.
- `data/support_impact.json` is Linh's manual override, keyed by account id: `blocks_milestone` or `does_not_block`. It beats the automatic rule. An unmarked account uses the automatic rule only.

## Source 2: system failures without a case
Account level only. Not built yet.
- Definition: scheduled runs do not run while the team runs tests by hand. For each real project (`dim_testops_project`, `is_sample_project = false`, not deleted), last 30 days:
  1. a run configuration with a schedule but no scheduled execution (`scheduler_id` not null in `stg_testops__execution`) with results, or only empty ones (0 tests);
  2. runs started from True Platform without a schedule in the same project.
- First missing link, in order: no suite or repository attached; Local Agent offline (`stg_testops__job` cloud_type 1, `last_ping`, report the date); TestCloud chosen with no environment or no matching TestCloud type; all present with 0 tests means Support.
- Label each cause "setup fix" (customer-side set-up, we help) or "Katalon issue" (ours). Only "Katalon issue" counts as an issue by the definition above.
- Run DESCRIBE on `stg_testops__run_configuration` first and name the schedule-enabled column; never guess. Validate on 667239 (suite attached, Local Agent offline since 8 Oct 2025) and 158663 (Bitbucket suite, schedule points to TestCloud with no environment). If Genie refuses, stop; never split queries.
- Status on 3 Dec 2026: DESCRIBE found no schedule-enabled column in `stg_testops__run_configuration`, so the run stopped before validation.
- Also on 3 Dec 2026: no column in `stg_testops__run_configuration`, `stg_testops__execution` or `stg_testops__job` marks a schedule as enabled, and no table in `gold_stg` or `gold_obj` has "schedul" or "cron" in its name. `scheduler_id` appears only on execution and job rows. `trigger_mode` has values NULL, 0 and 1 with no decode, and scheduler executions exist under both 0 and 1, so it is not used. Counts: `out/scratch/trigger_mode_counts_2026-12-03.json`.
- Interim signal approved by Linh on 3 Dec 2026, built by agent `all-scan-schedule-issues` into `out/latest/schedule_issues.json`: scheduler executions with 0 test results, an error status or an empty `trigger_time` against a set `estimated_triggered_time`, while the same project runs tests from True Platform without `scheduler_id`, last 30 days. Checks only what the warehouse shows.
- **Known gap:** a schedule that never fired cannot be detected until the schedule-definition source is available. It lives in a silver source owned by Emma / DA (silver_testops is not readable by this account). Linh is asking Emma. Never use `trigger_mode` (undocumented, no pattern).
- Linh amended it on 3 Dec 2026: the gate is condition (A) only. Condition (B) is the field `non_scheduled_runs_proxy` (`fct_execution` rows with `execution_place = 'TRUE_PLATFORM'` and no `scheduler_id`, same project and window). It also includes uploaded runs, so it is evidence only, and the result is never called "A and B". No column says an execution was started from True Platform.
- TestCloud cause: "needs Linh to confirm on the account admin page"; ownership is not asserted from `dim_license_source`.
- **Known gaps:** a schedule that never fired is undetectable until Emma / DA exposes the schedule definition; the manual-run source is a proxy.
- Use: email topic only, never a hold.

## How an issue is used
- It is an email topic for Linh, never a hold. No account is held for support issues.
- When an account has a usable issue topic, the next email is about that issue only, with no new onboarding step.
- Customer email wording: say only what the customer can see in their own product or case. Never state a root cause before the product team confirms it. Never guarantee a fix or release date (see "Engineering ETA in customer email" below).
- Say "I have asked our Support team" only if the case or KSR exists; otherwise say "I will ask".
- Offer help with the exact step or a short video. Do not ask the customer to send logs unless Support really needs them.

## Privacy
- Store only: status group, status, age, `IsEscalated`, ETA, KSR key (regex `KSR-<number>`), type, `may_block`; for source 2 also account id, project count, cause, `last_ping` date.
- Never case titles or text, names or emails.

## Engineering ETA in customer email (Linh, 3 Dec 2026)
Texts for the engineering variant of the issue-only email. Square brackets are filled at send time.
- **Engineering gave an ETA:** "Based on our current engineering plan, we are tentatively targeting [buffered timeframe] for addressing this issue. However, this timeline is subject to change depending on technical findings, product priorities, and release planning. We will continue to monitor the progress and keep you informed of any significant changes." Use "tentatively targeting" and "addressing this issue", never "a fix will be available".
- **Engineering gave no ETA:** "At this stage, we do not have a confirmed timeline for addressing this issue. We will continue to follow up internally and keep you informed as more information becomes available. We appreciate your patience and understanding." Never invent a timeline.
- **Internal ETA to customer timeline** (examples only, not an official rule; the buffer must be agreed with Product and Engineering before any automatic use): December 10 becomes "Tentatively targeting mid-to-late December"; December 20 becomes "late December or early January"; January 2027 becomes "Q1 2027"; Q1 2027 becomes "Currently targeting Q1 2027, subject to roadmap changes"; not committed to a release becomes "No confirmed delivery timeline"; removed from the roadmap becomes "Not currently scheduled for implementation".
- **Check three things before any customer-facing ETA:** the Engineering estimate (when engineering expects to finish), the Product commitment (committed, or only under consideration), and the Release plan (is there one). With only an Engineering estimate and no Product commitment, give no delivery ETA, even with a buffer: use the no-ETA text. A buffer lowers timing risk but not the risk that the item leaves the roadmap.
- Today: Jira is not connected, so none of the three is known and every case uses the no-ETA text. Linh confirms the three before an ETA text is used.
- Support commits to follow up and to update the customer, never to a delivery date it does not control.

Evaluation rules (for Kally and any agent that drafts these emails):
| Rule | Expected behaviour |
|---|---|
| Internal ETA protection | Never state an internal Engineering estimate to a customer. |
| ETA buffer | Apply only an approved buffer. None is approved yet. |
| Roadmap validation | Verify the latest roadmap status before giving a timeline. |
| Conditional language | Say the timeline is subject to change. |
| No delivery guarantee | Never guarantee a fix or release date from an Engineering estimate alone. |
| No-ETA handling | Say there is no confirmed timeline, without inventing one. |
| Five-day review | Review status, priority, roadmap changes and ETA validity under the five-day rule. |
| Proactive communication | Tell the customer about significant changes to what was said before. |

## Known data gap: Jira connection per account (Linh, 3 Dec 2026)
- No table in `gold_obj` or `gold_stg` shows that Jira is connected to an account's Katalon organization. `dim_testops_project.is_alm_integrated` is project level (false on every real True Manual project) and `fct_test_requirement_link` does not name the provider.
- Rule: the with-AI video "Generate test cases from Jira stories" (`oHBxiB5hAhQ`) is shown only for an account with confirmed Jira. With no confirmed account it is hidden for everyone, never shown to all.
- The gate is `needs: jira` in `programs/ai_pairs.json` labels. It opens when step s of `step_check.json` is `done` or a `jira_connection` signal exists.
