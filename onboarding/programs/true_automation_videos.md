# True Automation program (Studio + True Platform)

Source: `onboarding-video-library` skill, Linh's True Automation Onboarding guide. Link: `https://www.youtube.com/watch?v=<id>`.

## Setup (Day 1, Admin only)
| Video | Id |
|---|---|
| Download and activate Katalon Studio | `LKG48Z1LK6k` |
| Create a project | `HDVi4-jM728` |
| Invite teammates and assign licences | `H7107k05Ea0` |
| Add members to a project | `UnKOkh1iTR8` (link `https://youtu.be/UnKOkh1iTR8`) |
| Roles and permissions | `QRmMfa_nhTk` |

## Milestone 1: first test running in Studio
Done when: first Studio run or project import is seen.
| Video | Id | Condition |
|---|---|---|
| Record a web test (without AI) | `FzTjW1ieB4M` | |
| Write steps with AI (StudioAssist) | `7E5JE6b85Uc` | Allowed as the second video in this step |
| StudioAssist from a Jira ticket | `pvOVEEZHjY4` | Jira connected |
| StudioAssist from a text file | `640JmZMFyK8` | |
| Create a Test Suite | `1XsexSpmssw` | |

## Milestone 2: results shared in True Platform
Done when: results from any source are shared to True Platform: at least one result from Katalon Studio, Runtime Engine (KRE) or a CI upload appears in True Platform (`fct_testops_execution`; Linh, 2 Dec 2026). Not only the first Studio run.
| Video | Id | Note |
|---|---|---|
| Connect Studio to True Platform | `_PliEdCEEao` | Studio 11.6: Project > Settings > Katalon TestOps (older: Katalon True Platform). Write both. |

## Milestone 3: weekly results review
Done when: result-review actions in 2+ of the last 4 weeks. TODO(Linh): confirm.
| Video | Id |
|---|---|
| Review test run results | `_vsxQJFKQn0` |
| Investigate failures with Katalon AI | `uQbU_AX8muA` |
| Monitor quality trends | `GeFKXGFRV0s` |
| Check release readiness | `zvwPhwtVgTo` |

## Milestone 4: runs on a schedule
Done when: `schedule-test-run-success` seen.
| Video | Id | Condition |
|---|---|---|
| Upload the project as ZIP | `vUTmi4wOYg4` | |
| Connect Git | `ovUwCBwiPUo` | Admin |
| Connect Azure Repos | `u9fd4V1OFwE` | Admin |
| Run on TestCloud | `gEz8ZYIYX9Q` | Owns the matching TestCloud type |
| TestCloud Tunnel (app behind a firewall) | `Ole0rNrYomY` | Owns TestCloud |
| Run on your Local Agent (Runtime Engine) | `dREI33L7I2s` | |
| Create an automated test run | `p6PMMh_ZFuo` | |
| Schedule runs | `lOoggwtwmvs` | |

## Google Drive recordings (re-recorded Nov 2026, "Anyone with the link can view")
- Bulk configure selected suites in an automated run: https://drive.google.com/file/d/1NozwxH29NKjtZDRgHSE1zTYIjlz3pwxY/view?usp=sharing (catalog row ta "Bulk configure selected suites in an automated run")
- Connect GitHub (GitHub_Integration.mp4): https://drive.google.com/file/d/1RU6NYUF1Q3KIpL2hSScOq7bWtTwWNPRW/view (folder: https://drive.google.com/drive/folders/1BG4QDfVYyz4q0ctdtbUBo82_IV41QQzK). Replaces the old Connect Git video for milestone 4. Not yet linked to a catalog row.
