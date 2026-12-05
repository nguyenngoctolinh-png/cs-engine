#!/usr/bin/env python3
"""INITIAL IMPORT ONLY (4 Dec 2026). After it ran, the packs in programs/localization are the source of truth and are edited directly; the index lists it read no longer line up once the model gains strings.
Build programs/localization/<tag>.json from index-aligned translation lists (idx|text per line).
Checks: every English source string has one translation, placeholders are identical, no empty text, NFC.
zh-Hant is derived from zh-Hans (OpenCC s2twp plus the term table below) and stays linguistically pending."""
import json, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import localization as lz

OVR = {
 "fr-FR": {"email.lang": "fr-FR", "email.video_lang_note": "vidéo en anglais", "email.list_and": "et", "email.sentence_end": "."},
 "es-ES": {"email.lang": "es-ES", "email.video_lang_note": "vídeo en inglés", "email.list_and": "y", "email.sentence_end": "."},
 "de-DE": {"email.lang": "de-DE", "email.video_lang_note": "Video auf Englisch", "email.list_and": "und", "email.sentence_end": "."},
 "nl-NL": {"email.lang": "nl-NL", "email.video_lang_note": "video in het Engels", "email.list_and": "en", "email.sentence_end": "."},
 "zh-Hans": {"email.lang": "zh-Hans", "email.video_lang_note": "视频为英文", "email.list_and": "和", "email.list_comma": "、", "email.list_nospace": True, "email.reach_nospace": True, "email.sentence_end": "。"},
 "zh-Hant": {"email.lang": "zh-Hant", "email.video_lang_note": "影片為英文", "email.list_and": "和", "email.list_comma": "、", "email.list_nospace": True, "email.reach_nospace": True, "email.sentence_end": "。"},
}
HANT_TERMS = [("錄制", "錄製"), ("膝上型電腦", "筆記型電腦"), ("預釋出", "預發布"), ("迴歸", "回歸"), ("連線", "連接"), ("釋出", "發布"), ("膝上型", "筆記型"), ("測試用例", "測試案例"), ("運行", "執行"), ("運作", "運作"), ("代碼倉庫", "程式碼儲存庫"), ("倉庫", "儲存庫"), ("筆記本電腦", "筆記型電腦"), ("僅在貴公司內部網路", "僅限貴公司內部網路"), ("登錄", "登入"), ("預發佈", "預發布"), ("預發布站點", "預發布網站"), ("站點", "網站"), ("視頻", "影片"), ("信息", "資訊")]
NB = " "

def placeholders(s): return sorted(re.findall(r"\{\w+\}", s))

def load_lines(path):
    d = {}
    for ln in open(path, encoding="utf-8").read().split("\n"):
        if not ln.strip(): continue
        i, t = ln.split("|", 1); d[int(i)] = t
    return d

def french(t):
    t = re.sub(r"(?<=\S) ([?!:;»])", NB + r"\1", t)
    return t.replace("« ", "«" + NB)

def build(tag, tr_dir, src):
    if tag == "zh-Hant":
        import opencc
        cc = opencc.OpenCC("s2twp")
        base = load_lines(os.path.join(tr_dir, "zh-Hans.txt"))
        lines = {}
        for i, t in base.items():
            u = cc.convert(t)
            for a, b in HANT_TERMS: u = u.replace(a, b)
            lines[i] = u
    else:
        lines = load_lines(os.path.join(tr_dir, tag + ".txt"))
    errs = []; entries = {}
    for i, en in enumerate(src):
        t = lines.get(i)
        if t is None or not t.strip(): errs.append("missing %d %r" % (i, en)); continue
        if tag == "fr-FR": t = french(t)
        t = unicodedata.normalize("NFC", t)
        if placeholders(en) != placeholders(t): errs.append("placeholders %d %r -> %r" % (i, en, t))
        entries[en] = t
    if errs: raise SystemExit("\n".join(errs[:40]))
    pack = {"locale": tag, "version": lz.VERSION, "entries": entries, "overrides": OVR[tag],
            "review": {"automated": "pending", "linguistic": "pending", "reviewer": None, "reviewed_on": None}}
    if tag == "zh-Hant": pack["review"]["derived_from"] = "zh-Hans (OpenCC s2twp with term table)"
    return pack

if __name__ == "__main__":
    tr_dir = sys.argv[1]; model = json.load(open(os.path.join(ROOT, "programs/model.json")))
    src = lz.source_strings(model); print(len(src), "source strings")
    for tag in ["fr-FR", "es-ES", "de-DE", "nl-NL", "zh-Hans", "zh-Hant"]:
        p = build(tag, tr_dir, src)
        json.dump(p, open(os.path.join(ROOT, "programs/localization", tag + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(tag, len(p["entries"]), "entries")
