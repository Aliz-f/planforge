# Real demo samples and portable seed (WEB.5 / Phase 05 handoff)

The owner requested five prepopulated example projects for the final Docker demo. These are **synthetic project descriptions with real native Lehmus execution**, not preview fixtures or fabricated diagnostic evidence. The first example is deliberately empty at revision 0.

| Project | Latest saved revision | Planning feature sequence |
|---|---:|---|
| demo-01-empty | 0 | Empty project |
| demo-02-tasks | 2 | Task creation/listing, search |
| demo-03-library | 3 | Book catalog, search, lending |
| demo-04-inventory | 4 | Inventory, adjustments, alerts, CSV |
| demo-05-support | 5 | Tickets, priority/status, assignment, search, summary |

## Generate and check now

From a clean updated checkout, connect to campus/VPN, configure the official Lehmus key locally, and run:

```bash
uv sync --locked
uv run --locked python -m scripts.generate_demo_samples --approve-demo-saves
```

The explicit flag is batch consent for these fixed examples only. This makes 14 accepted planning runs (at most 28 attempts), 5 native project creates and 14 native MCP saves. The independent Critic is enabled for every planning run, using the existing manager and configured runtime limits. Each revision after the first preserves prior requirements/decisions/architecture and adds one mandatory mapped feature. The script restricts retrieval to the existing bundled database guidance, excluding operator-imported documents. No model-selected paths, credential exposure, manual database inserts, forged receipts, automatic ambiguous-write replay, changes to application defaults, or modifications to existing data. The command stops on any unverified write or invalid result; a settled incomplete plan may receive one explicitly batch-authorized fresh planning attempt. No automatic retry of writes. Live provider quotas and model variability mean completion is not guaranteed.

Each invocation allocates a fresh owner-only directory under `data/demo-samples-*`. It prints the directory and progress. On success it checks all 19 immutable snapshots (including revision 0), exact saved records, linked native evidence, at least one accepted native RAG source, and readback after closing the manager. The script also checks the consistent SQLite backup pair.

- `review.zip` contains summary, exact saved snapshots, and recorded plan artifacts for checking. Inspect for unexpected content before sharing; it excludes SQLite files and full diagnostic journals. On failure it contains available partial evidence.
- `private-journals/` contains local redacted native journal exports; retain privately.
- `seed/` contains the verified database backup pair and checksum manifest, for trusted owner-only offline installation. Do not share or commit this directory. The script prints the exact command to launch the existing compiled frontend using the isolated databases. No browser build or browser acceptance is performed by generation.

The generation is a separate native batch test, not a substitute for explicitly exercising browser consent/save/export/keyboard/navigation and the guided WEB.5 owner acceptance gate.

## Offline use and Docker handoff

For an owner-reviewed complete seed, run:

```bash
uv run --locked python -m scripts.generate_demo_samples --install-seed data/demo-samples-XXXX/seed
```

The installer validates the checksum manifest, copies only the two exact expected database files into a newly allocated isolated directory, checks project/revision counts, immutable snapshot digests and retained linked evidence, and prints the launch command. No provider or API credential required for installation itself. Never install an untrusted seed or copy into an existing live workspace. Existing receipt authority is not restored from historical records.

Current Docker handoff: Phase 05 Docker/Compose and atomic demo bootstrap are implemented and CI/owner startup/reopen verified in PR #119. The supplementary exact full original history readback subsequently passed. Its owner-reviewed demo startup should use these real seed files (or an explicitly mounted seed), initialize **only a fresh demo volume** once, set the existing DB path variables to the initialized directory, and never overwrite a populated volume, run generation on every startup, or include credentials/private journals in image layers. A normal empty workspace must remain available. Existing retention policies may remove aged diagnostic records, so verify demo journal retention at release/startup without rewriting recorded timestamps. Integration evidence is tracked in PR #119/#12; redistribution review remains outstanding. Generated data are ignored by Git and Docker build context by existing rules; no files are added to the image automatically.

## Verification boundary

Unit tests are offline and cover sample counts, additive validation, review exclusion, credential detection, SQLite backup and invalid seed rejection. Actual generation, installation of a complete real seed, live browser acceptance and Docker lifecycle must be verified by the owner/CI separately. Share only the reviewed `review.zip`.


### Context-budget correction and resume

The first owner batch saved revision 1 of demo-02-tasks with actual native Critic and RAG evidence, then failed twice at revision 2: memory_context_too_large. Its projected record alone occupies 8,981 characters, above the 8,000 default shared request/memory limit. Demo-only settings now use the existing supported 32,000-character ceiling, checked before each run; no global default change, truncation or retry of deterministic context errors. Concise planning instructions distinguish planning constraints from product features. A larger revision may still exceed the bound, in which case generation stops safely.

To preserve the original successful run, close any application using that isolated demo directory, then run:

