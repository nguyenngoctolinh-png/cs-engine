# Language and cultural localization (Linh, 4 Dec 2026)

This is the reusable language layer of the onboarding communication framework. It changes wording only. Email strategy, content selection, milestone definitions, journey rules, counters and limits stay exactly as in `onboarding/spec/onboarding_communication_spec.md` and `definitions/journey.md`. Nothing here sends, publishes, enables automation or widens data access.

Files: `programs/localization/locales.json` (registry and selection policy), `programs/localization/<tag>.json` (one pack per language), `programs/localization/glossary.json` (controlled terms), `scripts/localization.py` (selection and wording overlay), `scripts/check_localization.py` (automated checks). Board: `out/latest/journey_board.html` has a language selector.

## 1. Language Selection Rules

Supported languages (BCP 47): `en` (default and fallback), `fr-FR`, `es-ES` (European Spanish), `de-DE`, `nl-NL`, `zh-Hans` (Simplified Chinese), `zh-Hant` (Traditional Chinese).

Priority, first usable evidence wins; an unverified value is never used:

1. Explicit customer language preference (newest wins for one person).
2. Established language of earlier customer communication.
3. Verified account or contact locale.
4. Country or region: supporting evidence only. It is recorded in the audit text and never selects a language.
5. English, with a stored fallback reason.

Never assumed from country, nationality, customer name or email domain.

Account-level emails use the language verified for all intended recipients. Different languages, or one unverified recipient, give English with reason `recipients_languages_differ_or_incomplete`. Conflicting explicit preferences at account level give English with `conflicting_explicit_preferences`. Individual emails use that person's own verified preference.

Variants and scripts:

| Evidence | Result |
|---|---|
| `fr-BE`, `fr-CH`, `fr-LU`, `fr-CA` | `fr-FR`, variant noted in the audit record |
| `de-AT`, `de-CH`, `de-LI` | `de-DE`; `de-CH` and `de-LI` use "ss" for "ß" (orthography rule) |
| `nl-BE` | `nl-NL`, variant noted |
| `es-ES`, or bare `es` with supporting country ES | `es-ES` |
| `es-MX`, `es-AR` and other regions | English, `unsupported_variant`; European Spanish is never assumed |
| `zh-CN`, `zh-SG`, `zh-MY`, `zh-Hans` | `zh-Hans` |
| `zh-TW`, `zh-Hant` (Taiwan wording) | `zh-Hant` (Taiwan) |
| `zh-HK`, `zh-MO`, `zh-Hant-HK`, `zh-Hant-MO` | English fallback, reason `zh_hant_hk_mo_not_validated` |
| bare `zh` | English, `chinese_script_not_verified`; the country never settles the script |
| any other language | English, `unsupported_language` |

Belgium, Switzerland, Luxembourg, Singapore, Hong Kong, Macau and Canada are listed as multilingual: a country alone never selects a language there.

Continuity: the journey context stores `locale`, `rank`, `rule`, `source`, `evidence`, `variant_note`, `fallback_reason`, `supporting_country`, `localization_version` and the history of earlier locales. The language stays the same across the initial email and every follow-up unless newer verified evidence outranks it (a newer explicit preference; established language over a lower rank). A language change only updates the stored locale: it does not restart the journey, reset a counter or add an email (tested).

## 2. Country and Locale Mapping

Inspection of the data this project already has access to (4 Dec 2026): Salesforce `Contact` and `Account` carry no language or locale field. Country exists as `Contact.Country__c`, `MailingCountry`, `OtherCountry`, `Account.BillingCountry`, `HQ_Country__c`, `Country_ZI__c`, `Country_ZI_v2__c`, `Enrich_Country__c`, `Parent_Country__c` and the super-region fields. The repository's account data has no language or country field. The Internal Portal was not queried: no new access was added. Consequence: until a verified language source exists, every real account falls back to English, and country appears only as supporting evidence. The country table in `locales.json` (ISO code, Salesforce country name to ISO, multilingual list) exists so that this evidence can be shown and so that a verified locale can be checked against it; it never selects a language.

## 3. Cultural Communication Guidelines

Common to every language: professional B2B tone; plain natural sentences, never word-for-word translation; polite requests and open discovery questions; incomplete actions are described as observed or as not yet in place, never as a failure; the adoption question gives a real choice (now or later) and carries no pressure; no stereotypes, no exaggerated promises, no misleading claims; silence is never read as rejection; closing always offers help by reply.

