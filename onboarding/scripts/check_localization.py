#!/usr/bin/env python3
"""Automated validation of the language and cultural localization layer (Linh, 4 Dec 2026).
Automated checks only. They cannot establish native-level quality: every locale pack keeps linguistic review 'pending' until a qualified reviewer approves it,
and the production sending path stays English until then (effective_locale).
  python3 onboarding/scripts/check_localization.py     reads out/latest/journey_board_data.json, writes out/latest/localization_check.json, exit 1 on any Fail"""
import json, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import localization as lz
R = os.path.dirname(HERE); OUT = os.path.join(R, "out", "latest")
G = lz.glossary(); LOCS = [t for t in lz.SUPPORTED if t != lz.ENGLISH]

def mask(t): return re.sub("[核覈才纔]", "", t)   # OpenCC's generic s2t also rewrites these two characters, which are valid in both writing systems
def digits(t): return sorted(re.findall(r"\d+", t))

def selection_cases():
    ev = lambda tag, **k: dict({"locale": tag, "verified": True, "source": "test", "at": "2026-12-01"}, **k)
    C = []
    def add(name, evidence, level, exp_locale, exp_rank=None, exp_reason=None, contains=None):
        r = lz.select_locale(evidence, level); ok = r["locale"] == exp_locale and (exp_rank is None or r["rank"] == exp_rank) and (exp_reason is None or r.get("fallback_reason") == exp_reason) and (contains is None or contains in (r.get("variant_note", "") + r.get("evidence", "")))
        C.append({"name": name, "ok": ok, "got": "%s rank %s %s %s" % (r["locale"], r["rank"], r["rule"], r.get("fallback_reason") or ""), "expected": "%s%s%s" % (exp_locale, " rank %s" % exp_rank if exp_rank else "", " " + exp_reason if exp_reason else "")})
    add("no evidence falls back to English", {}, "account", "en", 5, "no_verified_language_evidence")
    add("explicit preference is used", {"explicit": [ev("fr-FR")]}, "account", "fr-FR", 1)
    add("unverified explicit preference is ignored", {"explicit": [{"locale": "fr-FR", "verified": False}]}, "account", "en", 5)
    add("explicit outranks established language", {"explicit": [ev("de-DE")], "established": [ev("fr-FR")]}, "account", "de-DE", 1)
    add("established language outranks verified locale", {"established": [ev("nl-NL")], "account_locale": ev("de-DE")}, "account", "nl-NL", 2)
    add("verified account locale", {"account_locale": ev("es-ES")}, "account", "es-ES", 3)
    add("country never selects a language (France)", {"country": "FR"}, "account", "en", 5)
    add("country never overrides an established language", {"established": [ev("de-DE")], "country": "FR"}, "account", "de-DE", 2)
    for c in ("Belgium", "Switzerland", "Luxembourg", "Singapore", "Hong Kong", "Macau", "Canada"):
        add("multilingual region without verified language: " + c, {"country": c}, "account", "en", 5)
    add("Belgium with a verified Dutch locale", {"account_locale": ev("nl-BE"), "country": "BE"}, "account", "nl-NL", 3, None, "regional variant")
    add("Belgium with a verified French locale", {"account_locale": ev("fr-BE"), "country": "BE"}, "account", "fr-FR", 3)
    add("Switzerland with verified German locale", {"account_locale": ev("de-CH"), "country": "CH"}, "account", "de-DE", 3, None, "regional variant")
    add("Switzerland with verified French locale", {"account_locale": ev("fr-CH"), "country": "CH"}, "account", "fr-FR", 3)
    add("Luxembourg with verified French locale", {"account_locale": ev("fr-LU"), "country": "LU"}, "account", "fr-FR", 3)
    add("Hong Kong Traditional Chinese is not covered by the Taiwan pack", {"account_locale": ev("zh-HK"), "country": "HK"}, "account", "en", 5, "zh_hant_hk_mo_not_validated")
    add("Macau Traditional Chinese is not covered by the Taiwan pack", {"account_locale": ev("zh-MO")}, "account", "en", 5, "zh_hant_hk_mo_not_validated")
    add("Hong Kong with an explicit Hant script is still not covered", {"explicit": [ev("zh-Hant-HK")]}, "account", "en", 5, "zh_hant_hk_mo_not_validated")
    add("Singapore with verified Simplified Chinese", {"account_locale": ev("zh-SG"), "country": "SG"}, "account", "zh-Hans", 3)
    add("Taiwan locale is Traditional Chinese", {"explicit": [ev("zh-TW")]}, "account", "zh-Hant", 1)
    add("mainland China locale is Simplified Chinese", {"explicit": [ev("zh-CN")]}, "account", "zh-Hans", 1)
    add("explicit script tag zh-Hant", {"explicit": [ev("zh-Hant")]}, "account", "zh-Hant", 1)
    add("Chinese without a verified script falls back", {"explicit": [ev("zh")], "country": "HK"}, "account", "en", 5, "chinese_script_not_verified")
    add("Spanish outside Spain is not assumed to be European Spanish", {"explicit": [ev("es-MX")]}, "account", "en", 5)
    add("unsupported language falls back", {"explicit": [ev("it-IT")]}, "account", "en", 5)
    add("conflicting explicit preferences at account level", {"explicit": [ev("fr-FR", at="2026-11-01"), ev("de-DE", at="2026-11-02")]}, "account", "en", 5, "conflicting_explicit_preferences")
    add("newest explicit preference wins for one person", {"explicit": [ev("fr-FR", at="2026-11-01"), ev("de-DE", at="2026-11-02")]}, "individual", "de-DE", 1)
    add("recipients that all share a verified language", {"recipients": [ev("fr-FR"), ev("fr-BE"), ev("fr-FR")]}, "account", "fr-FR", 3)
    add("recipients with different languages", {"recipients": [ev("fr-FR"), ev("de-DE")]}, "account", "en", 5)
    add("recipients with one unverified language", {"recipients": [ev("fr-FR"), {"locale": "fr-FR", "verified": False}]}, "account", "en", 5)
    add("individual uses the person's own verified locale", {"recipients": [ev("nl-NL")], "account_locale": ev("de-DE")}, "individual", "nl-NL", 3)
    add("customer name and email domain are never evidence", {"name": "Müller", "email_domain": "example.de"}, "account", "en", 5)
    return C

