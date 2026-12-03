---
description: Build the Onboarding & Adoption board (same layout as the claude.ai artifact) from cs-engine data.
---

Build the board from `onboarding/data/board_data.json`.

1. Run `python3 onboarding/scripts/build_board.py`. It stops with a message if an account sits in both lists, an Operating account is in the cohort, or a placeholder is left unfilled.
2. Open `onboarding/out/latest/board_standalone.html` in a browser. Tell Linh the file path in plain words and the numbers it printed (accounts, Operating, Adopting, onboarding, week, activity date).
3. Do not publish (Linh, 2 Dec 2026). Linh works on the local board, http://localhost:8765/#onboarding. Only a message that contains the word "publish" allows a publish, and then only the safe build (`python3 onboarding/scripts/build_board.py --publish-safe`, file `out/latest/board_standalone_safe.html`); the full board (ARR, member emails) needs "publish bản đầy đủ" in that message. The two existing artifacts (safe NwUrVnR8GCw5QwdDtcuoL8, full WsZ4UDMpmA5Rez7wzpKxwV) are not updated unless her message says so.

Rules:
- The board only shows what is in `board_data.json`. To refresh the data run `/onboarding:update-accounts`, then the daily scan; fields are listed in `onboarding/docs/board_data.md`.
- Fields the scans do not refresh yet are marked there. Say which ones are stale when you report.
- Never edit `board_template.html` to change numbers. Change the data, then rebuild.
