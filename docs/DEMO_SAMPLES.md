# Sample projects and Docker demo

The application normally starts with an empty workspace. Existing real samples are recorded historical plans, not synthetic preview fixtures. The exact compressed archive and checksum are bundled in data/. Historical verification found five projects at revisions 0/2/3/4/5, 14 accepted plans, 19 immutable snapshots and 35 journals. The archive is publicly downloadable; comprehensive redistribution clearance has not been established. Do not generate or modify them solely for documentation or testing.

## What the sample workspace contains

| Sample project | Stable project ID | Saved revisions | What the sample demonstrates |
|---|---|---:|---|
| Empty project | `demo-01-empty` | 0 | A newly created project with no accepted plan; start planning from an empty baseline. |
| Task manager | `demo-02-tasks` | 1–2 | Flask/SQLite task creation and listing; continue with mandatory keyword search and tests. |
| Library catalog | `demo-03-library` | 1–3 | Flask/SQLite book catalog; add title search, then lending and return status. |
| Inventory tracker | `demo-04-inventory` | 1–4 | Flask/SQLite item registration/listing; add stock adjustments with validation, in-app low-stock alerts and CSV export. |
| Support desk | `demo-05-support` | 1–5 | Flask/SQLite support tickets; add priority/status, assignment, search/filtering and an open/resolved summary. |

Every project also has its original empty revision 0. Together the reviewed seed contains **5 projects, 19 immutable snapshots (5 empty + 14 accepted plans), 10 additive revision transitions and 35 execution/operation journals**. The final historical generation batch had 14 accepted Critic-approved plans out of 16 planning attempts (one incomplete and one provider timeout). The samples include actual recorded native agent/tool activity, validation, review, saved revisions and source evidence where present. They are planning records, not five implemented Flask applications. Historical records are inspectable and exportable without a model key; a new continuation or plan requires live provider access.

