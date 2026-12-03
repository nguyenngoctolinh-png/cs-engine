#!/usr/bin/env python3
"""The guarantee-layer hook is declared (Linh, 3 Dec 2026): .claude/settings.json has a PostToolUse hook (matcher with Edit, Write and MultiEdit) whose command
calls onboarding/scripts/run_checks.py --hook, and that script exists and accepts a hook JSON for an unrelated file with exit 0.
This checks the declaration only. It does NOT prove the hook is active in a running Claude Code session (the settings watcher may need /hooks or a restart).
Run from the repo root: python3 onboarding/scripts/check_hook_declared.py"""
import json, os, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(R)
bad = []
try: st = json.load(open(os.path.join(ROOT, ".claude", "settings.json")))
except Exception as e: st = {}; bad.append(".claude/settings.json unreadable: %s" % e)
hooks = [h for g in (st.get("hooks") or {}).get("PostToolUse", []) for h in g.get("hooks", []) if all(k in (g.get("matcher") or "") for k in ("Edit", "Write", "MultiEdit"))]
cmds = [h.get("command", "") for h in hooks if h.get("type") == "command"]
if not any("onboarding/scripts/run_checks.py" in c and "--hook" in c for c in cmds): bad.append("no PostToolUse hook (Edit|Write|MultiEdit) calls onboarding/scripts/run_checks.py --hook")
script = os.path.join(R, "scripts", "run_checks.py")
if not os.path.exists(script): bad.append("onboarding/scripts/run_checks.py does not exist")
else:
    r = subprocess.run([sys.executable, script, "--hook"], input=json.dumps({"tool_name": "Edit", "tool_input": {"file_path": os.path.join(ROOT, "README.unrelated")}}), capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0: bad.append("run_checks.py --hook did not exit 0 for an unrelated file (exit %d)" % r.returncode)
print("hook: %s" % ("; ".join(bad) if bad else "declared in .claude/settings.json and the script exists (declaration only: this does not prove the hook is active in a session)"))
sys.exit(1 if bad else 0)
