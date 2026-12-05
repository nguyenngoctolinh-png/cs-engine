# Feature relationship and workflow variant validation register (v2, shadow)

Library 2.0.0, 18 variants, 69 steps. Aggregates and catalog references only.

Steps mapped 65, verification or behaviour steps 3, unmapped 1, blocked by knowledge 8.

Relationships declared 51: documented and verified 5, logical progression only 46, steps with a verified technical prerequisite 7.

| Variant | Step | Primary | Catalog IDs | Relation | Status |
|---|---|---|---|---|---|
| AS01-TM | V1 | CASES | TM-27 | - | mapped to TM-27 |
| AS01-TM | V2 | LIST | TM-09 | PRO (logical) | blocked by knowledge or applicability: TM-09 |
| AS01-TM | V3 | SHARED_CASES | TM-14 | PRO (logical) | mapped to TM-14 |
| AS01-TM | V4 | SUITES | TM-29 | PRO (logical) | mapped to TM-29 |
| AS01-TA | V1 | SUITES | TA-04 | - | mapped to TA-04 |
| AS01-TA | V2 | TAGS | TA-08 | PRO (logical) | mapped to TA-08 |
| AS01-TA | V3 | REUSE_SUITES | - | PRO (logical) | unmapped: no catalog entry for this scope; the step cannot be recommended |
| AS01-TA | V4 | ORCH | TA-06 | PRO (logical) | mapped to TA-06 |
| AS02-TM | V1 | SUITES | TM-29 | - | mapped to TM-29 |
| AS02-TM | V2 | MANUAL_RUN | TM-28 | PRO (logical) | mapped to TM-28 |
| AS02-TM | V3 | SCHED | TM-33 | PRO (logical) | mapped to TM-33 |
| AS02-TM | V4 | TESTPAK | TM-23 | COM (logical) | mapped to TM-23 |
| AS02-TA | V1 | ORCH | TA-06 | - | mapped to TA-06 |
| AS02-TA | V2 | BULK | TA-02 | PRO (logical) | blocked by knowledge or applicability: TA-02 |
| AS02-TA | V3 | LIVE_MONITOR | TA-05 | PRO (logical) | mapped to TA-05 |
| AS02-TA | V4 | DEEP | TA-11 | PRO (verified: TA-05 to TA-11) | mapped to TA-11 |
| AS03-TM | V1 | LIST | TM-09 | - | blocked by knowledge or applicability: TM-09 |
| AS03-TM | V2 | SHARED_CASES | TM-14 | PRO (logical) | mapped to TM-14 |
| AS03-TM | V3 | VERSION_COMPARE | TM-25 | PRO (logical) | mapped to TM-25 |
| AS03-TM | V4 | UPDATE_EXEC | TM-24 | PRE (demoted to PRO) (logical) | mapped to TM-24 |
| AS04-SRR | V1 | - | - | - | verification or behaviour step: no feature |
| AS04-SRR | V2 | DEEP | TA-11, TM-35 | PRO (logical) | mapped to TA-11, TM-35 |
| AS04-SRR | V3 | DEEP | TA-11, TM-35 | PRO (logical) | mapped to TA-11, TM-35 |
| AS04-SRR | V4 | - | - | PRO (logical) | verification or behaviour step: no feature |
| AS04-QTA | V1 | ANALYTICS_TRENDS | TA-05, TM-30 | - | mapped to TA-05, TM-30 |
| AS04-QTA | V2 | TAGS | TA-08, TM-31 | PRO (logical) | mapped to TA-08, TM-31 |
| AS04-QTA | V3 | DEEP | TA-11, TM-35 | PRO (logical) | mapped to TA-11, TM-35 |
| AS04-QTA | V4 | - | - | PRO (logical) | verification or behaviour step: no feature |
| AS04-EV | V1 | LIVE_MONITOR | TA-05, TM-30 | - | mapped to TA-05, TM-30 |
| AS04-EV | V2 | DEEP | TA-11, TM-35 | PRO (verified: TA-05 to TA-11) | mapped to TA-11, TM-35 |
| AS04-EV | V3 | ANALYTICS_TRENDS | TA-05, TM-30 | PRO (logical) | mapped to TA-05, TM-30 |
| AS05 | V1 | DEEP | TA-11, TM-35 | - | mapped to TA-11, TM-35 |
| AS05 | V2 | ANALYTICS_TRENDS | TA-05, TM-30 | PRO (logical) | mapped to TA-05, TM-30 |
| AS05 | V2 | LIVE_TESTING | TC-01, TC-05 | ALT (logical) | mapped to TC-01, TC-05 |
| AS05 | V3 | JIRA_ADO | TA-10, TM-34 | PRO (logical) | mapped to TA-10, TM-34 |
| AS05 | V4 | TRIAGE_AGENTS | TA-13 | CON (verified: TA-10 to TA-13) | mapped to TA-13 |
| AS06 | V1 | REQ_LINKS | TA-09, TM-32 | - | mapped to TA-09, TM-32 |
| AS06 | V2 | TAGS | TA-08, TM-31 | PRO (logical) | mapped to TA-08, TM-31 |
| AS06 | V3 | TRACE | TA-14, TM-38 | PRO (logical) | mapped to TA-14, TM-38 |
| AS06 | V4 | CASES | TM-27 | PRO (logical) | mapped to TM-27 |
| AS07 | V1 | DEEP | TA-11, TM-35 | - | mapped to TA-11, TM-35 |
| AS07 | V2 | TAGS | TA-08, TM-31 | PRO (logical) | mapped to TA-08, TM-31 |
| AS07 | V3 | RELEASE_READINESS | TA-16, TM-39 | PRO (logical) | mapped to TA-16, TM-39 |
| AS07 | V4 | RELEASE_HEALTH_MULTI | TA-01 | PRO (logical) | blocked by knowledge or applicability: TA-01 |
| AS08-PLAN | V1 | ACCOUNT_AI_SETTINGS | TM-16 | - | blocked by knowledge or applicability: TM-16 |
| AS08-PLAN | V2 | AI_PLAN | TA-12, TM-36 | PRE (demoted to PRO) (logical) | mapped to TA-12, TM-36 |
| AS08-PLAN | V3 | SHARED_CASES | TM-14 | COM (logical) | mapped to TM-14 |
| AS08-PLAN | V4 | DEEP | TA-11, TM-35 | PRO (logical) | mapped to TA-11, TM-35 |
| AS08-RUN | V1 | ACCOUNT_AI_SETTINGS | TM-16 | - | blocked by knowledge or applicability: TM-16 |
| AS08-RUN | V2 | RUN_WITH_AI | TM-37, TM-06, TC-02 | PRE (demoted to PRO) (logical) | mapped to TM-37, TM-06, TC-02 |
| AS08-RUN | V3 | TC_BROWSER | TC-02 | CON (verified: TM-06 to TC-02) | mapped to TC-02 |
| AS09 | V1 | ACCOUNT_AI_SETTINGS | TM-16 | - | blocked by knowledge or applicability: TM-16 |
| AS09 | V2 | AGENT_RULES | TM-02, TM-04 | PRO (logical) | blocked by knowledge or applicability: TM-02, TM-04 |
| AS09 | V3 | DISCARD_FEEDBACK | TM-19 | COM (logical) | mapped to TM-19 |
| AS09 | V4 | CONTEXT_SOURCES | TM-03 | PRO (logical) | mapped to TM-03 |
| AS10-BROWSER | V1 | TC_BROWSER | TC-02 | - | mapped to TC-02 |
| AS10-BROWSER | V2 | TC_BROWSER | TC-02 | PRE (demoted to PRO) (logical) | mapped to TC-02 |
| AS10-BROWSER | V3 | CLOUD_EXEC | TA-15 | PRO (logical) | mapped to TA-15 |
| AS10-BROWSER | V4 | DEEP | TA-11, TM-35 | PRO (logical) | mapped to TA-11, TM-35 |
| AS10-PRIVATE | V1 | TUNNEL | TC-03 | - | mapped to TC-03 |
| AS10-PRIVATE | V2 | TUNNEL | TC-03 | PRE (demoted to PRO) (logical) | mapped to TC-03 |
| AS10-PRIVATE | V3 | RUN_WITH_AI | TM-37, TM-06, TC-02 | PRO (verified: TC-03 to TC-02) | mapped to TM-37, TM-06, TC-02 |
| AS10-PRIVATE | V4 | DEEP | TA-11, TM-35 | PRO (logical) | mapped to TA-11, TM-35 |
| AS10-INVESTIGATE | V1 | LIVE_TESTING | TC-01, TC-05 | - | mapped to TC-01, TC-05 |
| AS10-INVESTIGATE | V2 | LIVE_TESTING | TC-01, TC-05 | PRO (logical) | mapped to TC-01, TC-05 |
| AS10-INVESTIGATE | V3 | DEEP | TA-11, TM-35 | PRO (logical) | mapped to TA-11, TM-35 |
| AS10-CAPACITY | V1 | CAPACITY | TC-04 | - | mapped to TC-04 |
| AS10-CAPACITY | V2 | CAPACITY | TC-04 | PRO (logical) | mapped to TC-04 |
| AS10-CAPACITY | V3 | DEEP | TA-11, TM-35 | PRO (logical) | mapped to TA-11, TM-35 |