The original verified seed manifest has SHA-256 `c22f9e40e109eca6fb83dc51dab262dbba9062df839b13cdb937b82106161b61`. See [recorded verification](https://github.com/Aliz-f/planforge/pull/119#issuecomment-7614220578) and [evaluation](EVALUATION.md). The counts describe the original seed, not a mutable demo volume after new work or retention pruning.

## Choose a Docker mode

| Mode | Launch command | Workspace | Required data |
|---|---|---|---|
| Normal (without samples) | `bash start.sh` | `planforge` | No seed; new volume starts empty, existing volume persists |
| Demo (with samples) | `bash start.sh --demo` | `planforge-demo` | Bundled archive, verified cache or explicit seed |

Both modes use the same local-only application and image. They use different named volumes, not a flag that overwrites existing projects. Both default to port 8501. Stop the other deployment first unless distinct ports are configured. A fresh clone contains the launcher and the exact sample archive in data/; the launcher extracts verified databases automatically. No provider key is needed to browse historical demo records; new planning requires a key and network access. The synthetic frontend design preview is not this real recorded seed.

## Native inspection

For an owner-reviewed complete seed:

~~~bash
uv run --locked --offline python -m scripts.generate_demo_samples --install-seed data/demo-samples-XXXX/seed
~~~

The installer verifies the manifest and copies the two expected databases into a new isolated directory. It prints the launch command. No provider key is required; historical receipts are not restored. Do not overwrite any existing live workspace.

## Verify the original seed

Stop services accessing the original backup. Use the actual seed directory, not the placeholder:

~~~bash
uv run --locked --offline python -m scripts.verify_demo_seed
uv run --locked --offline python -m scripts.verify_demo_seed --seed data/demo-samples-XXXX/seed
~~~

If multiple completed manifests exist, select the exact original path. Optional --check-configured-key scans for the configured local key without printing it or calling a model. Verification checks manifest, hashes, sidecars, temporary copies, SQLite integrity and exact recorded native evidence; it does not grant redistribution rights or detect all possible secrets.

## Automatic Docker demo

Install host Python 3.11+ and the Linux acl package (setfacl); ordinary rootful Docker uses UID 10001. Stop the normal mode if it uses the same port.

~~~bash
docker compose -p planforge -f compose.yml stop
LEHMUS_API_KEY= bash start.sh --demo
~~~

The preparation script uses the following order:

1. Explicit PLANFORGE_DEMO_SEED (shell or literal .env path); complex dotenv expressions must be exported explicitly.
2. Existing data/demo-auto-seed (verify all three files again).
3. Exact bundled data/planforge-demo-seed.tar.gz (included in a fresh clone).
4. Fallback for older checkouts: fixed GitHub Release tag demo-samples-v1, asset planforge-demo-seed.tar.gz; public HTTPS first, authenticated gh fallback for a private repo.

The launcher pins archive SHA-256 `856566a852b988a8043caf9d1c102de91bd948338331fb81b960396c8abbb357` and the original manifest hash above. It rejects changed archives, unsafe members, missing or extra files and changed database hashes. It prepares a private cache and grants read ACLs only to container UID 10001. A stable lock prevents cooperating launches from racing; no cache or volume is reset on failure. The container's original independent verification and immutable initialization marker remain unchanged.

**Release availability:** The exact archive and checksum are published in the [demo-samples-v1 release](https://github.com/Aliz-f/planforge/releases/tag/demo-samples-v1), publicly accessible without GitHub authentication. The owner reported successful fresh-workspace readback on 11 December 2026; actual network transport/cache state was not independently observed. A fresh clone already includes the exact archive, so sample preparation needs no network. The normal mode requires none of these host preparation dependencies.

For a nonstandard Docker user mapping, use the manual explicit prepared seed below. See [public release](PUBLIC_RELEASE.md) for packaging/upload requirements.

<a name="owner-local-docker-demo"></a>

## Manual Docker demo override

Use Docker Engine 28+, Compose v2 and the correct mapped container UID. Obtain an authorized copy of the three exact reviewed files before starting; this explicit override bypasses automatic download; no generation is performed. Verify the original first as above. Stop the normal deployment if it occupies the port. Create a private copy of the exact reviewed seed, not a chmod of the original:

~~~bash
umask 077
# Replace XXXX with the actual reviewed directory
seed="$PWD/data/demo-samples-XXXX/seed"
mount_dir="$(mktemp -d "$PWD/data/demo-mount-XXXXXX")"
cp -- "$seed/manifest.json" "$seed/project.sqlite3" "$seed/execution.sqlite3" "$mount_dir/"
chmod 600 "$mount_dir/"*
setfacl -m u:10001:rx "$mount_dir"
setfacl -m u:10001:r "$mount_dir/manifest.json" "$mount_dir/project.sqlite3" "$mount_dir/execution.sqlite3"
export PLANFORGE_DEMO_SEED="$mount_dir"
LEHMUS_API_KEY= bash start.sh --demo
~~~

If ACL or user-namespace mapping differs, resolve the mapped UID privately; do not make a seed world-readable or run privileged. The mount is read-only and the dedicated demo volume owns mutable copies. Bootstrap accepts only the pinned reviewed original into a fresh workspace, then reopens the existing initialized volume without overwriting it. Partial staging or mismatched marker blocks startup. Use separate workspace rather than deleting unknown data.

~~~bash
docker compose -p planforge-demo -f compose.yml -f compose.demo.yml stop
LEHMUS_API_KEY= docker compose -p planforge-demo -f compose.yml -f compose.demo.yml up -d --force-recreate --wait
~~~

Keep the exact mount location configured for all demo Compose commands, including subsequent launches, or store its private absolute path as PLANFORGE_DEMO_SEED in .env. The Compose overlay defaults to data/demo-auto-seed; keep the explicit custom path configured if using a manual mount. Omit the empty LEHMUS_API_KEY override only when intentionally enabling live planning with a valid local key. Do not use down --volumes. The demo overlay is distinct from normal data and has its own bounded journal retention; historical records can age out.

## Read-only comparison

~~~bash
uv run --locked --offline python -m scripts.verify_demo_readback --seed data/demo-samples-XXXX/seed
~~~

With the untouched original initialized demo running, this verifies exact identity and full equality of all original snapshots and journals through GETs, no historical save authority, zero provider calls and unchanged source hashes. Use --port for a different configured port. It is not appropriate after the demo has been modified. Owner passed this readback again in the final fresh-workspace acceptance on 11 December 2026 (see [issue #15 evidence](https://github.com/Aliz-f/planforge/issues/15#issuecomment-7623569046)). Do not repeat merely to create evidence.

### Troubleshooting a missing bind-source directory

If Docker reports that data/demo-auto-seed does not exist, stop and check the preparation command's exit status and the directory before running Compose. Use a fresh checkout under your home directory if the Docker daemon cannot see the temporary path; do not assume the path is the cause. Never create an empty seed directory to bypass verification. A fresh home-directory checkout resolved the owner's initial missing bind-source failure, but the original failure cause was not established.

## Privacy and release

Keep local seed copies and any new personal data secure. Review actual content, residual database bytes, provider/course terms and source licensing before distributing any sample. Raw journals can contain sensitive data despite redaction. A new checkout still works with empty projects and the bundled corpus; see [examples](../examples/README.md). Historical generation details and manifest evidence are preserved in the [engineering archive](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs).


## Optional distribution through GitHub Releases

After explicit privacy, residual SQLite content, attribution, provider/course terms and redistribution review, package only the original manifest and two databases as the pinned archive plus checksum. The owner requested bundling these two exact files in Git; extracted databases and new user data must never be tracked or baked into an image. The current bootstrap pin must match the exact approved seed. If content must be sanitized, create a separately reviewed public-safe sample version with compatible verification rather than changing the original. [Public release checklist](PUBLIC_RELEASE.md) provides the existing release workflow and public distribution gates. The existing sample release remains public as a fallback; normal mode requires none. Public availability alone does not establish redistribution permission.
