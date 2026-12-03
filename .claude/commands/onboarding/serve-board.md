---
description: Start the local board server from cs-engine and show every tab.
---

Run `python3 onboarding/scripts/build_board.py`, then `python3 onboarding/scripts/serve_board.py` (port 8765, stop with Ctrl+C or by asking). Tell Linh to open http://localhost:8765/ . The board shows all tabs from `onboarding/data/board_data.json` and `onboarding/data/board_blocks/`; Renewal is served from `onboarding/board/renewal/`. Report the counts the builder prints and which fields are not refreshed yet (see `onboarding/docs/board_data.md`).
