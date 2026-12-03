#!/usr/bin/env python3
"""Write the generated views of programs/model.json (Linh, 3 Dec 2026): programs/step_actions.json and programs/ai_pairs.json.
Never edit those two by hand: edit programs/model.json, then run python3 onboarding/scripts/model_export.py (from the repo root)."""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def views(m):
    sa = {"_meta": m["step_actions_meta"], "true_automation": m["true_automation"], "true_manual": m["true_manual"],
          "milestones": m["milestones"], "no_missing_step": m["no_missing_step"]}
    return sa, m["ai_pairs"]
if __name__ == "__main__":
    m = json.load(open(os.path.join(R, "programs", "model.json")))
    sa, ap = views(m)
    if "--check" in sys.argv:   # read-only: exit 1 when a generated view differs from the model; writes nothing
        bad = [n for n, v in (("step_actions.json", sa), ("ai_pairs.json", ap)) if json.load(open(os.path.join(R, "programs", n))) != v]
        print("model_export --check: %s" % ("differs: " + ", ".join(bad) if bad else "generated views equal the model"))
        sys.exit(1 if bad else 0)
    json.dump(sa, open(os.path.join(R, "programs", "step_actions.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(ap, open(os.path.join(R, "programs", "ai_pairs.json"), "w"), indent=1, ensure_ascii=False)
    print("exported programs/step_actions.json and programs/ai_pairs.json from programs/model.json")