```bash
uv run --locked python -m scripts.generate_demo_samples --approve-demo-saves --resume data/demo-samples-XXXX
```

Use the original directory printed by the failed script, not the ZIP or seed. The new command acquires the old workspace lease, copies both SQLite stores into a new isolated directory, validates the manifest against exact immutable digests and complete known journal identities, rejects any unexplained write or unsettled operation, reconstructs review exports, and continues the missing revisions only. It never writes into the previous stores. The existing model must match. A partially verified save is not resumable by this path. Use the printed launch command (now includes the demo context override). Final CI/live continuation remain pending.


### Provider timeout recovery

Second owner archive: four successfully saved plans (Task Manager revisions 1–2 and Library Catalog revisions 1–2), followed by a settled failed Library revision 3 with provider_attempt_timeout (62.869s, 3 transport attempts, 1 error, no provider retries, no validation callbacks). The exact underlying latency cause is unknown. All seven supplied snapshot digests match. Demo-only minimum timeout budgets now use the existing valid settings: 120 seconds per provider attempt and 420 seconds per full run (larger valid operator settings retained). Global application defaults remain unchanged. The native transport's automatic retry policy is not relaxed; a failed provider attempt may have consumed upstream resources. After checking VPN/provider, the same explicit --resume command permits this one additional class of failed planning record, only when its saved summary, terminal row and actual timeout event agree, the original revision history is unchanged, and the complete journal set has no extra operations. No failed save, authentication, quota, uncertain operation or arbitrary provider error is automatically retried. A repeated timeout stops with a specific resume instruction. Failed planning evidence is retained in the final seed, not erased. New CI and actual owner continuation pending.


### Owner generation result (2026-12-11)

Owner supplied completed review(3).zip: all five projects at 0/2/3/4/5, 14 Critic-approved accepted plans, all 19 snapshot hashes and exact recorded-plan artifacts independently verified, 10 additive transitions, restart/seed copy validation reported passed. 16 planning attempts in final batch, one provider timeout and one incomplete. No raw seed databases reviewed here or committed. Owner browser acceptance now independently passed on dedicated WEB.5 workspace; keep actual portable seed local for redistribution review and offline installation/retention verification in Phase 05. Do not regenerate.

## Phase 05.4 — Verify the existing completed seed

Do **not** run generation again. Stop any application accessing the original backup pair, switch to the feature branch and use the existing locked environment. The strengthened verifier searches completed manifests, not timestamps:

```bash
uv run --locked --offline python -m scripts.verify_demo_seed
````

If multiple completed manifests exist, the command lists them and refuses automatic selection. Use the actual original directory from that list:

```bash
uv run --locked --offline python -m scripts.verify_demo_seed --seed data/demo-samples-XXXX/seed
````

For an additional scan for the locally configured Lehmus key, add `--check-configured-key` (loads existing local Settings, no calls, never prints key). No key/VPN needed for the default verification. The verifier reads source files, checks hashes and SQLite sidecars, makes temporary private copies, checks integrity and exact recorded evidence including 14 Critic approvals and native consent/commits, 19 immutable snapshots and 35 expected journals, then rechecks original file hashes. It prints only local path, aggregate counts, hash identities and retention usage/age, not journal contents. The existing installer alone is not the final stronger verification gate. A pass establishes recorded-evidence consistency, not independent proof of authenticity, full secret detection or permission to redistribute. Raw-byte pattern checks may produce false positives and cannot find every unknown secret; inspect locally rather than editing the source or relaxing checks. Review provider/course data redistribution terms and actual private journal content with the owner, including residual DB bytes. Keep original backup intact and private. Share only inspected safe summary output; no raw SQLite, private journal or credentials. Demo volume initialization and independently reviewed manifest pin are implemented in 05.5. If the verifier fails, retain original data and diagnose privately; never regenerate or rewrite evidence to pass.

## Phase 05.5 — Owner-local Docker demo

Both owner-local verification runs passed (including configured-key scan). The independently recorded manifest hash is pinned in the bootstrap. This is permission to initialize the owner's local copy only, not to redistribute. No model calls are needed for bootstrap or browsing. Keep the original seed private and unchanged. Use Docker Engine 28+ and Compose v2, conventional Linux Docker UID mapping. Stop the normal deployment if it occupies the default port. From repo root on the Phase 05 branch, create a private **copy**, not a chmod of the original:

