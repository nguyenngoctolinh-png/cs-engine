#!/usr/bin/env python3
"""Safe board check (Linh, 3 Dec 2026): the publish-safe board holds no internal field or text. Exit 1 when out/latest/board_standalone_safe.html holds one.
The file is built on demand (build_board.py --publish-safe); a missing file is skipped. Run from the repo root: python3 onboarding/scripts/check_safe_board.py"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
f = os.path.join(R, "out", "latest", "board_standalone_safe.html")
if not os.path.exists(f): print("safe board: skipped (not built)"); sys.exit(0)
s = open(f).read()
BAD = ["@", '"sp":', '"si":', '"spf"', '"fx"', '"fxd"', '"sps"', "Needs fix (internal)", "Case text is not stored", "need a fix", "katalon.io/project", "account_profile"]
hit = [b for b in BAD if b in s]
print("safe board: %s" % ("holds " + ", ".join(hit) if hit else "ok (no internal field or text)"))
sys.exit(1 if hit else 0)
