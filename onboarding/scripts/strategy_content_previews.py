"""Rendered previews for content-readiness review (shadow only, no addresses).
Sections: A the ten accounts previously held for wording, B True Manual accounts whose capability is shared reporting,
C progressive journeys (participation then capability). Account-level output stays in out/latest (git-ignored)."""
import json, os, re, html, collections
import strategy_engine as E
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LAT = os.path.join(ROOT, "out", "latest")
HELD10 = ["116473", "167701", "629950", "936506", "1041884", "1351948", "1559685", "1589078", "1695391", "1697557"]
def nm(r): return (r.get("account") or {}).get("name") or r["account_id"]
def run():
    S = json.load(open(os.path.join(LAT, "strategy_portfolio.json"))); R = {x["account_id"]: x for x in S["rows"]}
    css = open(os.path.join(ROOT, "scripts", "strategy_board.css")).read()
    h = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Content readiness previews (shadow)</title><style>body{font:14px/1.5 Inter,system-ui,sans-serif;margin:0;background:#f6f7fb;color:#1b1f3b}main{max-width:900px;margin:0 auto;padding:16px}section{background:#fff;border:1px solid #dfe2f0;border-radius:8px;padding:16px;margin:16px 0}.dec span{display:inline-block;margin-right:8px;padding:2px 8px;background:#eef0fa;border-radius:10px;font-size:12px}.warn{color:#9a3412}' + css + '</style></head><body><main><h1>Content readiness previews</h1><p>Shadow mode. Nothing is sent. No recipient addresses are shown.</p>']
    out = {"held10": [], "shared_reporting": [], "journeys": []}
    h.append("<h2>A. Ten accounts previously held for wording</h2>")
    for aid in HELD10:
        r = R[aid]; ok = (r["readiness"] or {}).get("content_ready"); x = ((r.get("paths") or {}).get("success") or [{}])[0]
        h.append('<section><h3>%s &middot; %s</h3><div class="dec"><span>Intervention: %s</span><span>Overall: %s</span><span>Content ready: %s</span></div>' % (html.escape(nm(r)), aid, r["intervention"], r["overall_outcome"], ok))
        if ok: h.append(x.get("html", "<p>No preview.</p>"))
        else: h.append('<p class="warn">Held: %s</p>' % html.escape("; ".join(b for b in r["readiness"]["blockers"] if b.startswith("participation content held"))))
        h.append("</section>"); out["held10"].append({"account_id": aid, "content_ready": ok, "subject": x.get("subject")})
    tm = []
    for aid, r in R.items():
        if E.program_of(aid) != "tm" or "intervention" not in r: continue
        pl = [o for o in E.profile(aid) if isinstance(o, dict)] if False else None
        tm.append(aid)
    h.append("<h2>B. True Manual accounts with shared reporting (%d True Manual accounts evaluated)</h2>" % len(tm))
    cnt = collections.Counter()
    for aid in tm:
        r = R[aid]; cnt[r["intervention"]] += 1
        x = ((r.get("paths") or {}).get("success") or [])
        subj = [e.get("subject") or "" for e in x]
        if any(("outcomes" in t or "insights" in t) for t in subj):
            out["shared_reporting"].append({"account_id": aid, "intervention": r["intervention"], "subjects": subj})
    for rec in out["shared_reporting"][:6]:
        r = R[rec["account_id"]]; e = [e for e in r["paths"]["success"] if ("outcomes" in (e.get("subject") or "") or "insights" in (e.get("subject") or ""))][0]
        h.append('<section><h3>%s &middot; %s</h3><div class="dec"><span>%s</span></div>%s</section>' % (html.escape(nm(r)), rec["account_id"], r["intervention"], e["html"]))
    out["tm_intervention"] = dict(cnt)
    h.append("<h2>C. Participation then Capability journeys</h2>")
    for aid, r in R.items():
        if r.get("intervention") == "Both" and r.get("paths"):
            em = r["paths"]["success"]; out["journeys"].append({"account_id": aid, "emails": [e.get("subject") for e in em], "lane": r["paths"].get("lane")})
            h.append('<section><h3>%s &middot; %s</h3><div class="dec"><span>%s</span></div><ol>%s</ol></section>' % (html.escape(nm(r)), aid, r["paths"].get("lane"), "".join("<li>%s</li>" % html.escape(e.get("subject") or "") for e in em)))
    h.append("</main></body></html>")
    s = "".join(h); assert not re.search(r"mailto:|[\w.+-]+@[\w-]+\.(com|org|net|io)", s), "address in preview"
    open(os.path.join(LAT, "strategy_content_previews.html"), "w").write(s)
    json.dump(out, open(os.path.join(LAT, "strategy_content_previews.json"), "w"), indent=1)
    print(json.dumps({"held10_ready": sum(1 for x in out["held10"] if x["content_ready"]), "shared_reporting_previews": len(out["shared_reporting"]), "tm_accounts": len(tm), "tm_intervention": out["tm_intervention"], "journeys": len(out["journeys"])}))
if __name__ == "__main__": run()
