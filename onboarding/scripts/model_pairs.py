"""AI pair of one step, keyed by program, milestone and step (programs/model.json ai_pairs.by_step; Linh, 3 Dec 2026). Never looked up by video id.
pairs_for('True Automation', 'h') -> ['uQbU_AX8muA']; a step with no pair, or an id that is not a model step, returns []."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_M = json.load(open(os.path.join(R, "programs", "model.json")))
PK = {"True Automation": "true_automation", "True Manual": "true_manual", "Studio + KRE": "studio_kre"}
def pairs_for(program, step):
    d = (_M.get(PK.get(program, "")) or {}).get(step)
    if not d: return []
    return list(((_M["ai_pairs"].get("by_step") or {}).get(program) or {}).get("M%d:%s" % (d["milestone"], step), []))