| Language | Address and register | Greeting and closing | Notes for the reviewer |
|---|---|---|---|
| English | "you", "your team"; courteous, direct | Hi {name}, / Best regards, | Source language of every business rule |
| fr-FR | Always "vous"; indirect polite questions ("souhaitez-vous") | Bonjour / Bien cordialement, | No-break space before `? ! : ;`; milestone is "jalon", a step inside a milestone is "étape"; licence is "licence" (never "licencié", which means dismissed); FU1 question "Quelque chose freine-t-il votre équipe pour…" avoids elision |
| es-ES | Teams: "su equipo", "ustedes"; individuals: "usted"; never "vosotros" in B2B | Hola, equipo de X: / Un cordial saludo, | Inverted `¿ ¡`; "hito"; "vídeo"; Spain spelling and vocabulary; individual emails use singular "usted" throughout; no call offer |
| de-DE | "Sie" always; polite and factual | Guten Tag / Freundliche Grüße | Product names inside compounds are hyphenated ("True-Platform-Projekt"); capabilities are noun phrases ("das Teilen und Prüfen…"); the FU1 question quotes the action: "Gibt es etwas, das Ihr Team beim Schritt „…“ aufhält?" |
| nl-NL | "u" in B2B; practical and understated | Beste team X, / Met vriendelijke groet, | Compounds written together ("testsuite"); "mijlpaal"; FU1 question quotes the action in lower case: "bij de stap “…” tegenhoudt" |
| zh-Hans | "您", "贵团队"; courteous, soft questions ("是否…") | 您好： / 此致 | Full-width punctuation, no space after a full-width colon or stop; quotation marks “ ”; mainland terms (用户, 项目, 测试用例, 许可证, 视频); the FU1 question is "在“…”这一步，贵团队是否遇到了什么阻碍？" |
| zh-Hant | "您", "貴團隊"; same register as zh-Hans | 您好： / 此致 | Taiwan-oriented written standard (使用者, 專案, 測試案例, 影片, 軟體); Taiwan only. Hong Kong and Macau are not validated and fall back to English |

Communication intent per email type is preserved in every language. Initial: personalized roadmap and actionable guidance. FU1 asks about the action (barrier discovery and enablement). FU2 asks about the customer outcome (value and expectation). FU3 asks about the capability (adoption intent, never for an isolated setup action, never for individuals). Individual journeys keep initial, FU1, FU2. The three follow-up questions use three different structures in every language; the automated check confirms each question appears only in its own email. Observed-incomplete wording ("not yet in place", "still open") stays distinct from a confirmed barrier, which only the customer can state.

## 4. Multilingual Terminology Glossary

Product names and UI labels are never translated: Katalon, Katalon Studio, Katalon True Platform, True Platform, Studio, Runtime Engine, Local Agent, TestCloud, TestCloud Tunnel, StudioAssist, Katalon AI, Jira, Git, Azure Repos, ZIP, Excel, Live Testing, Account Admin, and the labels Reports, Trends, Release health, Live monitor, Run now, Draft, Published, Project > Settings > Katalon TestOps. Technical terms are explained in the customer's language in the sentence and the English label stays so the customer can find it in the product.

| Concept | fr-FR | es-ES | de-DE | nl-NL | zh-Hans | zh-Hant |
|---|---|---|---|---|---|---|
| milestone | jalon | hito | Meilenstein | mijlpaal | 里程碑 | 里程碑 |
| test case | cas de test | caso de prueba | Testfall | testcase | 测试用例 | 測試案例 |
| test suite | suite de tests | suite de pruebas | Testsuite | testsuite | 测试套件 | 測試套件 |
| licence | licence | licencia | Lizenz | licentie | 许可证 | 許可證 |
| result | résultat | resultado | Ergebnis | resultaat | 结果 / 成果 | 結果 / 成果 |
| project | projet | proyecto | Projekt | project | 项目 | 專案 |
| user | utilisateur | usuario | Nutzer | gebruiker | 用户 | 使用者 |
| video | vidéo | vídeo | Video | video | 视频 | 影片 |

`glossary.json` also lists forbidden variants (for example "milestone" left untranslated) and pressure terms per language; `check_localization.py` enforces both against the English source text.

