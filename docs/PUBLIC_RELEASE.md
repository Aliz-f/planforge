# Public repository and sample release checklist

[Home](../README.md) · [Deployment](DEPLOYMENT.md) · [Samples](DEMO_SAMPLES.md) · [Security](SECURITY.md)

PlanForge is intended to be readable and runnable by new GitHub visitors. A public source repository does not mean a public hosted service: deployment remains localhost-only. At the time of this documentation change, repository visibility has not been changed, no license has been chosen for the project, and the original demo seed has not been approved for redistribution.

## 1. Before making the repository public

| Check | Required action |
|---|---|
| Source | Verify exact merged main CI, review current tracked paths and run repository audit |
| All Git history | Review all reachable commits, retained branches and tags for personal information, credentials, private paths, data, course material and third-party content |
| GitHub metadata | Review issue/PR bodies, comments, attachments, Actions logs/artifacts, release assets, wiki and other repository content; a clean current checkout does not sanitize those |
| Credentials | Rotate any exposed API key/token; if any historical secret is found, resolve it before publication |
| Rights | Confirm authors' consent and course/provider terms; choose a project license only after authorization; public visibility alone is not an open-source license |
| Knowledge | Preserve attribution/licenses; optional imported upstream documents are not distributed |
| Figma | Confirm rights to publish the exported design images and embedded assets |
| Samples | Independently review every manifest, journal, snapshot and residual SQLite content before any upload |
| Documentation | Check URLs and instructions from a fresh clone; do not advertise a download that does not exist |

The repository audit is a current-tree path and packaging check, not a full secret scan. Review history and GitHub content separately. GitHub states that making a repository public exposes Actions history and logs; see [visibility guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility). Deleting a Markdown file from the active tree does not delete its older copies. If the original history cannot be made safe for publication, keep the course/development repository private and consider an independently reviewed clean public source repository. That would be a separate explicit decision; do not rewrite or publish existing history automatically.

~~~bash
git status --short
git log --all --oneline
git ls-files
uv run --locked --offline python -m scripts.audit_repository
~~~

Run a reputable history-aware secret scanner locally as well; do not share raw results or credentials. Existing .gitignore and Docker allowlists deliberately exclude databases, archives, .env, private exports and imported knowledge. Do not override them with git add -f.

## 2. Distribution strategy for sample data

~~~mermaid
flowchart TD
    A["Original private seed (never modify)"] --> B["Verify identity, hashes and recorded evidence"]
    B --> C{"Human privacy, license and redistribution review passed?"}
    C -->|No| D["Keep local; normal mode remains available"]
    C -->|Yes| E["Package exact approved files outside tracked tree"]
    E --> F["Draft GitHub Release asset + checksum"]
    F --> G["Test download / verification / fresh demo volume"]
    G --> H{"Explicit publication approval?"}
    H -->|Yes| I["Publish release"]
    H -->|No| D
~~~

GitHub Releases is preferable to committing SQLite blobs or Git LFS: the source history stays small, the sample asset is optional, and the reviewed version can match a specific code tag. Release assets become publicly accessible when published in a public repository. Do not upload unreviewed private data even as a draft. The current bootstrap accepts the exact original manifest SHA256 c22f9e40e109eca6fb83dc51dab262dbba9062df839b13cdb937b82106161b61. The two DB hashes are inside the manifest. A verifier pass is integrity/evidence consistency, not a privacy or licensing approval.

If review identifies sensitive data or restricted source text, do not edit the existing original, simply recompute hashes or disable the pin. A separate public-safe sample set, versioned manifest/bootstrap compatibility and new verification/explicit approval would be required. Synthetic examples must be clearly labelled and must not impersonate historical live traces.

## 3. Package an approved seed locally

These commands are a **future operator workflow**, only after the above human review has approved the exact original files for sharing. No sample upload is performed by this documentation change. From the repository root after uv sync --locked:

~~~bash
# Discover the actual original seed (prints local paths only)
uv run --locked --offline python -m scripts.verify_demo_seed
~~~

If multiple seeds exist, select the exact completed one. Use the original consistent backup, not live Docker volume files. Substitute its actual path:

~~~bash
(
  set -e
  umask 077
  seed="$PWD/data/demo-samples-XXXX/seed"
  uv run --locked --offline python -m scripts.verify_demo_seed --seed "$seed"
  # Optional configured-key scan, only when a local key exists:
  # uv run --locked --offline python -m scripts.verify_demo_seed --seed "$seed" --check-configured-key
  printf '%s  %s\n' \
    c22f9e40e109eca6fb83dc51dab262dbba9062df839b13cdb937b82106161b61 \
    "$seed/manifest.json" | sha256sum --check
  out=$(mktemp -d "$PWD/data/demo-release-XXXXXXXX")
  tar -C "$seed" -czf "$out/planforge-demo-seed.tar.gz" \
    manifest.json project.sqlite3 execution.sqlite3
  (cd "$out" && sha256sum planforge-demo-seed.tar.gz > planforge-demo-seed.tar.gz.sha256)
  tar -tzf "$out/planforge-demo-seed.tar.gz"
  printf 'Private release staging: %s\n' "$out"
)
~~~

