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
# stale-artifact guard (Linh, 4 Dec 2026): a board or board block built before the model or template changed makes the page checks test an old revision
_o = os.path.join(ROOT, "onboarding"); _mt = lambda *p: os.path.getmtime(os.path.join(_o, *p)) if os.path.exists(os.path.join(_o, *p)) else None
for _art, _src, _fix in ((("data", "board_blocks", "msinfo.json"), ("programs", "model.json"), "python3 onboarding/scripts/assemble_board_data.py"),
                         (("out", "latest", "board_standalone.html"), ("board", "board_template.html"), "python3 onboarding/scripts/build_board.py"),
                         (("out", "latest", "board_standalone.html"), ("data", "board_blocks", "msinfo.json"), "python3 onboarding/scripts/build_board.py"),
                         (("out", "latest", "board_standalone.html"), ("data", "board_data.json"), "python3 onboarding/scripts/build_board.py"),
                         (("out", "latest", "board_standalone_safe.html"), ("board", "board_template.html"), "python3 onboarding/scripts/build_board.py --publish-safe"),
                         (("out", "latest", "board_standalone_safe.html"), ("data", "board_data.json"), "python3 onboarding/scripts/build_board.py --publish-safe")):
    a_, s_ = _mt(*_art), _mt(*_src)
    if a_ is not None and s_ is not None and a_ < s_ - 1: print("stale artifact: %s is older than %s. Run: %s" % ("/".join(_art), "/".join(_src), _fix), file=sys.stderr); rc_all = 1
# content guard (Linh, 4 Dec 2026): file times are not proof after a sync, so each generated page must carry the CURRENT follow-up wording of the model
try:
    import json as _j
    _fu = _j.load(open(os.path.join(_o, "programs", "model.json")))["email"]["journey"]["fu"]
    _need = [_fu["fu2_question"], _fu["fu3_question"].split("{capability}")[1].strip(), _fu["fu1_question"].split("{action}")[0].strip()]
    _old = ["a question about creating", "what creating a", "You will see:"]
    for _art in (("out", "latest", "board_standalone.html"), ("out", "latest", "site", "index.html"), ("out", "latest", "journey_board.html")):
        _p = os.path.join(_o, *_art)
        if not os.path.exists(_p): continue
        _t = open(_p, encoding="utf-8").read()
        _miss = [x for x in _need if x not in _t]
        _bad = [x for x in _old[:2] if x in _t]
        if _art[-1] == "journey_board.html":   # the journey board must carry the language layer (Linh, 4 Dec 2026)
            _miss += [x for x in ('id="lsel"', "Localization validation", '"email_l"') if x not in _t]
        if _miss or _bad: print("stale content: %s lacks %s / still has %s. Rebuild with build_board.py and build_journey_board.py, then copy to the device" % ("/".join(_art), _miss, _bad), file=sys.stderr); rc_all = 1
except Exception as _e: print("content guard could not run: %s" % _e, file=sys.stderr); rc_all = 1
for n in ("check_model.py", "check_invariants.py", "check_golden.py", "check_email_content.py", "check_journey.py", "adopting_advisor.py", "feature_coverage.py", "operating_actions_update.py", "check_adopting_advisor.py", "check_operating_actions.py", "adopting_email.py", "check_adopting_emails.py", "adopting_acceptance.py", "check_adopting_acceptance.py", "ops_scenarios.py", "ops_foundation.py", "ops_history.py", "ops_prepilot.py", "check_operations.py", "strategy_build_libraries.py", "strategy_validate.py", "strategy_reconcile.py", "strategy_backtest.py", "strategy_scenarios.py", "strategy_portfolio.py", "strategy_audit.py", "strategy_content_previews.py", "strategy_review.py", "strategy_review_v2.py", "strategy_review_v3.py", "strategy_v2_library.py", "strategy_v2_portfolio.py", "strategy_v2_journeys.py", "strategy_v2_scenarios.py", "strategy_v2_reports.py", "strategy_review_v4.py", "check_strategy_v2.py", "strategy_catalog_diff.py", "build_journey_board.py", "check_strategy.py", "check_localization.py", "check_email_previews.py --health-only", "check_email_previews.py --health-only " + os.path.join(ROOT, "onboarding", "out", "latest", "board_standalone_safe.html"), "check_lessons.py", "check_private_strings.py", "check_safe_board.py", "check_no_support_hold.py", "check_golden_support.py", "check_needs_fix_card.py", "check_hook_declared.py", "check_accounts_meta.py", "check_scan_start_meta.py", "check_recipients.py"):
    rc, out = run(n); print(out.splitlines()[-1] if n.endswith("--health-only") and out else (out.splitlines()[0] if out else n))
    if rc != 0: print(out, file=sys.stderr); rc_all = 1
sys.exit(rc_all)
