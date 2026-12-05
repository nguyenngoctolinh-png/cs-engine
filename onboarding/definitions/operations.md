# Shared operational foundation (Onboarding and Adopting), 4 Dec 2026

Shadow only. Nothing is sent, published or enabled. Code: `scripts/ops_ledger.py`, `ops_guards.py`, `ops_monitor.py`, `ops_engine.py`, `ops_foundation.py`, `ops_scenarios.py`; regression: `check_operations.py`; thresholds: `programs/ops_guards.json`.

## What exists
- **Ledger** (`out/operational/ledger.jsonl`, git-ignored): append-only, hash-chained, one file for real history and one for synthetic scenarios. The two cannot be mixed. It stores identifiers, codes, counters, hashes and timestamps only.
- **Events**: journey opened (trigger kind, id, key), recommendation recorded (version, evidence, expected behaviour, baseline; a superseding record such as -r2 must name a persisted record), communication planned, rendered (content hash only), decision (Send, Hold, Suppress, Close, with rule, reason and guard result), send intent, confirmed, failed, blocked, reconciled, signal, outcome observed, deadline set, journey closed.
- **Rendered is not sent.** Counters read confirmed sends only. A send is two-phase, so a crash between intent and confirmation shows as an unconfirmed send after restart and is never resent automatically.
- **Guards** (twelve): lifecycle, hold, support case, human reply, recipient and privacy, opt-out and bounce, cross-journey limits, evidence freshness, entitlement and prerequisites, language, recommendation record, production authorization. Only positive evidence passes; missing or stale data is unknown and blocks release.
- **Monitor**: before every follow-up, six checks (action performed, behaviour changed, gap still open, recommendation still relevant, Operating reached, intervention needed). Member Gap separates participation by members the gap needs from extra activity by members already qualified. Activity Gap separates recommendation adoption from Operating. No causality is claimed.
- **Decisions** reuse `adopting_advisor.journey_step` (Adopting) and `journey_transitions.json` through `journey_engine.predicates` (Onboarding). No new transition rules.

## Not decided here
Production sending is not authorized. Adopting closes 28 calendar days after the first confirmed Initial Email, allows at most four proactive emails per journey, keeps monitoring after close and never reopens by itself. English is the only approved language.
Freshness: usage and recommendation evidence 7 days with a valid watermark; subscription, licence and lifecycle 24 hours; everything else revalidated before release.

## Real-data pre-pilot (4 Dec 2026)
`ops_history.py` imports sent mail from the onboarding mailbox once per provider id (HISTORICAL_SEND events, never from previews). `ops_prepilot.py` runs the dry run for both families and writes `out/latest/prepilot_acceptance.json`; the Journey Preview Board shows it. A journey is never production eligible while authorization is absent. Technical conformance is provisional until the Technical Design file is received.