def language_change_cases():
    import journey_sim as js
    C = []
    def case(name, ok, note=""): C.append({"name": name, "ok": bool(ok), "note": note})
    base = lz.journey_locale(lz.select_locale({"established": [{"locale": "fr-FR", "verified": True}]}))
    nb, ch, why = lz.apply_language_change(base, lz.select_locale({"explicit": [{"locale": "de-DE", "verified": True, "at": "2026-12-03"}]}), "2026-12-03")
    case("a newer explicit preference changes the stored locale", ch and nb["locale"] == "de-DE" and nb["history"][-1]["locale"] == "fr-FR", why)
    nb2, ch2, why2 = lz.apply_language_change(base, lz.select_locale({"account_locale": {"locale": "de-DE", "verified": True}}), "2026-12-03")
    case("a verified locale does not override an established language", not ch2 and nb2["locale"] == "fr-FR", why2)
    nb3, ch3, why3 = lz.apply_language_change(base, lz.select_locale({"explicit": [{"locale": "de-DE", "verified": False}]}), "2026-12-03")
    case("an unverified change is ignored", not ch3 and nb3["locale"] == "fr-FR", why3)
    nb4, ch4, why4 = lz.apply_language_change(base, lz.select_locale({"explicit": [{"locale": "it-IT", "verified": True}]}), "2026-12-03")
    case("an unsupported language does not replace the stored locale", not ch4 and nb4["locale"] == "fr-FR", why4)
    # a mid-journey change: same events, counters and decisions as the unchanged journey
    def run(change):
        s = js.Sim("S1", "Happy path: milestones 1 to 4", "language change test", js.CV)
        for k in (1, 2, 3):
            if change and k == 2: s.set_language(lz.select_locale({"explicit": [{"locale": "es-ES", "verified": True, "at": "2026-12-20"}]}), "2026-12-20")
            s.tick(7 * k, "Week %d" % (k + 1), steps=js.all_done_for(s, k), proof={j: True for j in range(1, k + 1)}, wm=None)
        s.tick(28, "Week 5", steps=js.all_done_for(s, 4), proof={j: True for j in range(1, 5)})
        return s
    a, b = run(False), run(True)
    strip = lambda s: json.dumps([{k: v for k, v in e.items() if k not in ("rt", "render", "locale")} for e in s.events], sort_keys=True, default=str)
    case("a language change does not restart the journey, reset counters or add an email", strip(a) == strip(b) and len(a.events) == len(b.events), "%d events in both runs" % len(a.events))
    case("the locale block records the change and keeps the earlier locale", b.ctx["locale"]["locale"] == "es-ES" and b.ctx["locale"]["history"], str(b.ctx["locale"].get("history")))
    return C

