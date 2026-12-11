# Private demo samples

The application normally starts with an empty workspace. Existing real samples are owner-local reviewed records, not synthetic preview fixtures and not bundled data. Historical verification found five projects at revisions 0/2/3/4/5, 14 accepted plans, 19 immutable snapshots and 35 journals. They are not approved for redistribution. Do not generate or modify them solely for documentation or testing.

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

## Owner-local Docker demo

Use Docker Engine 28+, Compose v2 and the correct mapped container UID. Stop the normal deployment if it occupies the port. Create a private copy of the exact reviewed seed, not a chmod of the original:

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

Keep the exact mount location, or store its private absolute path as PLANFORGE_DEMO_SEED in .env. Do not use down --volumes. The demo overlay is distinct from normal data and has its own bounded journal retention; historical records can age out.

## Read-only comparison

~~~bash
uv run --locked --offline python -m scripts.verify_demo_readback --seed data/demo-samples-XXXX/seed
~~~

With the untouched original initialized demo running, this verifies exact identity and full equality of all original snapshots and journals through GETs, no historical save authority, zero provider calls and unchanged source hashes. Use --port for a different configured port. It is not appropriate after the demo has been modified. Owner previously passed this readback; do not repeat merely to create evidence.

## Privacy and release

Keep the original seed and copies local. Review actual content, residual database bytes, provider/course terms and source licensing before distributing any sample. Raw journals can contain sensitive data despite redaction. A new checkout still works with empty projects and the bundled corpus; see [examples](../examples/README.md). Historical generation details and manifest evidence are preserved in the [engineering archive](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs).
