#!/usr/bin/env python3
"""Language and cultural localization layer (Linh, 4 Dec 2026).

Order of work for one email: 1) resolve the business content from programs/model.json (never changed here), 2) choose the language
(select_locale, with evidence and fallback reason), 3) apply the versioned wording of that language (localize_model / localize_rt),
4) render. Nothing is translated at run time: wording comes only from committed files in programs/localization/ (translation memory keyed
by the English source text, so a changed English text is detected as missing, never silently shown in the wrong language).

Production restriction: effective_locale(record, mode="production") returns English unless the locale file records an approved linguistic review.
Preview mode (the Journey Preview Board) shows every supported language and labels it as automated-validation only.

No personal data access is added: select_locale works on evidence handed to it (a verified preference, a language established in earlier
communication, a verified locale, a country). Salesforce holds no language field; see definitions/localization.md.
"""
import copy, json, os, re, unicodedata

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LDIR = os.path.join(R, "programs", "localization")
ENGLISH = "en"

def _load(p):
    with open(p, encoding="utf-8") as f: return json.load(f)

REG = _load(os.path.join(LDIR, "locales.json"))
SUPPORTED = list(REG["supported"])
VERSION = REG["version"]
_TM = {}

def locale_file(tag): return os.path.join(LDIR, tag + ".json")

def load_pack(tag):
    """The locale file: entries (English text -> wording), overrides (model paths without an English text), review block."""
    if tag == ENGLISH: return {"locale": ENGLISH, "entries": {}, "overrides": {}, "review": {"automated": "source language", "linguistic": "source language"}}
    if tag not in _TM:
        p = locale_file(tag)
        _TM[tag] = _load(p) if os.path.exists(p) else {"locale": tag, "entries": {}, "overrides": {}, "review": {"automated": "missing", "linguistic": "pending"}}
    return _TM[tag]

def glossary(): return _load(os.path.join(LDIR, "glossary.json"))

# ---------------------------------------------------------------- language selection
def country_code(raw):
    """ISO code from an ISO code or a Salesforce country name. Unknown values give None: nothing is guessed."""
    if not raw: return None
    s = str(raw).strip()
    if re.fullmatch(r"[A-Za-z]{2}", s): return s.upper() if s.upper() in REG["countries"]["iso"] else None
    return REG["countries"]["names"].get(s.lower())

def normalize_tag(raw, country=None):
    """Raw BCP 47 tag -> (supported locale or None, note, reason). Country only settles a generic tag (es, zh)."""
    if not raw: return None, "", "empty"
    s = str(raw).strip().replace("_", "-"); parts = s.split("-"); lang = parts[0].lower()
    script = next((p.title() for p in parts[1:] if len(p) == 4 and p.isalpha()), None)
    region = next((p.upper() for p in parts[1:] if (len(p) == 2 and p.isalpha()) or (len(p) == 3 and p.isdigit())), None)
    cc = country_code(country); tp = REG["tag_policy"]
    if lang in ("en", "fr", "de", "nl"):
        ok = tp["accepted_regions"][lang]
        if region and ok != "*" and region not in ok: return None, "", "unsupported_variant:%s" % s
        tag = tp["language_map"][lang]
        note = "" if not region or tag.endswith("-" + region) or lang == "en" else "regional variant %s uses the standard written %s" % (region, REG["supported"][tag]["name"])
        return tag, note, ""
    if lang == "es":
        sp = tp["spanish"]; r = region or cc
        if r == sp["supported_region"]: return "es-ES", "" if region else "region ES from supporting country evidence", ""
        if r in sp["unsupported_regions"]: return None, "", "unsupported_variant:%s" % s
        return None, "", "spanish_variant_not_verified"
    if lang == "zh":
        z = tp["chinese"]
        if region in z.get("hant_unvalidated_regions", []): return None, "", "zh_hant_hk_mo_not_validated"   # the pack is Taiwan wording; Hong Kong and Macau are not validated, even with an explicit Hant script
        if script in z["hans_scripts"]: return "zh-Hans", "", ""
        if script in z["hant_scripts"]: return "zh-Hant", "" if region == "TW" else "Traditional Chinese with Taiwan wording; Hong Kong and Macau not validated", ""
        if region in z["hans_regions"]: return "zh-Hans", "", ""   # a region inside the verified tag (zh-CN, zh-SG); the account country never settles the script
        if region in z["hant_regions"]: return "zh-Hant", "", ""
        return None, "", "chinese_script_not_verified"
    return None, "", "unsupported_language:%s" % lang