def script_checks():
    try: import opencc
    except Exception: return None
    return opencc.OpenCC("t2s"), opencc.OpenCC("s2t")

def run(data=None):
    data = data or json.load(open(os.path.join(OUT, "journey_board_data.json")))
    res = {"version": lz.VERSION, "groups": {}, "note": "Automated checks only. Qualified linguistic review is separate and still pending for every non-English locale; no native-level claim is made."}
    def grp(name): return res["groups"].setdefault(name, [])
    def add(g, name, ok, note=""): grp(g).append({"name": name, "ok": bool(ok), "note": note})
    model = json.load(open(os.path.join(R, "programs", "model.json"))); src = lz.source_strings(model)
    inv = sorted(set(G["invariant_names"] + G["ui_labels"]), key=len, reverse=True)
    sc = script_checks()
    # 1 packs
    for tag in LOCS:
        pk = lz.load_pack(tag); en = pk["entries"]
        add("Translation packs", "%s covers all %d English source strings" % (tag, len(src)), all(s in en for s in src), "%d entries" % len(en))
        add("Translation packs", "%s placeholders identical to English" % tag, all(sorted(re.findall(r"\{\w+\}", s)) == sorted(re.findall(r"\{\w+\}", en.get(s, ""))) for s in src))
        add("Translation packs", "%s is NFC, no replacement characters, no control characters" % tag, all(lz.nfc_ok(v) and not re.search(r"[\x00-\x08\x0b-\x1f]", v) for v in en.values()))
        bad = [s for s in src if en.get(s, "") == s and re.search(r"[A-Za-z]{4,}", re.sub(r"\{\w+\}", "", s)) and s not in G["invariant_strings"] and not (set(re.findall(r"[A-Za-z][A-Za-z']+", re.sub(r"\{\w+\}", "", s))) <= {w for n in inv for w in n.split()} | {"Katalon","TestOps","Settings","Project","Amelia"})]
        add("Translation packs", "%s has no untranslated customer-facing English text" % tag, not bad, "; ".join(bad[:3]))
        add("Translation packs", "%s keeps implementation, automated, AI-assisted and qualified linguistic review as four separate statuses" % tag, all(pk["review"].get(x) for x in ("implementation", "automated", "ai_assisted", "linguistic")))
        add("Translation packs", "%s review status is explicit (automated %s, linguistic %s)" % (tag, pk["review"].get("automated"), pk["review"].get("linguistic")), pk["review"].get("linguistic") in ("pending", "approved"))
    # 2 terminology
    for tag in LOCS:
        en = lz.load_pack(tag)["entries"]; bad = []
        for s in src:
            t = en[s]
            for n in inv:
                if re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", s) and n not in t.replace("-", " "): bad.append("%s missing in %r" % (n, t[:50])); break
        add("Terminology", "%s keeps product names and UI labels verbatim" % tag, not bad, "; ".join(bad[:2]))
        bad = []
        for cname, c in G["concepts"].items():
            for s in src:
                if re.search(c["en"], s, re.I) and not any(f.lower() in en[s].lower() for f in c[tag]): bad.append("%s: %r" % (cname, en[s][:50]))
        add("Terminology", "%s uses the approved concept terms (%s)" % (tag, ", ".join(G["concepts"])), not bad, "; ".join(bad[:3]))
        fb = [f for f in G["forbidden"].get(tag, []) if any(f in en[s] for s in src)]
        add("Terminology", "%s avoids the forbidden variants" % tag, not fb, ", ".join(fb))
        pr = [f for f in G.get("pressure_terms", {}).get(tag, []) if any(f.lower() in en[s].lower() for s in src)]
        add("Cultural tone", "%s has no accusatory or pressuring wording" % tag, not pr, ", ".join(pr))
    # 3 chinese writing system
    if sc:
        t2s, s2t = sc
        add("Chinese writing system", "zh-Hans pack uses Simplified characters only", all(t2s.convert(v) == v for v in lz.load_pack("zh-Hans")["entries"].values()))
        add("Chinese writing system", "zh-Hant pack uses Traditional characters only", all(mask(s2t.convert(v)) == mask(v) for v in lz.load_pack("zh-Hant")["entries"].values()))
    else: add("Chinese writing system", "OpenCC is available for the script check", False, "pip install opencc-python-reimplemented")
    # 4 rendered emails
    emails = []
    for s in data["scenarios"]:
        for ev in s["events"]:
            if ev["kind"] == "email": emails.append((s, ev))
    loc = data.get("localization", {})
    add("Journey consistency", "every language renders the same decisions, counters and email sequence as English", loc.get("parity") and all(loc["parity"].get(t) for t in LOCS), "parity %s" % loc.get("parity"))
    add("Journey consistency", "every email has a rendering in every language", all(all(t in (ev.get("email_l") or {}) for t in LOCS) for _, ev in emails), "%d emails x %d languages" % (len(emails), len(LOCS)))
    add("Terminology", "no text is left without a translation or an approved invariant", all(not loc.get("missing", {}).get(t) for t in LOCS), "; ".join("%s: %s" % (t, loc.get("missing", {}).get(t)[:3]) for t in LOCS if loc.get("missing", {}).get(t)))
    for tag in LOCS:
        L = [(s, ev, ev["email_l"][tag], ev["email"]) for s, ev in emails if tag in (ev.get("email_l") or {})]
        if not L: continue
        txt = lambda e: e["text"]
        add("Rendering", "%s: lang attribute is %s on every email" % (tag, tag), all(('lang="%s"' % tag) in e["html"] for _, _, e, _ in L))
        add("Rendering", "%s: NFC, no replacement or control characters" % tag, all(lz.nfc_ok(txt(e)) and not re.search(r"[\x00-\x08\x0b-\x1f]", txt(e)) for _, _, e, _ in L))
        add("Preservation", "%s: all numbers and measurement windows equal the English email" % tag, all(digits(txt(e)) == digits(txt(en)) for _, _, e, en in L), "first mismatch: " + next(("%s %s vs %s" % (ev["email_type"], digits(txt(e)), digits(txt(en))) for _, ev, e, en in L if digits(txt(e)) != digits(txt(en))), "none"))
        add("Preservation", "%s: links and videos equal the English email" % tag, all(e["links"] == en["links"] for _, _, e, en in L))
        add("Preservation", "%s: open and done milestone rows equal the English counts" % tag, all(len(e["open"]) == len(en["open"]) and len(e["done"]) == len(en["done"]) for _, _, e, en in L))
        def vids_noted(h):
            links = [m.end() for m in re.finditer(r'<a [^>]*href="https?://(?:www\.)?(?:youtube\.com|youtu\.be)[^"]*"[^>]*>.*?</a>', h, re.S)]
            return bool(links) and all(re.match(r"\s*<span class=\"note\">[^<]+</span>", h[e:]) for e in links)
        with_vid = [e for _, _, e, _ in L if re.search(r"youtu", e["html"])]
        add("Preservation", "%s: every video link states that the video is in English (%d emails with videos)" % (tag, len(with_vid)), bool(with_vid) and all(vids_noted(e["html"]) for e in with_vid))
        em = G["english_markers"]; leaks = []
        for _, ev, e, _ in L:
            t = txt(e).split("\n\n", 1)[-1]   # the first block is the preview header (From, To, CC, Subject), which is internal
            subj = re.search(r"Subject (.*)", txt(e)); t = t + " " + (subj.group(1) if subj else "")
            for n in inv: t = re.sub(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", " ", t)
            t = re.sub(r"https?://\S+", " ", t); t = re.sub(r"Evidence and checks.*", " ", t, flags=re.S)
            hit = [w for w in re.findall(r"[A-Za-z']+", t) if w.lower() in em]
            if hit: leaks.append("%s %s" % (ev["email_type"], sorted(set(hit))[:3]))
        add("Rendering", "%s: no English sentences left in the email" % tag, not leaks, "; ".join(leaks[:3]))
        over = []
        for _, ev, e, en in L:
            lim = lz.length_limit("w " * en["words"], tag)
            if e["units"] > lim: over.append("%s %d>%d" % (ev["email_type"], e["units"], lim))
        add("Length", "%s: every email stays within the %s limit" % (tag, lz.REG["supported"][tag]["length"]["unit"]), not over, "; ".join(over[:3]))
        add("Layout", "%s: no horizontal overflow at 375 px and 1100 px" % tag, all(e["fit"].get("375") and e["fit"].get("1100") for _, _, e, _ in L), "%d emails measured at two widths" % len(L))
        # follow-up levels stay different, individuals get no FU3
        en_pack = lz.load_pack(tag)["entries"]
        def tpl(en_text):
            rx = re.escape(en_pack[en_text]); rx = re.sub(r"\\\{\w+\\\}", ".+?", rx); return re.compile(rx.replace("\\ ", "\\s+").replace("\xa0", "\\s"), re.S)
        QS = {"FU1": tpl("Is there anything preventing your team from {action}?"), "FU2": tpl("Is this the kind of result your team is hoping to achieve with Katalon?"), "FU3": tpl("Would your team like to start {capability} now, or would this be more relevant at a later stage?")}
        bad = []
        for s_, ev, e, _ in L:
            t = ev.get("email_type")
            if t in QS and s_.get("family") != "individual":
                t_ = re.sub(r"\s+", " ", e["text"])
                for k, rx in QS.items():
                    if (k == t) != bool(rx.search(t_.replace("\xa0", " "))): bad.append("%s in %s" % (k, t))
        add("Follow-up levels", "%s: FU1 asks about the action, FU2 about the outcome, FU3 about the capability, each only in its own email" % tag, not bad, "; ".join(bad[:3]))
        add("Follow-up levels", "%s: no FU3 email exists in an individual journey" % tag, not any(ev.get("email_type") == "FU3" for s_, ev, _, _ in L if s_.get("family") == "individual"))
        if tag == "fr-FR": add("Rendering", "fr-FR: a no-break space precedes ? ! : ;", all(not re.search(r"\S [?!:;]", re.sub(r"https?://\S+", "", txt(e))) for _, _, e, _ in L))
        if sc and tag in ("zh-Hans", "zh-Hant"):
            conv = sc[0] if tag == "zh-Hans" else sc[1]
            add("Chinese writing system", "%s: every rendered email uses the correct writing system" % tag, all(mask(conv.convert(txt(e))) == mask(txt(e)) for _, _, e, _ in L))
    # 5 selection, language change, production gate
    for c in selection_cases(): add("Language selection", c["name"], c["ok"], "got %s; expected %s" % (c["got"], c["expected"]))
    for c in language_change_cases(): add("Language change", c["name"], c["ok"], c.get("note", ""))
    for tag in LOCS:
        pr = lz.effective_locale(lz.select_locale({"explicit": [{"locale": tag, "verified": True}]}), "production"); pv = lz.effective_locale(lz.select_locale({"explicit": [{"locale": tag, "verified": True}]}), "preview")
        pending = lz.load_pack(tag)["review"].get("linguistic") != "approved"
        add("Production gate", "%s: production sends use %s with an auditable reason" % (tag, "English (linguistic review pending)" if pending else tag), (pr["locale"] == "en" and pr.get("fallback_reason") == "linguistic_review_pending" and pr["selected_locale"] == tag) if pending else pr["locale"] == tag)
        add("Production gate", "%s: preview shows the selected locale" % tag, pv["locale"] == tag)
    # 6 audit fields travel with the journey
    first = data["scenarios"][0]["events"][0].get("locale") or {}
    add("Audit", "the journey context stores locale, evidence source and fallback reason", all(k in first for k in ("locale", "rule", "source", "evidence", "fallback_reason", "localization_version")), str(sorted(first)))
    tot = sum(len(v) for v in res["groups"].values()); bad = [(g, x["name"]) for g, v in res["groups"].items() for x in v if not x["ok"]]
    res["summary"] = {"checks": tot, "failed": len(bad), "failures": bad[:40], "linguistic_review": {t: lz.load_pack(t)["review"].get("linguistic") for t in LOCS}}
    return res

if __name__ == "__main__":
    res = run(); json.dump(res, open(os.path.join(OUT, "localization_check.json"), "w"), ensure_ascii=False, indent=1)
    for g, v in res["groups"].items(): print("%-22s %d/%d" % (g, sum(x["ok"] for x in v), len(v)))
    for g, n in res["summary"]["failures"]: print("FAIL", g, n)
    for g, v in res["groups"].items():
        for x in v:
            if not x["ok"]: print("   ", g, x["name"], "|", x["note"][:200])
    print("localization check: %d checks, %d failed (automated only; linguistic review pending)" % (res["summary"]["checks"], res["summary"]["failed"]))
    sys.exit(1 if res["summary"]["failed"] else 0)