```bash
umask 077
seed="$PWD/data/demo-samples-e1_h3qv6/seed"
mount_dir="$(mktemp -d "$PWD/data/demo-mount-XXXXXX")"
cp -- "$seed/manifest.json" "$seed/project.sqlite3" "$seed/execution.sqlite3" "$mount_dir/"
chmod 600 "$mount_dir/"*
# Grant only the container's mapped UID read/traverse permission on the copy.
setfacl -m u:10001:rx "$mount_dir"
setfacl -m u:10001:r "$mount_dir/manifest.json" "$mount_dir/project.sqlite3" "$mount_dir/execution.sqlite3"
export PLANFORGE_DEMO_SEED="$mount_dir"
LEHMUS_API_KEY= bash start.sh --demo
````

If ACL support is missing or rootless/userns remapping changes the host UID, stop and resolve the mapped UID/access privately; do not make the seed world-readable or run privileged. The bind mount is read-only and the dedicated demo_data volume owns mutable copies. Access http://127.0.0.1:8501; check five projects/revisions 0/2/3/4/5, historical journals and no historical save authority. To stop or recreate, use the same project/overlay and keep PLANFORGE_DEMO_SEED pointing at the copy:

```bash
docker compose -p planforge-demo -f compose.yml -f compose.demo.yml stop
LEHMUS_API_KEY= docker compose -p planforge-demo -f compose.yml -f compose.demo.yml up -d --force-recreate --wait
````

Never use down --volumes for normal operation. Existing valid initialization is not overwritten or compared byte-for-byte against original seed after new writes. A partial staging directory or mismatched/missing marker/pair blocks startup; retain the volume for manual diagnosis and use a separate new demo project if necessary, never delete unknown data automatically. The demo overlay uses no automatic restart to avoid loops on initialization errors, and keeps normal empty workspace separate. The original seed remains the backup; 365-day/250-run/1024 MiB/32 MiB retention can still prune diagnostic history. No redistribution clearance claimed. Exact CI and actual owner positive Docker startup/recreation passed; supplementary full readback subsequently passed.

### Owner startup correction

If startup fails with PermissionError reading /app/planforge/journal_capture.py, update the feature branch to the image-mode correction and rebuild with `docker compose -p planforge-demo -f compose.yml -f compose.demo.yml build --no-cache`, then repeat the same no-key `up -d --force-recreate --wait` using the existing seed mount and volume. Do not delete the volume or change original seed permissions. The image now normalizes immutable source modes independently of the host checkout; the private seed and runtime data keep their existing controls.

### Owner-local Docker acceptance evidence

At b2bb719 all four exact CI workflows passed; owner reported successful initialized startup and five visible projects, then stopped/recreated and reported existing workspace plus application startup complete. Supplementary full readback was deferred at this historical checkpoint; later passed (see final reconciliation below). No new inference is needed. Verify through loopback only; do not broaden Host security or share raw journal exports. See PHASE_05.md.

The host launcher (`bash start.sh --demo`) waits for health and prints the actual loopback browser URL directly to the terminal; no docker logs command is needed. It keeps the same planforge-demo project and volume. Keep the existing PLANFORGE_DEMO_SEED mount configuration. Set LEHMUS_API_KEY= for no-key acceptance; otherwise existing shell/.env provider configuration remains in effect. The launcher never removes or resets a workspace.

### Final read-only Docker history acceptance

Keep the original seed separate. With the verified mount still configured and the demo idle, start without a provider key (no generation), then compare the running workspace to the original backup via GET-only loopback HTTP:

```bash
LEHMUS_API_KEY= bash start.sh --demo
uv run --locked --offline python -m scripts.verify_demo_readback --seed data/demo-samples-e1_h3qv6/seed
````

For a different configured port, append --port PORT; for a different local original path, supply that exact directory instead. This acceptance expects the original untouched five-project demo, not a workspace where new plans or projects were already saved or history purged. It checks full equality of all 19 original snapshots and all 35 journal exports, the exact identity sets and absence of live save authority, checks source hashes before/after, prints counts only. No POST, model call, seed modification or new DB import. If it fails, do not reset anything; preserve the workspace and investigate privately. Share only the safe summary. To retain the mount across shell sessions, add PLANFORGE_DEMO_SEED=/absolute/path/to/private/copy to local .env, not the tracked example. Re-enable live provider configuration later with bash start.sh --demo --no-build. Human redistribution review remains separate.


## Phase 05 final reconciliation / Phase 06 baseline (2026-12-11)

Phase 05 is complete: PR #119 merged at `0f88915f33fc4beebf31154147ac0f698adaf6e9`, source `5b3ca9f438b747643faf015750299d0695f055c0` retained, identical tree, exact PR and main CI passed, #12 closed completed. On 2026-12-11 the owner reported successful supplementary GET-only readback: 5 projects, 19 immutable snapshots, 35 journals, no historical save authority, zero provider calls, source unchanged, matching manifest pin. [PR evidence](https://github.com/Aliz-f/planforge/pull/119#issuecomment-7614220578), [issue evidence](https://github.com/Aliz-f/planforge/issues/12#issuecomment-7614221483). Earlier deferred statements are historical. No redistribution clearance.

See [PHASE_06.md](PHASE_06.md) for current evaluation gates. No new provider execution or raw private data access.
