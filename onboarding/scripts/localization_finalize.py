#!/usr/bin/env python3
"""Linguistic finalization patch (5 Dec 2026), applied to the six packs after the initial import.
Documented in definitions/localization.md section 'Linguistic review round 1'. Idempotent: every edit sets a value; re-running changes nothing.
Run once from the repo root; the packs are the source of truth afterwards (this file is kept as the audit trail of what was changed and why)."""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(R, "programs", "localization")
def load(t): return json.load(open(os.path.join(D, t + ".json"), encoding="utf-8"))
def save(t, p): json.dump(p, open(os.path.join(D, t + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); open(os.path.join(D, t + ".json"), "a").write("\n")
NB = " "
K_Q = "Is there anything preventing your team from {action}?"; K_QI = "Is there anything preventing you from {action}?"
K_FU3 = "Would your team like to start {capability} now, or would this be more relevant at a later stage?"
K_WHEN = "Whenever you decide, reply to this email and I will gladly help."
K_OPEN = ["Following my first email, here is one action that could help your team move forward.", "Following my last email, here is one action that could help your team move forward.", "Following my last email, here is the action that is still open.", "Following my first email, here is your next action."]
K_UNCLEAR = "If anything is unclear, reply to this email and I will gladly help."
K_CAP = "of {lic} licensed {users} signed in, last 14 days"
K_IND = "You now have access to Katalon. Here are the four milestones and your first action."
K_IND2 = "You do not need to set up the project or add teammates. Your Account Admin looks after that."
K_PROG = "Your team has {done} of {total} actions in place."
K_ROUTE = "Your Katalon route: {c} of 4 milestones done"
K_ALL4 = "All four milestones are done. A weekly look at Trends keeps the value coming."
K_DONE = "✓ DONE"; K_NEXT = "(your next)"; K_MS = "Milestone {n}"
K_AUTH = ["Authors upload a ZIP; an Account Admin connects Git.", "Authors.", "Create manual test cases in True Platform (Authors)"]
K_IMPROVE = "How your work improves:"; K_DOCS = "Docs:"

def lower_gerunds(e, keep):
    """Dutch action phrases that follow a colon or sit inside a sentence start in lower case, as the English gerunds do."""
    for k, v in list(e.items()):
        if k and k[0].islower() and v and v[0].isupper() and "{" not in k and not v.split()[0].rstrip(",") in keep:
            e[k] = v[0].lower() + v[1:]

LABELLED = {"improve", "case", "tip", "role", "gives", "outcome", "prereq"}
KEEP = {"Studio", "Trends", "True", "Katalon", "Release", "Reports", "Account", "Project", "Jira", "Git", "ZIP", "Live", "Local", "Runtime", "Draft", "Published", "TestCloud", "Run", "KRE"}
def labelled_sources():
    """English sentences the page prints after a label and a colon (Good to know:, Who does this:, How your work improves:, For example:, What it can give your team:, You will see:, Before you start:)."""
    m = json.load(open(os.path.join(R, "programs", "model.json"), encoding="utf-8")); out = set()
    def walk(o, k=None):
        if isinstance(o, dict):
            for a, b in o.items(): walk(b, a)
        elif isinstance(o, list):
            for b in o: walk(b, k)
        elif isinstance(o, str) and k in LABELLED: out.add(o)
    walk(m); return out

def lower_after_label(e):
    """French, Spanish and Dutch continue with a lower-case letter after a colon unless the first word is a product or UI name."""
    n = 0
    for k in labelled_sources():
        v = e.get(k)
        if not v or not v[0].isupper(): continue
        w = re.split(r"[\s\-’']", v)[0]
        if w in KEEP or w.isupper(): continue
        e[k] = v[0].lower() + v[1:]; n += 1
    return n

def fr(p):
    e = p["entries"]
    lower_after_label(e)
    # milestone = jalon (project term), step = étape (a step inside a milestone or an instruction)
    for k, v in list(e.items()):
        if "ilestone" in k and k not in (K_ROUTE, K_ALL4, K_MS):
            v = v.replace("Pour franchir l’étape", "Pour atteindre le jalon").replace("terminé l’étape", "atteint le jalon").replace("avancé sur l’étape", "avancé sur le jalon")
            v = v.replace("Voici l’étape {n}, la suivante", "Voici le jalon {n}, le suivant").replace("pour l’étape", "pour le jalon").replace("vers l’étape", "vers le jalon")
            v = v.replace("Étape {n}", "Jalon {n}").replace("quatre étapes", "quatre jalons").replace("Les quatre étapes", "Les quatre jalons")
            e[k] = v
    e[K_ROUTE] = "Votre parcours Katalon" + NB + ": {c}/4 jalons atteints"
    e[K_ALL4] = "Les quatre jalons sont atteints. Un coup d’œil hebdomadaire à Trends maintient la valeur dans la durée."
    e[K_MS] = "Jalon {n}"; e[K_DONE] = "✓ ATTEINT"; e[K_NEXT] = "(votre prochain jalon)"
    e[K_PROG] = "Votre équipe a mis en place {done} des {total} actions."
    e[K_Q] = "Quelque chose freine-t-il votre équipe pour {action}" + NB + "?"; e[K_QI] = "Quelque chose vous freine-t-il pour {action}" + NB + "?"
    e[K_DOCS] = "Pour en savoir plus" + NB + ":"; e[K_IMPROVE] = "Ce que cela change pour votre travail" + NB + ":"
    for k in K_OPEN: e[k] = e[k].replace("Suite à mon", "Pour donner suite à mon")
    e[K_WHEN] = "Dès que vous aurez décidé, répondez simplement à cet e-mail" + NB + ": je vous aiderai avec plaisir."
    e[K_FU3] = e[K_FU3].replace("ou cela serait-il plus pertinent à un stade ultérieur", "ou serait-ce plus pertinent plus tard")
    e["Create manual test cases in True Platform (Authors)"] = "Créer des cas de test manuels dans True Platform (auteurs)"
    p["entries"]["in"] = "dans"

def es(p):
    e = p["entries"]
    lower_after_label(e)
    e[K_IND] = "Ya tiene acceso a Katalon. Estos son los cuatro hitos y su primera acción."
    e[K_IND2] = "No tiene que crear el proyecto ni añadir a compañeros: de eso se encarga su Account Admin."
    e["Best regards,"] = "Un cordial saludo,"
    e[K_DOCS] = "Para saber más:"
    e[K_FU3] = e[K_FU3].replace("sería más oportuno en una etapa posterior", "sería más oportuno más adelante")
    e["Would you like to start {capability} soon, or would a later time suit you better?"] = e["Would you like to start {capability} soon, or would a later time suit you better?"]
    e["Create manual test cases in True Platform (Authors)"] = "Crear casos de prueba manuales en True Platform (autores)"
    p["entries"]["in"] = "en"

def de(p):
    e = p["entries"]
    e[K_Q] = "Gibt es etwas, das Ihr Team beim Schritt „{action}“ aufhält?"; e[K_QI] = "Gibt es etwas, das Sie beim Schritt „{action}“ aufhält?"
    e[K_WHEN] = "Sobald Sie sich entschieden haben, antworten Sie einfach auf diese E-Mail – ich helfe Ihnen gern."
    e[K_OPEN[0]] = "Im Anschluss an meine erste E-Mail möchte ich Ihnen eine Aktion vorschlagen, die Ihrem Team weiterhelfen kann."
    e[K_OPEN[1]] = "Im Anschluss an meine letzte E-Mail möchte ich Ihnen eine Aktion vorschlagen, die Ihrem Team weiterhelfen kann."
    e[K_OPEN[2]] = "Im Anschluss an meine letzte E-Mail finden Sie hier die Aktion, die noch offen ist."
    e[K_OPEN[3]] = "Im Anschluss an meine erste E-Mail finden Sie hier Ihre nächste Aktion."
    e[K_CAP] = "angemeldet in den letzten 14 Tagen · lizenzierte {users}: {lic}"
    e[K_DOCS] = "Mehr dazu:"
    e["Create manual test cases in True Platform (Authors)"] = "Manuelle Testfälle in True Platform erstellen (Autoren)"
    p["entries"]["in"] = "in"

def nl(p):
    e = p["entries"]
    lower_after_label(e)
    e[K_Q] = "Is er iets dat uw team bij de stap “{action}” tegenhoudt?"; e[K_QI] = "Is er iets dat u bij de stap “{action}” tegenhoudt?"
    e["Hi {account} Team,"] = "Beste team {account},"; e["Hi {name},"] = "Beste {name},"
    e[K_UNCLEAR] = "Als er iets onduidelijk is, antwoord dan gerust op deze e-mail. Ik help u graag."
    e[K_WHEN] = "Zodra u een besluit hebt, antwoord dan gerust op deze e-mail. Ik help u graag."
    e[K_DOCS] = "Meer informatie:"
    lower_gerunds(e, {"Katalon", "Studio", "True", "Release", "Live", "Trends", "Reports", "Jira", "Git", "ZIP", "Account", "Local", "Runtime"})
    e["Create manual test cases in True Platform (Authors)"] = "Handmatige testcases maken in True Platform (auteurs)"
    p["entries"]["in"] = "in"

def zh_hans(p):
    e = p["entries"]
    e[K_Q] = "在“{action}”这一步，贵团队是否遇到了什么阻碍？"; e[K_QI] = "在“{action}”这一步，您是否遇到了什么阻碍？"
    e["Authors upload a ZIP; an Account Admin connects Git."] = "测试编写者上传 ZIP；由 Account Admin 连接 Git。"
    e["Authors."] = "测试编写者。"; e["Create manual test cases in True Platform (Authors)"] = "在 True Platform 中创建手动测试用例（测试编写者）"
    p["overrides"]["email.list_and"] = "，并"; p["entries"]["in"] = "在"
    p["overrides"]["email.journey.fu.rest_sep"] = "、"

TW_FIX = [("測試用例", "測試案例"), ("測試編寫者", "測試撰寫者"), ("質量", "品質"), ("稽核", "審核"), ("併發布", "並發布"), ("許可證", "授權"), ("設定計劃", "設定排程"), ("為套件設定計劃", "為套件設定排程"), ("提供幫助", "提供協助"), ("幫助", "協助"), ("錄制", "錄製"), ("回復", "回覆"), ("定製的上手計劃", "量身打造的導入計畫"), ("按計劃", "依排程"), ("計劃", "計畫"), ("套餐", "方案"), ("透過率", "通過率"), ("釋出", "發布"), ("周", "週")]
def zh_hant(p, hans):
    """Regional adaptation, not character conversion: Simplified source -> OpenCC s2twp (Taiwan standard with phrase-level vocabulary) -> domain terms checked by hand.
    HK and Macau usage differs again (for example 電郵, 質素); that variant stays a review dependency."""
    import opencc
    cc = opencc.OpenCC("s2twp"); e = {}
    for k, v in hans["entries"].items():
        t = cc.convert(v)
        for a, b in TW_FIX: t = t.replace(a, b)
        t = t.replace("“", "「").replace("”", "」")
        e[k] = t
    p["entries"] = e
    ov = {k: (cc.convert(v) if isinstance(v, str) else v) for k, v in hans["overrides"].items()}
    ov["email.lang"] = "zh-Hant"; ov.pop("email.in_product", None)
    p["overrides"] = ov

def main():
    for t, f in (("fr-FR", fr), ("es-ES", es), ("de-DE", de), ("nl-NL", nl)):
        p = load(t); f(p); save(t, p)
    h = load("zh-Hans"); zh_hans(h); save("zh-Hans", h)
    t = load("zh-Hant"); zh_hant(t, h); save("zh-Hant", t)
    print("finalization patch applied")
if __name__ == "__main__": main()
