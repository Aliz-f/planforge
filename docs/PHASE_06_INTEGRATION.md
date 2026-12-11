# Phase 06.6 — Final integration audit candidate

Owner requested proceeding to the next step and correcting identified issues. Scope is validated partial integration, **not** full #13 acceptance. Branch feat/p06-evaluation, base main 0f88915f33fc4beebf31154147ac0f698adaf6e9. Repository merge settings verified: merge=true, squash/rebase/auto-delete=false. PR #120 draft; no local working tree available. No direct main push. Prior source 0913606747cf7d26242fd3b2ee55b30bd4b49530 had Python/frontend/advisory success and Docker in progress when checked.

## Scoped findings and corrections

| Finding | Correction / evidence |
|---|---|
| LocalSecurity compared exact lowercase bytes; ASGI header names are not required to be lowercase. Case-variant duplicate security fields could escape a duplicate check in a non-normalizing adapter. No actual Uvicorn bypass asserted. | Normalize names with key.lower() before values/duplicate checks. Test valid mixed-case HTTP fields and ambiguous Host, Origin, CSRF, Content-Type and Sec-Fetch-Site before body admission. Existing real server and four direct boundary regressions retained. |
| Fixed benchmark regression only checked shape/count, not observed score; empty or duplicate case IDs could divide by zero or corrupt the subset denominator. | Reject empty/duplicate case IDs explicitly. Assert measured 15/40, 15/17, MRR and four empty negatives at k=3 and k=5 for unchanged corpus/labels. |
| Curated-only metric assumed each labelled document is in the index. Missing labelled document would be counted as ranking miss rather than corpus inconsistency. | Exact read-only indexed document IDs; refuse missing labelled curated anchors, retain frozen all-case and eligible denominators. No ranking/score/threshold change. |
| Historical null Critic tool-end reason code. | Current BoundTools already assigns invalid_critic_output; explicitly assert the reason on both rejected native review events in existing format-repair fixture. No schema or runtime review change. Historical event remains unchanged. |
| Stale active instructions to execute E02/paired runs and unchecked smoke milestone despite actual evidence. | Reconcile active README, roadmap, local validation and live runbook; preserve dated measurements and mark stop rule. Explicit 180/45/2 baseline for historical E02 command. ADR-082 update and ADR-083 record scope. |

No new provider request, demo regeneration, raw private export, dependency/lock change or new data corpus. No exhaustive vulnerability audit, new local full execution or independently human-scored quality result. New exact CI must pass before standard integration.

## Gate

Four exact candidate workflows required (offline Python, frontend/Chromium, Docker, dependency advisories); no bypass. Confirm unchanged main/head and repo merge settings. Standard merge only, preserve source ref; verify second parent, identical tree, ancestry, exact merged-main CI. Close #3 only once applicable integration verification is complete. #13 remains open (managed live feasibility, fresh automatic scope-fit, independent human and matched Critic evaluation), even if validated partial work is merged. #14/#15 handoff may prepare course report/agent spec and release with explicit limitations; do not misrepresent course grade or full internal issue acceptance. Keep seed local and student reflection human-authored.

Both curated-only and expanded-comparison benchmark paths now share the same exact curated anchor consistency guard. Missing-reference rejection is tested in both modes; original historical results remain unchanged.


## Actual final gate result

All four exact candidate and merged-main CI passed; standard merge, exact second parent, identical tree and retained source verified. #3 completed after main gate, #13 stays open. See [pre-Phase 07 handover](PRE_PHASE_07_HANDOVER.md) for exact links and disposition. Earlier pending statements above describe the candidate stage.
