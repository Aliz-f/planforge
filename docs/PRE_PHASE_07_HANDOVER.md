# Phase 06 completion and Phase 07 entry handover — 2026-12-11

## Verified software baseline

PR #120 standard merge [0ea39a97](https://github.com/Aliz-f/planforge/commit/0ea39a97c781f31d83ec6be7fc42c7e6c3357d07), first parent 0f88915f33fc4beebf31154147ac0f698adaf6e9, second parent 8f5a09d91013b137291bf36a84fd02a436a5d435, identical tree ad9f68deb0c2d5559380b184e249c85df5fabc63. Source feat/p06-evaluation retained at exact tip and ancestry verified. All four exact PR and merged-main workflows completed successfully:

| Workflow | PR | Main |
|---|---|---|
| Python offline | [48758422381](https://github.com/Aliz-f/planforge/actions/runs/48758422381) | [48759079387](https://github.com/Aliz-f/planforge/actions/runs/48759079387) |
| Frontend/Chromium | [48758422296](https://github.com/Aliz-f/planforge/actions/runs/48758422296) | [48759079464](https://github.com/Aliz-f/planforge/actions/runs/48759079464) |
| Docker integration | [48758422379](https://github.com/Aliz-f/planforge/actions/runs/48758422379) | [48759079522](https://github.com/Aliz-f/planforge/actions/runs/48759079522) |
| Dependency advisory audit | [48758422431](https://github.com/Aliz-f/planforge/actions/runs/48758422431) | [48759079406](https://github.com/Aliz-f/planforge/actions/runs/48759079406) |

Actual Python CI: 533/533 tests, 76.973s PR / 78.892s main. Frontend PR 67/67 and compiled Chromium passed. Docker native SDK/MCP/RAG/Critic/save and lifecycle fixtures are synthetic gateway functional tests, not current live model-quality evidence. Curated benchmark reproduced at k=3 and k=5 on both exact SHAs. #3 normal provider smoke closed completed after main gate; #13 remains open with original acceptance criteria preserved. No new local clone/full suite or real inference in this handover.

## Readiness disposition

- Phases 00–05 functionally accepted; Phase 06 software corrective audit and partial evaluation integrated/verified. No new feature expansion, dependency upgrade, provider override, retry, sample generation or private data access.
- Owner requests completing preparations before Phase 07. Proceed with report and submission preparation on this verified partial baseline; remaining evaluation criteria are explicitly deferred/open, not satisfied or waived. ADR-083 governs.
- Fresh managed E01/E02: 0/4 accepted, four provider-attempt timeouts (three baseline attempts, one separate diagnostic). Standalone smoke success is distinct. Root cause not established; no repeated live execution now.
- #13 outstanding: difficult-scope semantic outcome, fresh automatic capacity-only scope optimization, independent human reference assessment, matched Critic comparison (0/3 completed pairs), claim entailment and historical revision fidelity review. Missing labels/metrics remain N/A, not zero. Do not reopen accepted core milestones solely because provider availability changed.
- C05 no assignment reuse must be confirmed by authors; C07 final documents/package and C09 human reflection remain Phase 07 work. No claim course grade, public hosting readiness, comprehensive security audit or enterprise SLA.

## Phase 07 evidence index (preparation only)

| Report topic | Authoritative source |
|---|---|
| Scope, course and functional requirements | [SPECIFICATION.md](SPECIFICATION.md), [PHASE_06_METRICS.md](PHASE_06_METRICS.md) |
| Architecture and execution pattern | [ARCHITECTURE.md](ARCHITECTURE.md), [CONTRACTS.md](CONTRACTS.md), actual planforge/agents.py, prompts and runtime at pinned baseline |
| Native tool and agent evidence | [VERIFICATION.md](VERIFICATION.md), [PHASE_01_7.md](PHASE_01_7.md), [PHASE_02.md](PHASE_02.md), [PHASE_03.md](PHASE_03.md) |
| UI / persistence / deployment | [WEB5_ACCEPTANCE.md](WEB5_ACCEPTANCE.md), [PHASE_05.md](PHASE_05.md), [DEMO_SAMPLES.md](DEMO_SAMPLES.md) |
| Evaluation design and actual results | [EVALUATION_CASES.md](EVALUATION_CASES.md), [PHASE_06_SECURITY.md](PHASE_06_SECURITY.md), [PHASE_06_SEMANTIC.md](PHASE_06_SEMANTIC.md), [PHASE_06_HISTORICAL.md](PHASE_06_HISTORICAL.md), [PHASE_06_METRICS.md](PHASE_06_METRICS.md) |
| Safety and limitations | [PHASE_06_INTEGRATION.md](PHASE_06_INTEGRATION.md), [CONFIGURATION.md](CONFIGURATION.md), [DECISIONS.md](DECISIONS.md) |
| AI-assisted work | [AI_USAGE.md](AI_USAGE.md); students review declaration and write reflection independently |

Actual agent inventory from pinned planforge/agents.py and project_read.py (for later template, not the finished PPTX):

| Agent runtime name | Role | Model-visible tools |
|---|---|---|
| RequirementsEngineer | Supervisor; extracts requirements, delegates, decides clarification/revision/finish | consult_architect, consult_planner, get_run_status; optional consult_critic; selected-project list_projects and get_project |
| SoftwareArchitect | Architecture and alternatives, attributed retrieval | check_architecture_coverage, search_knowledge |
| ProjectPlanner | Task graph, hours, acceptance criteria, deterministic validation | check_candidate, analyze_task_schedule |
| PlanCritic | Opt-in independent semantic review of exact validated candidate | None; invoked via consult_critic |

Three default agents/seven registered native tools; four/eight with Critic. Selected-project mode adds two read-only Supervisor tools (nine/ten). MCP server also exposes create_project and save_project_plan solely to trusted host operations under scoped authorization, not model write tools. Shared Microsoft Agent Framework 1.26.0, Python 3.12; provisional Lehmus Chat Completions default jwwqblcgkizlhxjjbkcp. pyproject.toml and uv.lock are authoritative Python dependency sources; frontend package.json/package-lock.json separate. Do not call agent planning a source-code generation/deployment system.

## Report-ready quantitative evidence

- Curated 15 docs/45 chunks; fixed 40 queries, 15/40 anchor hits (37.5%), 15/17 eligible (88.24%), MRR .3625/.852941 at k=3/5; four negative probes empty. Historical expanded 748 docs/11942 chunks, 36/40 Hit@5 (90%), MRR .750833; not rerun and not bundled in image.
- Historical native revise/re-review 27→29h, two security findings addressed, intervening rejected review, exact approval; residual concerns. Do not compute human recall from Critic's own labels.
- Historical final demo batch 14/16 accepted (87.5%), one incomplete and one timeout; 5 projects, 19 immutable snapshots, 10 additive transitions, 35 journals, owner readback verified. Selected historical cohort, not current provider reliability or independently scored quality.
- Current 0/4 managed attempts, separate standalone smoke 3 passing replacement models, no matched Critic scores. Keep cohorts and configurations distinct. See exact documents for latency/usage and omissions.

## Phase 07 entry checklist (not yet executed)

1. Obtain the actual course report DOCX and agent-specification PPTX templates and verify current official submission requirements/deadline. The templates have not been opened or filled in this handover.
2. Use the actual evidence index and pinned source, not invented examples or unreviewed private records. Preserve actual AI usage; student reflection is written without AI. Confirm C05 with authors.
3. Build the report and agent table under #14; owner reviews any screenshots, extracts and usage statements. No raw journal/DB or key disclosure.
4. Under #15 perform clean locked installation/release checks; decide sample redistribution after explicit privacy/licensing review, never package the unreviewed private seed or imported corpus. Include source/allowed repository access, required files and reviewed samples only. Keep private repository private until authorized otherwise.
5. Scan the actual final archive for private data/secrets, validate actual contents and run instructions; no submission or release claimed here.

#14 may begin from this verified baseline with #13 explicitly remaining open. #15 follows #14. No report, PPTX, release archive, public repo change or course submission produced in pre-Phase07 handover.
