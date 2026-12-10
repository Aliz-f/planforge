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

Phase 05 is not yet implemented. Its owner-reviewed demo startup should use these real seed files (or an explicitly mounted seed), initialize **only a fresh demo volume** once, set the existing DB path variables to the initialized directory, and never overwrite a populated volume, run generation on every startup, or include credentials/private journals in image layers. A normal empty workspace must remain available. Existing retention policies may remove aged diagnostic records, so verify demo journal retention at release/startup without rewriting recorded timestamps. Final Docker integration and redistribution review remain pending. Generated data are ignored by Git and Docker build context by existing rules; no files are added to the image automatically.

## Verification boundary

Unit tests are offline and cover sample counts, additive validation, review exclusion, credential detection, SQLite backup and invalid seed rejection. Actual generation, installation of a complete real seed, live browser acceptance and Docker lifecycle must be verified by the owner/CI separately. Share only the reviewed `review.zip`.
