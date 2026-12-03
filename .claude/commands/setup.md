---
description: First-time setup for a new owner of cs-engine: check tools, connectors and local data folders, then verify with the checks.
---

Guide the new owner through setting up this repo. Work step by step, check each item yourself where you can, and show one status table at the end (item, status OK / MISSING / UNKNOWN, what to do). Write in the language the person chats in; every file you create is in English.

Rules for this command:
- Read-only toward customers: never send email or Slack, never edit Salesforce, never publish an artifact.
- Never ask the person to paste customer data into chat, and never write real customer data into any tracked file.
- Do not delete anything in any `out/` folder.
- Do not invent a connector or a file. If something cannot be checked, mark it UNKNOWN and say who can confirm.

## 1. Read the rules first
Read `CLAUDE.md` (shared rules), then `onboarding/CLAUDE.md` and `renewal/CLAUDE.md`. Tell the person in five lines: the two parts, the hard rules, who sends customer email (the owner, never an agent), and that production sending is disabled until the owner says go-live in her own words.

## 2. Tools on this computer
Check with `which` or an import, and report versions:
- `git` and `python3` (3.10 or newer).
- Python package `playwright`, and Google Chrome. The board builders need Chrome: set `CHROME` to the Chrome binary path (for example `export CHROME=/usr/bin/google-chrome`).
- The project hook in `.claude/settings.json` runs `python3 onboarding/scripts/run_checks.py --hook` after every edit. Confirm `python3` is on the PATH so the hook can run.

## 3. Connectors the agents use (all read-only)
Check which of these are connected in this Claude session and list the missing ones:
- Databricks Genie, read-only: usage data for every scanner.
- Salesforce (SOQL reads): ARR, owners, cases, opt-outs.
- Gmail, read-only: thread checks before any follow-up.
- Katalon Docs search: product facts for guidance.
Optional: Chrome browser and the Internal Portal login, only for the member export in `onboarding/docs/portal-export-runbook.md`.
Access to customer data needs the person's own Katalon permissions. Ask their manager for any that are missing.

## 4. Local data that is not in git
Customer data never goes to git (see `.gitignore`). A fresh clone has none of it, so the person creates it locally:
- Make sure these folders exist: `onboarding/data/`, `onboarding/data/recipients/`, `onboarding/data/members/`, `onboarding/out/latest/`, `onboarding/out/archive/`, `onboarding/out/scratch/`, `onboarding/out/shadow/`, `renewal/data/`, `renewal/out/latest/`. Create the missing ones with `mkdir -p`.
- Onboarding data comes from the daily run: `/onboarding:update-accounts` builds `onboarding/data/accounts.json`, and the daily run builds the account profile, recipients and board data. Run `/onboarding:daily-run` only after the connectors above are OK, and only when the person asks.
- Renewal data (`renewal/data/accounts.json`, outreach files) is exported from the Q3 Renewal Tracker board by the owner. Ask the owner for it; do not rebuild it from guesses.
- Golden tests with real account cases (`onboarding/tests/golden/`, `golden_support/`) are also local only. Without them the golden checks have nothing to run; ask the owner for the current set.

## 5. Verify
1. Run `python3 onboarding/scripts/run_checks.py` and show the result. Checks that need local data report what is missing; list those as "needs data" instead of failing the setup.
2. If Chrome is available, run `python3 onboarding/scripts/build_journey_board.py`. It builds the local Journey Preview Board at `onboarding/out/latest/journey_board.html` from simulated and synthetic journeys. Open it only on the person's computer; never publish it.
3. Confirm `git status` is clean of customer data: nothing under `data/` or `out/` is tracked.

## 6. Close
Give the status table, then three next steps in order: connect the missing connectors, get the local data, run `/onboarding:daily-step-check`. Name the commands available: `/onboarding:daily-run`, `/onboarding:daily-step-check`, `/onboarding:update-accounts`, `/onboarding:weekly-feature-scan`, `/onboarding:weekly-am-collab`, `/onboarding:board`, `/onboarding:serve-board`, `/renewal:weekly-refresh`. Stop after that; do not start any run unasked.