Linked resources: videos exist only in English. Every video link in a localized email carries a note in the customer's language ("vidéo en anglais", "vídeo en inglés", "Video auf Englisch", "video in het Engels", "视频为英文", "影片為英文"); the Katalon documentation link says "(en anglais)" and so on. No localized documentation or video URL is invented.

## 5. Localization implementation

Order of work for every email: (1) resolve the business content from the English model and the journey engine, (2) apply the language layer, (3) render. The English model stays the only source of business meaning. Each pack maps an English source string (531 strings: every customer-facing text, including subjects, tiles, windows, milestone cards, steps, outcomes, examples, discovery questions, calls to action, closing and signature) to its wording, keeps `{placeholders}` identical, and carries a few overrides (document language, list joiners, video-language note). Templates match with placeholders, so numbers, evidence, links, entitlements and milestone states are inserted by the existing code and never retyped.

No unvalidated runtime translation exists in any path. The production gate `effective_locale(record, "production")` returns English with fallback reason `linguistic_review_pending` until the pack's `review.linguistic` is `approved`; preview mode shows the selected language. Selected locale, evidence source, fallback reason, localization version and review status are auditable on every journey event.

`zh-Hant` was derived from `zh-Hans` at authoring time (OpenCC `s2twp` plus a term table, recorded in its review block) and then checked as Traditional text. It has the same pending linguistic review as the others and, because it was derived, deserves a full read.

Updating wording: edit the pack directly (English key, new wording, same placeholders), run `build_journey_board.py` and `check_localization.py`. `localization_import.py` was the one-time initial import.

## 6. Journey Preview Board

`journey_board.html` has a language selector above the scenarios. The same scenario, with identical decisions, counters and numbers, can be reviewed in all seven languages, for both programs, all four milestones and the synthetic individual journeys (scenarios S1 to S17 in every language). The selected language, its automated validation status, its linguistic review status and the production fallback are shown. A Localization validation card lists every check group and the language selection and language change cases.

## 7. Validation (automated only)

`check_localization.py` runs 183 checks and is part of `run_checks.py` through the board build: pack coverage and placeholders, NFC and control characters, product names and UI labels verbatim, approved terms and forbidden variants, pressure terms, correct Chinese writing system for packs and rendered emails, no English sentences left in any rendered email, identical numbers and measurement windows, identical links, identical milestone row counts, video-language notes, language-appropriate length (words for Latin scripts, characters and words for Chinese, never English word counts), no horizontal overflow at 375 px and 1100 px, follow-up levels distinct, no FU3 for individuals, decision parity across languages (same events, counters and rules), 36 language selection cases (multilingual countries, unknown, conflicting, unsupported, script and variant cases, country never selecting) and 6 language change cases (including that a mid-journey change adds no email and resets nothing), the production gate and the audit fields.

These checks cannot establish grammar quality, naturalness, cultural fit or terminology accuracy at native level. Qualified linguistic review is a separate step and is pending for all six languages. Until a reviewer approves a pack (`review.linguistic` set to `approved` with reviewer and date), production sending stays English. Items to give the reviewers first: the German and Dutch FU1 colon question form, French "étape" versus "jalon", Spanish "ustedes" register, and the closing phrases.

## 8. Verified dependencies and open points

- No language or locale field exists in Salesforce Contact or Account, and none in the repository data. A verified language source (customer statement, thread language, contact locale) must exist before any real account is sent in a non-English language. Until then real journeys use English.
- Reply and thread language detection is not built; the "established language" rank needs that signal.
- Qualified linguistic review of all six packs.
- Videos and most documentation exist only in English.
- Journey rules, limits and production restrictions are unchanged.

## 9. Linguistic review round 1 (AI-assisted, 5 Dec 2026)

Scope: the complete rendered emails (not strings) of the 17 preview journeys in all six languages, with the focus on S7 (individual), S10 to S13 (True Automation, milestones 1 to 4) and S14 to S17 (True Manual, milestones 1 to 4): the initial or milestone email, FU1, FU2 and FU3. 254 distinct customer-facing lines per language were read against the English line. This is an AI-assisted review. It is not a native-level review and does not replace section 7 or the qualified review in section 10.

What the review found and what changed (all in the packs, the glossary and the render layer; no business rule, milestone, content selection or counter changed):

