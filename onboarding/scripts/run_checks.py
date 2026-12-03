#!/usr/bin/env python3
"""Guarantee layer runner (Linh, 3 Dec 2026): check_model.py, check_invariants.py, check_golden.py.
  python3 onboarding/scripts/run_checks.py           full run; non-zero exit when the model, the invariants (structural), a golden case or the page health (JavaScript error, empty tracker) fails; promote only when it exits 0.
                                                    Run it before build_board.py and before promoting out/latest.
  python3 onboarding/scripts/run_checks.py --hook    Claude Code PostToolUse hook: reads the hook JSON on stdin; when the edited file is under
                                                    onboarding/programs, onboarding/scripts or onboarding/board it runs check_model.py and the golden cases;
                                                    exit 2 with the failures on stderr feeds them back to the agent. Other files: exit 0, no output."""
import json, os, subprocess, sys
D =os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(D))
def run(name):
    parts = name.split(" ", 1) if False else name.split()
    r = subprocess.run([sys.executable, os.path.join(D, parts[0])] + parts[1:], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, (r.stdout + r.stderr).strip()
if "--hook" in sys.argv:
    try: d = json.load(sys.stdin)
    except Exception: sys.exit(0)
    ti = d.get("tool_input") or {}; tr = d.get("tool_response") or {}
    f = ti.get("file_path") or (tr.get("filePath") if isinstance(tr, dict) else None) or ""
    f = os.path.abspath(f) if f else ""
    if not any(f.startswith(os.path.join(ROOT, "onboarding", s) + os.sep) for s in ("programs", "scripts", "board")): sys.exit(0)
    bad = []
    for n in ("check_model.py", "check_golden.py"):
        rc, out = run(n)
        if rc != 0: bad.append("%s failed:\n%s" % (n, out))
    if bad:
        print("Guarantee layer: %s was edited and a check fails. Fix the model (programs/model.json, then python3 onboarding/scripts/model_export.py), "
              "never the customer text in the template or the assembler.\n\n%s" % (os.path.relpath(f, ROOT), "\n\n".join(bad)), file=sys.stderr)
        sys.exit(2)
    sys.exit(0)
rc_all = 0
for n in ("check_model.py", "check_invariants.py", "check_golden.py", "check_email_content.py", "check_journey.py", "build_journey_board.py", "check_email_previews.py --health-only", "check_email_previews.py --health-only " + os.path.join(ROOT, "onboarding", "out", "latest", "board_standalone_safe.html"), "check_lessons.py", "check_private_strings.py", "check_safe_board.py", "check_no_support_hold.py", "check_golden_support.py", "check_needs_fix_card.py", "check_hook_declared.py", "check_accounts_meta.py", "check_scan_start_meta.py", "check_recipients.py"):
    rc, out = run(n); print(out.splitlines()[-1] if n.endswith("--health-only") and out else (out.splitlines()[0] if out else n))
    if rc != 0: print(out, file=sys.stderr); rc_all = 1
sys.exit(rc_all)
