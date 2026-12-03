# True Manual program (True Platform only, no Studio)

Source: `onboarding-video-library` skill, Linh's True Manual Onboarding guide. Link: `https://www.youtube.com/watch?v=<id>`.

## Setup (Admin only)
| Video | Id |
|---|---|
| Create a project | `HDVi4-jM728` |
| Invite teammates and assign licences | `H7107k05Ea0` |
| Add members to a project | `UnKOkh1iTR8` (link `https://youtu.be/UnKOkh1iTR8`) |
| Roles and permissions | `QRmMfa_nhTk` |
| Turn on AI features | `dgRmZAOPz8E` |
| Connect Jira to the account | `e8SBsXDgILw` |
| Link a Jira project | `mdKqQCabq-s` |
| Find requirement coverage gaps | `ZlJ1dmZ7XXY` |

## Milestone 1: first test cases
Done when: at least one manual test case exists in `dim_test_case` (TRUE_PLATFORM, MANUAL, `deleted_at` null, no time window) with a saved status: any status except null, SAVE_ERROR and PENDING_SAVE (DRAFT, READY_TO_REVIEW, IN_REVIEW, PUBLISHED, INACTIVE count). AI-save events alone never count (Linh, 2 Dec 2026). Same as step q in the step check.
| Video | Id | Condition |
|---|---|---|
| Create test cases manually | `-Y7NlJMKoVE` | |
| Generate test cases from an Excel file | `AKJpdyQ_DFM` | Preferred over CSV for customers with existing files |
| Generate test cases from Jira stories | `oHBxiB5hAhQ` | Jira connected, AI on |

## Milestone 2: ready to run (Draft to Published)
Done when: at least one manual test case is PUBLISHED (`dim_test_case`, same filter as M1). Only Published cases count toward coverage; publishing is not required to run.
| Video | Id |
|---|---|
| Review drafts and publish them | `4YvXNU2j-5M` |

## Milestone 3: first manual run with results
Done when: first manual execution seen.
| Video | Id | Condition |
|---|---|---|
| Run a manual test with Live Testing | `ua9Ra89_EDI` | Owns Live Testing |
| Run with AI | `ijUVo-d7izI` | AI on for the organization (Linh confirms) |
| Doc: create a manual test run | https://docs.katalon.com/katalon-platform/execute/manual-executions/create-a-manual-test-run | No video yet |

## Milestone 4: weekly readiness review
Done when: review actions in 2+ of the last 4 weeks. TODO(Linh): confirm.
| Video | Id |
|---|---|
| Review test run results | `_vsxQJFKQn0` |
| Monitor quality trends | `GeFKXGFRV0s` |
| Check release readiness | `zvwPhwtVgTo` |
| Find requirement coverage gaps | `ZlJ1dmZ7XXY` |