def _ev(rank, name, tag, source, evidence, note="", extra=None):
    d = {"locale": tag, "rank": rank, "rule": name, "source": source, "evidence": evidence, "variant_note": note, "fallback_reason": "", "supporting_country": None}
    d.update(extra or {}); return d

def _fallback(reason, country=None, candidates=None):
    return {"locale": ENGLISH, "rank": 5, "rule": "english_fallback", "source": "default", "evidence": "no usable language evidence", "variant_note": "", "fallback_reason": reason, "supporting_country": country, "candidates": candidates or []}

def select_locale(ev, level="account"):
    """Choose the communication language.

    ev keys (all optional): explicit [{locale, verified, source, at}], established [{locale, verified, source, at}],
    recipients [{id, locale, verified, source}], account_locale {locale, verified, source}, country (code or name).
    level: 'account' or 'individual'. Returns a record: locale, rank, rule, source, evidence, variant_note, fallback_reason, supporting_country.
    Rules: an unverified value is never used; country and names are supporting evidence only; conflicts and unsupported values fall to English with a reason."""
    country = country_code(ev.get("country")); issues = []
    def usable(items, rank_name):
        out = []
        for it in items or []:
            if not it.get("verified"): issues.append("%s: unverified value ignored" % rank_name); continue
            tag, note, why = normalize_tag(it.get("locale"), country)
            if tag: out.append((tag, it, note))
            else: issues.append("%s: %s" % (rank_name, why or "unsupported"))
        return out
    # 1 explicit preference, newest first
    ex = sorted(usable(ev.get("explicit"), "explicit"), key=lambda x: str(x[1].get("at", "")), reverse=True)
    if ex:
        tags = {t for t, _, _ in ex}
        if level == "account" and len(tags) > 1:
            return dict(_fallback("conflicting_explicit_preferences", country, sorted(tags)), evidence="explicit preferences differ: %s" % ", ".join(sorted(tags)))
        t, it, note = ex[0]
        return _ev(1, "explicit_preference", t, it.get("source", "customer_statement"), "customer stated a language preference", note, {"supporting_country": country})
    # 2 established language of earlier communication
    es = usable(ev.get("established"), "established")
    if es:
        tags = {t for t, _, _ in es}
        if len(tags) > 1: return dict(_fallback("conflicting_established_languages", country, sorted(tags)), evidence="earlier communication used several languages")
        t, it, note = es[0]
        return _ev(2, "established_communication", t, it.get("source", "thread"), "language already used with this customer", note, {"supporting_country": country})
    # 3 verified locale
    if level == "individual":
        rec = (ev.get("recipients") or [None])[0]
        v = usable([rec] if rec else [], "verified_locale")
        if v: t, it, note = v[0]; return _ev(3, "verified_locale", t, it.get("source", "contact_locale"), "the person's verified locale", note, {"supporting_country": country})
    else:
        rec = ev.get("recipients") or []
        if rec:
            v = usable(rec, "verified_locale"); tags = {t for t, _, _ in v}
            if len(v) == len(rec) and len(tags) == 1:
                t, it, note = v[0]; return _ev(3, "verified_locale", t, it.get("source", "contact_locale"), "all %d recipients share this verified locale" % len(rec), note, {"supporting_country": country})
            if tags and (len(tags) > 1 or len(v) < len(rec)):
                issues.append("recipients: verified languages %s for %d of %d recipients" % (sorted(tags) or "none", len(v), len(rec)))
        al = ev.get("account_locale")
        v = usable([al] if al else [], "account_locale")
        if v and not rec: t, it, note = v[0]; return _ev(3, "verified_locale", t, it.get("source", "account_locale"), "the account's verified locale", note, {"supporting_country": country})
    # 4 country is supporting evidence only: it can explain, never select
    reason = "no_verified_language_evidence"
    if any("conflicting" in i or "differ" in i or "recipients: verified" in i for i in issues): reason = "recipients_languages_differ_or_incomplete"
    if any("unsupported_variant" in i for i in issues): reason = next(i for i in issues if "unsupported_variant" in i).split(": ", 1)[1]
    if any("unsupported_language" in i for i in issues): reason = next(i for i in issues if "unsupported_language" in i).split(": ", 1)[1]
    if any("chinese_script_not_verified" in i for i in issues): reason = "chinese_script_not_verified"
    if any("spanish_variant_not_verified" in i for i in issues): reason = "spanish_variant_not_verified"
    if any("zh_hant_hk_mo_not_validated" in i for i in issues): reason = "zh_hant_hk_mo_not_validated"
    f = _fallback(reason, country)
    f["evidence"] = "; ".join(issues) if issues else "no language evidence"
    if country: f["evidence"] += ("; " if f["evidence"] else "") + "country %s is supporting evidence only%s" % (country, " (multilingual)" if country in REG["countries"]["multilingual"] else "")
    return f

