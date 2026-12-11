# Projects, execution history and recovery

## 1. Two separate stores

| Store | Default path (native) | Purpose |
|---|---|---|
| Project repository | data/planforge.sqlite3 | Accepted immutable project revisions |
| Execution journal | data/execution.sqlite3 | Observable diagnostic runs, messages, events, artifacts and usage |

Both paths are validated and restricted to data/. Docker uses its own named volume. Do not copy a live SQLite database without a safe consistent backup procedure; stop the owner and preserve relevant sidecars. Keep the stable manager lease; do not delete it to force another writer.

We separate the stores because an operator may purge diagnostic records without erasing accepted plans. Diagnostic evidence can be bounded, omitted or pruned, while a saved revision remains an authoritative historical planning snapshot.

## 2. Project lifecycle

~~~mermaid
sequenceDiagram
    participant H as Human
    participant W as Workspace
    participant A as Native agents
    participant M as Scoped MCP
    participant D as SQLite projects
    H->>W: Create project
    W->>M: Exact trusted create grant
    M->>D: Store revision 0
    H->>W: Generate for selected project
    W->>A: Start bounded run
    A->>M: Read current project
    M->>D: Read exact latest snapshot
    A-->>W: Validated accepted candidate
    W-->>H: Review result
    H->>W: Explicit save consent
    W->>M: Exact authorized candidate + expected revision
    M->>D: Transactional new immutable revision
    M-->>W: Actual commit / conflict / uncertainty
~~~

The model-visible MCP tools are list_projects and get_project, exposed only for selected-project use. They receive scoped data, not a general database connection. create_project and save_project_plan are host-authorized server operations. Tool arguments cannot grant write authority. The provider key is excluded from the MCP child environment.

A saved revision includes requirements, assumptions, architecture, tasks, decisions, deferrals and accepted run/source linkage. Continuation protects prior requirement records and decisions, architecture pattern and stack entries. A new task estimate or criterion still needs human review. Immutable storage establishes recorded identity, not semantic quality.

## 3. Journal

Detailed mode captures observable messages, agent invocations, tool activity, validation, artifacts and reported provider usage after ingestion redaction. Metadata mode omits payloads. Fixed per-event and run bounds and operator retention settings prevent unbounded storage. Usage may be absent from some provider responses; aggregate totals remain null when coverage is incomplete. Nested agent spans overlap, so their times are not additive wall time.

Read history offline through CLI or the browser. Journal capture status is distinct from plan status; a complete journal can describe a failed plan. Replay shows stored events and never reruns agents. A terminal diagnostic artifact or saved snapshot does not confer live save permission.

## 4. Failure, cancellation and restart

One active operation and bounded queue under a stable POSIX lease prevent competing managers. Provider failures produce classified errors, not fabricated plans. Cancellation is cooperative. Restart records interrupted operations rather than resuming a native call. A retry is a fresh bounded linked run where allowed, not duplicate tool execution. An ambiguous write must be reconciled by reading current project and exact next snapshot/operation evidence; never assume a lost response means no commit. Do not blindly retry.

<a name="5-private-sample-data"></a>

## 5. Sample data

The repository includes the exact compressed sample archive and checksum in data/; extracted or mutable databases are never tracked. Existing owner-local reviewed seed contains five projects, 19 immutable snapshots and 35 journals, verified by read-only checks. The original seed is available in the public sample release; comprehensive redistribution clearance has not been established. The five are Empty project (revision 0), Task manager (latest revision 2), Library catalog (3), Inventory tracker (4) and Support desk (5). Normal Docker uses its own empty-or-existing volume; the demo flag uses a dedicated volume initialized from the authorized verified seed, automatically prepared from the bundled pinned archive or an explicit local override. See [demo sample details and startup](DEMO_SAMPLES.md). All exports and imported data remain private unless separately reviewed.

See [security](SECURITY.md), [configuration](CONFIGURATION.md) and [deployment](DEPLOYMENT.md).