The archive should have exactly the three flat regular files shown. Do not include live SQLite sidecars, the whole data/ tree, .env, logs, mounts, exports or imported knowledge. Keep the staging path ignored. Human review must cover the manifest itself and residual SQLite bytes, not just displayed plans. If the verifier or pin fails, stop and investigate privately; do not regenerate to conceal a failure.

## 4. Attach the asset to a GitHub Release

Use a verified release commit already integrated into main. Choose a new version/tag with the project owners; v1.0.0 below is an example, not an existing release. With GitHub CLI installed/authenticated and after the sample has been cleared for redistribution:

~~~bash
git switch main
git pull --ff-only origin main
git status --short
# Confirm exact main CI passed and choose a new release tag
tag=v1.0.0
git tag -a "$tag" -m "PlanForge release"
git push origin "$tag"
# Substitute the actual directory printed by packaging
out="$PWD/data/demo-release-XXXXXXXX"
gh release create "$tag" --verify-tag --draft \
  --repo Aliz-f/planforge \
  --title "PlanForge $tag" \
  --notes "Optional reviewed demo seed; see README and sample guide." \
  "$out/planforge-demo-seed.tar.gz" \
  "$out/planforge-demo-seed.tar.gz.sha256"
~~~

The explicit tag and draft avoid publishing an unintended version. Alternatively choose Releases → Draft a new release in GitHub, select the reviewed tag, attach the archive and checksum, and save as draft. See [GitHub CLI release create](https://cli.github.com/manual/gh_release_create) and [upload](https://cli.github.com/manual/gh_release_upload). Inspect the exact draft assets and downloaded contents, then test in a disposable fresh workspace. Publish the release only after explicit approval and a successful independent download/launch. No command in this guide automatically makes the repository public.

## 5. Reader workflow after an approved asset is published

Normal Docker mode requires no asset. A future published sample release can be downloaded from [Releases](https://github.com/Aliz-f/planforge/releases) using the version compatible with the checkout. Before an asset actually exists, do not present this as an available download.

~~~bash
# Example only: substitute the actually published compatible tag
tag=v1.0.0
umask 077
download=$(mktemp -d "$PWD/data/demo-download-XXXXXXXX")
gh release download "$tag" --repo Aliz-f/planforge \
  --pattern 'planforge-demo-seed.tar.gz' \
  --pattern 'planforge-demo-seed.tar.gz.sha256' --dir "$download"
(cd "$download" && sha256sum --check planforge-demo-seed.tar.gz.sha256)
tar -tvzf "$download/planforge-demo-seed.tar.gz"
~~~

Inspect the archive listing: exactly manifest.json, project.sqlite3 and execution.sqlite3, ordinary files only, no links or directories/traversal. Only extract the trusted reviewed release asset, into a new private directory. For a public repository the browser Releases page is also sufficient to download both files.

~~~bash
seed=$(mktemp -d "$PWD/data/demo-seed-XXXXXXXX")
tar --no-same-owner --no-same-permissions -xzf "$download/planforge-demo-seed.tar.gz" -C "$seed"
chmod 600 "$seed/manifest.json" "$seed/project.sqlite3" "$seed/execution.sqlite3"
uv sync --locked
uv run --locked --offline python -m scripts.verify_demo_seed --seed "$seed"
printf '%s  %s\n' c22f9e40e109eca6fb83dc51dab262dbba9062df839b13cdb937b82106161b61 \
  "$seed/manifest.json" | sha256sum --check
# Use a private copy and the mapped nonroot UID; see demo guide
setfacl -m u:10001:rx "$seed"
setfacl -m u:10001:r "$seed/manifest.json" "$seed/project.sqlite3" "$seed/execution.sqlite3"
export PLANFORGE_DEMO_SEED="$seed"
docker compose -p planforge -f compose.yml stop
LEHMUS_API_KEY= bash start.sh --demo
~~~

ACL commands assume Linux without UID remapping; adjust for the actual mapped UID as described in [demo samples](DEMO_SAMPLES.md). Docker bootstrap independently verifies the manifest pin and source file identities on first initialization. Never overwrite an existing demo volume merely to install another release. A separate fresh test volume is needed for initialization acceptance. Keep the original archive unchanged. For historical browsing, no model key/VPN is needed; live planning requires separately authorized provider access.

## 6. Release status

Current state: documentation prepared; exact source CI is required for each final candidate; sample review, project license, public-history review, final archive/download test and publication have not been completed. This guide deliberately does not claim that a public sample asset exists. See [evaluation](EVALUATION.md) for unresolved live/human quality criteria.