def effective_locale(record, mode="preview"):
    """The locale the email is rendered in. Production needs an approved linguistic review: otherwise English with an auditable reason."""
    tag = record["locale"]; out = dict(record); out["selected_locale"] = tag; out["mode"] = mode
    pack = load_pack(tag); rv = pack.get("review", {})
    out["automated_validation"] = rv.get("automated", "not run"); out["linguistic_review"] = rv.get("linguistic", "pending")
    if mode == "production" and tag != ENGLISH and rv.get("linguistic") != "approved":
        out["locale"] = ENGLISH; out["fallback_reason"] = (record.get("fallback_reason") or "") or "linguistic_review_pending"
    out["localization_version"] = VERSION
    return out

def journey_locale(record, history=None):
    """Locale block stored in the journey context (selected locale, evidence source, fallback reason, versions)."""
    d = {k: record.get(k) for k in ("locale", "rank", "rule", "source", "evidence", "variant_note", "fallback_reason", "supporting_country")}
    d["localization_version"] = VERSION; d["history"] = list(history or [])
    return d

def apply_language_change(block, new_record, at="", counters=None):
    """Update the stored locale. Returns (block, changed, why). Never touches counters, emails or the journey state."""
    old_rank = block.get("rank", 5); nr = new_record.get("rank", 5)
    same = new_record["locale"] == block["locale"]
    if same: return block, False, "same locale"
    explicit_newer = nr == 1 and (old_rank != 1 or str(at) >= str(block.get("at", "")))
    established_over_lower = nr == 2 and old_rank > 2
    if not (explicit_newer or established_over_lower):
        return block, False, "kept: the new evidence (rank %d, %s) does not outrank the stored selection (rank %d, %s)" % (nr, new_record.get("rule"), old_rank, block.get("rule"))
    nb = journey_locale(new_record, list(block.get("history", [])) + [{"locale": block["locale"], "until": at, "rule": block.get("rule")}]); nb["at"] = at
    return nb, True, "changed by verified evidence (%s)" % new_record.get("rule")