## Findings

- AS01-TM V2: catalog entry TM-09 is blocked (blocked: Not applicable to the current Adopting program). Handling: hold the dependent step until the entry is completed.
- AS01-TA V3: capability REUSE_SUITES has no catalog entry for scope ta. Handling: hold the dependent step; ask the product team to confirm.
- AS02-TA V2: catalog entry TA-02 is blocked (blocked: Needs additional product knowledge). Handling: hold the dependent step until the entry is completed.
- AS03-TM V1: catalog entry TM-09 is blocked (blocked: Not applicable to the current Adopting program). Handling: hold the dependent step until the entry is completed.
- AS03-TM V4: PRE has no verified source: demoted to logical progression until verified. Handling: never block a customer step on an unverified prerequisite.
- AS07 V4: catalog entry TA-01 is blocked (blocked: Needs additional product knowledge). Handling: hold the dependent step until the entry is completed.
- AS08-PLAN V1: catalog entry TM-16 is blocked (blocked: Needs additional product knowledge). Handling: hold the dependent step until the entry is completed.
- AS08-PLAN V2: PRE has no verified source: demoted to logical progression until verified. Handling: never block a customer step on an unverified prerequisite.
- AS08-RUN V1: catalog entry TM-16 is blocked (blocked: Needs additional product knowledge). Handling: hold the dependent step until the entry is completed.
- AS08-RUN V2: PRE has no verified source: demoted to logical progression until verified. Handling: never block a customer step on an unverified prerequisite.
- AS09 V1: catalog entry TM-16 is blocked (blocked: Needs additional product knowledge). Handling: hold the dependent step until the entry is completed.
- AS09 V2: catalog entry TM-02, TM-04 is blocked (blocked: Needs additional product knowledge). Handling: hold the dependent step until the entry is completed.
- AS10-BROWSER V2: PRE has no verified source: demoted to logical progression until verified. Handling: never block a customer step on an unverified prerequisite.
- AS10-PRIVATE V2: PRE has no verified source: demoted to logical progression until verified. Handling: never block a customer step on an unverified prerequisite.