- English leak in every language: the template added "· in Katalon Studio" to action rows. The word now comes from the model key `email.journey.in_product` and is translated.
- French: milestone is now "jalon" and the count reads "0/4 jalons atteints"; "étape" stays for steps. The FU1 question was rewritten. "Docs" label is "Pour en savoir plus".
- Spanish: the individual emails used plural forms ("Ya tienen acceso"); they now use singular "usted". Closing is "Un cordial saludo,". The Spain formal plural "ustedes" is kept for team emails.
- German: the FU1 question uses a quoted action instead of a colon; the tile caption, follow-up opening and closing phrases were smoothed.
- Dutch: the FU1 question uses a quoted action; greeting "Beste team X," replaces the dated "Goedendag"; action phrases are lower case inside sentences; the "unclear" and "whenever you decide" closings are complete sentences.
- Chinese: no space after full-width punctuation; the list joiner is "，并" and the list of upcoming actions uses "、"; the FU1 question no longer reads as a reason for failure; the English role word "Authors" is translated.
- Traditional Chinese: not a character conversion any more. The pack is derived from Simplified through OpenCC s2twp (Taiwan vocabulary and phrases) and then corrected by hand for the product domain (質量→品質, 許可證→授權, 稽核→審核, 釋出→發布, 計劃→計畫/排程, 回復→回覆, 錄制→錄製, 周→週, 「」 quotes). The regional basis is Taiwan. Hong Kong and Macau use other words (for example 電郵, 質素), so the pack is not used for those regions. They need their own localization and review.
- Objectives preserved: FU1 asks what stops the team at the open action (observed-incomplete stays neutral, no cause is implied), FU2 asks whether the value described matches what the team hopes to achieve, FU3 asks whether the capability is wanted now or later. The individual journey still ends at FU2, which keeps both the value question and the personal adoption question. No wording blames, pressures or asks for a commitment; every question has the "later" way out.

Language selection evidence: the 161 Internal Portal member exports already stored in the repository (`data/members/raw/portal_exports_b2`) all have the same columns (USER ID, NAME, EMAIL, ROLE, ORGANIZATION, PROJECT, JOIN DATE, REMOVE DATE, STATUS, licence and last-use fields). None holds a language or locale. No new portal session, impersonation or export was made, so data access did not expand. Real accounts therefore stay on the English fallback.

## 10. Readiness by language (production eligibility)

| Language | Automated checks | AI-assisted review | Qualified human review | Production sending |
|---|---|---|---|---|
| French | passed | round 1 done | pending | English only |
| European Spanish | passed | round 1 done | pending | English only |
| German | passed | round 1 done | pending | English only |
| Dutch | passed | round 1 done | pending | English only |
| Simplified Chinese | passed | round 1 done | pending | English only |
| Traditional Chinese | passed | round 1 done (Taiwan basis) | pending (Taiwan only) | English only |

A language becomes eligible for production only when its pack `review.linguistic` is set to "approved" by a qualified reviewer, and a verified language source exists for the account. Each pack carries `review.reviewer_notes`: the points a reviewer should confirm first. The Journey Preview Board shows the same table.

## 11. Phase closure: Implementation Complete — Production Localization Pending (5 Dec 2026)

**Authors.** Not an official Katalon UI label. The administration docs (docs.katalon.com, about-administration, checked 5 Dec 2026) list Project Admin, Test Lead, Tester and Member, plus Account Admin at account level. "Authors" only describes who creates test cases. Localized emails explain it in words (fr auteurs, es autores, de Autoren, nl auteurs, zh-Hans 测试编写者, zh-Hant 測試撰寫者). Official role names stay in English.

**Four separate statuses per language.** Implementation: complete. Automated validation: passed (190 checks). AI-assisted review: round 1 done. Qualified linguistic review: pending. Each pack records them in separate `review` fields, and a check enforces it.

**Taiwan versus Hong Kong and Macau.** The zh-Hant pack is Taiwan wording only. `zh-HK`, `zh-MO` and Hant with an HK or MO region select English with reason `zh_hant_hk_mo_not_validated`. It is not treated as validated for those regions.

**Corrections applied.** Lowercase after label colons in French, Spanish and Dutch (product and UI words and acronyms kept); capitalization, punctuation and grammar fixes from round 1.

**Fallback and continuity.** English is used when the language preference is missing or the locale has not passed qualified review. The language stays fixed through the journey unless a verified preference changes it, and a change never resets communication counters.

**Production dependencies (not open design decisions).**
1. Qualified linguistic review of each language.
2. A verified customer language preference from an authorized source.
3. Separate Hong Kong and Macau localization and review.
