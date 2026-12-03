#!/usr/bin/env python3
"""scan_start.json _meta agrees with the data and the live rule (Linh, 3 Dec 2026). The main-signal counts in _meta.sg_counts are recomputed with the sgf() function
of assemble_board_data.py (read from its source, never a copy), the rule note must not say the rule is unchanged, and _meta.case_source_check must exist (the warehouse
case table and the SFDC support scan disagree; Linh decides which is the truth). Exit 1 on any difference. Run from the repo root."""
import ast, collections, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(R, "out", "latest", "scan_start.json"))); m = d["_meta"]; A = d["accounts"]
src = open(os.path.join(R, "scripts", "assemble_board_data.py")).read()
fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "sgf")
ns = {}; exec(compile(ast.Module([fn], []), "sgf", "exec"), ns)
bad = []
cnt = collections.Counter(ns["sgf"](v) for v in A.values())
if dict(cnt) != m.get("sg_counts"): bad.append("_meta.sg_counts %s != recount with sgf() %s" % (m.get("sg_counts"), dict(cnt)))
note = str(m.get("sg_rule_note", "")).lower()
if not note or "same rule" in note or "rule not changed" in note or "linh decides" in note: bad.append("_meta.sg_rule_note is missing or says the rule is unchanged")
if "case_source_check" not in m: bad.append("_meta.case_source_check is missing (warehouse case table vs SFDC support scan)")
print("scan_start _meta: %s" % ("; ".join(bad) if bad else "ok (sg_counts equal a recount with the assembler rule, rule note current, case source check present)"))
sys.exit(1 if bad else 0)