# ---------------------------------------------------------------- wording
class Translator:
    def __init__(self, tag):
        self.tag = tag; self.pack = load_pack(tag); self.exact = self.pack.get("entries", {}); self.tpl = []; self.missing = set()
        g = glossary(); self.inv = set(g.get("invariant_strings", []) + g.get("invariant_names", []) + g.get("ui_labels", [])); self.inv_rx = [re.compile(x) for x in g.get("invariant_patterns", [])]
        for en, tg in self.exact.items():
            if "{" in en:
                rx = re.escape(en); names = re.findall(r"\\\{(\w+)\\\}", rx)
                rx = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>.+?)", rx)
                self.tpl.append((re.compile("^" + rx + "$", re.S), tg))
    def tr(self, s):
        if self.tag == ENGLISH or not isinstance(s, str) or not s.strip(): return s
        if s in self.exact: return self.exact[s]
        for rx, tg in self.tpl:
            m = rx.match(s)
            if m:
                out = tg
                for k, v in m.groupdict().items(): out = out.replace("{" + k + "}", v)
                return out
        if s in self.inv or any(rx.match(s) for rx in self.inv_rx) or re.fullmatch(r"[a-z][a-z_]*", s): return s   # names, ids, URLs and internal keys
        if re.search(r"[A-Za-z]{3,}", s): self.missing.add(s)
        return s
    def deep(self, o):
        if isinstance(o, str): return self.tr(o)
        if isinstance(o, dict): return {k: (v if str(k).startswith("_") else self.deep(v)) for k, v in o.items()}
        if isinstance(o, list): return [self.deep(v) for v in o]
        return o

SKIP_EMAIL = {"_note", "needs_fix", "needs_fix_note", "ready_summary", "fix_labels", "hook_note", "max_words", "intro_source", "ai_in_email_note", "to_admin", "to_user", "cc_preview", "hook", "hook_review"}
STEP_FIELDS = ("do", "first", "first_one", "clause", "done_text", "product", "value", "outcome", "prereq")

IDENT_KEYS = {"cap", "lang", "video_lang_note"}
def source_strings(model):
    """Every English text the journey emails can show, in a stable order, without duplicates. Translation memory entries are keyed by these texts."""
    out = []; seen = set()
    def add(s):
        if isinstance(s, str) and s.strip() and (re.search(r"[A-Za-z]", s) or s.strip() == ".") and s not in seen: seen.add(s); out.append(s)
    def walk(o):
        if isinstance(o, str): add(o)
        elif isinstance(o, dict):
            for k, v in o.items():
                if k in IDENT_KEYS or k == "_note": continue
                walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk({k: v for k, v in model["email"].items() if k not in SKIP_EMAIL})
    for pk in ("true_automation", "true_manual"):
        for sid, d in model[pk].items():
            for f in STEP_FIELDS: add(d.get(f))
    for v in model["videos"].values(): add(v)
    for v in (model["ai_pairs"].get("labels") or {}).values():
        if isinstance(v, dict): add(v.get("when"))
    for pk in ("true_automation", "true_manual"):
        for x in model["milestones"][pk].values():
            for v in x.values(): add(v)
    add(model["email"]["tiles"]["tp"]["cap"])   # tile caption: its key is "cap" like the capability ids that stay untranslated, so it is added here, after the ordered list
    return out

def set_path(o, path, val):
    cur = o
    for k in path.split(".")[:-1]: cur = cur.setdefault(k, {})
    cur[path.split(".")[-1]] = val

def localize_model(model, tag):
    """A localized copy of the model for rendering only. The English model stays the source of every business rule and step state."""
    t = Translator(tag); m = copy.deepcopy(model)
    if tag == ENGLISH: return m, t
    m["email"] = {k: (t.deep(v) if k not in SKIP_EMAIL else v) for k, v in m["email"].items()}
    for pk in ("true_automation", "true_manual"):
        for sid, d in m[pk].items():
            for f in STEP_FIELDS:
                if isinstance(d.get(f), str): d[f] = t.tr(d[f])
    m["videos"] = {k: (t.tr(v) if isinstance(v, str) else v) for k, v in m["videos"].items()}
    for k, v in (m["ai_pairs"].get("labels") or {}).items():
        if isinstance(v, dict) and v.get("when"): v["when"] = t.tr(v["when"])
    for pk in ("true_automation", "true_manual"):
        for n, x in m["milestones"][pk].items():
            for f, v in list(x.items()):
                if isinstance(v, str): x[f] = t.tr(v)
    for path, val in (t.pack.get("overrides") or {}).items(): set_path(m, path, val)
    return m, t

def localize_msinfo(msinfo, model_loc):
    """The page data (E, M, videos) for a locale, taken from the localized model so the browser renders the same wording."""
    ms = copy.deepcopy(msinfo)
    ms["email"] = model_loc["email"]; ms["videos"] = model_loc["videos"]
    for pk in ("True Automation", "True Manual"):
        k = {"True Automation": "true_automation", "True Manual": "true_manual"}[pk]
        if pk in ms.get("m", {}):
            for n, x in ms["m"][pk].items():
                src = model_loc["milestones"][k].get(str(n), {})
                for f in list(x):
                    if isinstance(x[f], str) and isinstance(src.get(f), str): x[f] = src[f]
    return ms

def localize_rt(rt, tr, model_en, model_loc):
    """Route rows of one email in the locale. Step text and clauses come from the localized model; the milestone sentence is rebuilt with the locale's list joiner."""
    r = copy.deepcopy(rt)
    sentence = r.pop("sentence", "")
    r = tr.deep(r)
    if sentence:
        pk = {"True Automation": "true_automation", "True Manual": "true_manual"}.get(rt.get("pk"), None)
        clauses = [tr.tr(x["cl"]) for x in rt["cur"]] if rt.get("cur") else []
        join = (model_loc["email"].get("list_and") or "and")
        em = model_loc["email"]; comma = em.get("list_comma") or ", "; sp = "" if em.get("list_nospace") else " "
        body = clauses[0] if len(clauses) == 1 else comma.join(clauses[:-1]) + sp + join + sp + clauses[-1]
        end = (model_loc["email"].get("sentence_end") or ".")
        wt = ""
        if pk:
            w = model_loc.get("windows") or {}
            t_ = (((model_loc.get("milestones") or {}).get(pk) or {}).get(str(rt["t"])) or {}).get("window_text")
            if t_ and w: wt = t_.format(min_weeks=w["m3"]["min_weeks"], weeks=w["m3"]["weeks"], days=w["m4"]["days"])
        r["sentence"] = model_loc["email"]["reach_prefix"].format(n=rt["t"]) + (" " if not model_loc["email"].get("reach_nospace") else "") + body + end + ((" " + wt) if wt else "")
    return r

def polish(s, tag):
    """Typography that is a rule of the script, not a translation: no space after a full-width colon in Chinese (the page joins a label and its text with one space)."""
    if tag.startswith("zh"):
        s = re.sub("：(</b>)? +", lambda m: "：" + (m.group(1) or ""), s)
        s = re.sub("([。？！；，、])[ \t]+(?=[㐀-鿿])", r"\1", s)
    return s

def apply_orthography(text, tag, record):
    """Region orthography that is a rule, not a translation: Swiss and Liechtenstein German writes ss for the eszett."""
    reg = REG["tag_policy"]["orthography"]
    key = None
    for k, v in reg.items():
        if record and record.get("variant_note", "").startswith("regional variant") and k.split("-")[1] in record.get("variant_note", ""): key = v
    if key == "ss_for_eszett": return text.replace("ß", "ss")
    return text

# ---------------------------------------------------------------- measurements used by the checks
CJK = re.compile(r"[㐀-䶿一-鿿豈-﫿]")
def length_units(text, tag):
    if REG["supported"][tag]["length"]["unit"] == "cjk_chars": return len(CJK.findall(text)) + len(re.findall(r"[A-Za-z0-9]+", text))
    return len(re.findall(r"\S+", text))
def length_limit(en_text, tag):
    L = REG["supported"][tag]["length"]; n = len(re.findall(r"\S+", en_text))
    if L["unit"] == "cjk_chars": return int(n * L["max_per_en_word"] + L.get("slack", 0))
    return int(n * L["max_ratio"] + 3)

def nfc_ok(s): return unicodedata.normalize("NFC", s) == s and "�" not in s

def audit(tag, tr):
    return {"locale": tag, "localization_version": VERSION, "missing_translations": sorted(tr.missing), "review": load_pack(tag).get("review")}

if __name__ == "__main__":
    import sys
    print(json.dumps(select_locale(json.loads(sys.argv[1])) if len(sys.argv) > 1 else {"supported": SUPPORTED, "version": VERSION}, ensure_ascii=False, indent=1))
