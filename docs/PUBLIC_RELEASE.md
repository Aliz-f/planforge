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

## 3. Verify and stage the exact release files

The existing archive has been checked against its attached checksum, original manifest pin and both database hashes. A SQLite integrity check found 5 projects, 19 revisions and 35 run rows. A limited high-confidence credential-pattern scan returned no matches. These checks do **not** establish privacy or license clearance.

Automatic startup pins the exact compressed archive bytes, so do not regenerate the tarball (compression metadata can change its hash). Use the two supplied files after human review. Keep them outside Git.

~~~bash
# Put both approved original files in the local data directory
mkdir -p data
# Use actual paths of your original uploaded files:
cp /path/to/planforge-demo-seed.tar.gz data/
cp /path/to/planforge-demo-seed.tar.gz.sha256 data/
(cd data && sha256sum --check planforge-demo-seed.tar.gz.sha256)
printf '%s  %s\n' 856566a852b988a8043caf9d1c102de91bd948338331fb81b960396c8abbb357 \
  data/planforge-demo-seed.tar.gz | sha256sum --check
~~~

If a check fails, stop; do not replace the pinned digest or disable validation.

## 4. Finalize the existing draft release

The release `demo-samples-v1` already contains both original assets. Do not create a duplicate release or re-compress/re-upload the sample archive. GitHub reports its SHA-256 matches the launcher's pin. The archive is not committed to source.

After PR #122 has been merged and all four exact merged-main workflows pass, obtain the verified source commit:

~~~bash
git switch main
git pull --ff-only origin main
git status --short
sha=$(git rev-parse HEAD)
gh release view demo-samples-v1 --repo Aliz-f/planforge
~~~

Confirm that the working tree is clean, the SHA equals the verified main commit, and the draft assets and digest are still correct. Confirm the tag has not already been published or assigned to an incompatible commit. After the required privacy/redistribution review, edit the existing draft target to that exact SHA. Only then publish it:

~~~bash
gh release edit demo-samples-v1 --repo Aliz-f/planforge \
  --target "$sha" --draft=false --latest=false
~~~

This publishes the sample release in the repository's current visibility; it does not make the repository public. Do not execute it until the owner clears the sample content for its intended audience. The pinned sample tag is independent from the application version.

For a separate application source release, the current Python package version is 0.1.0. After the exact main gate and any required owner approval, create a draft `v0.1.0` release on that same commit (only if the tag is unused):

~~~bash
gh release create v0.1.0 --repo Aliz-f/planforge \
  --target "$sha" --draft --title "PlanForge v0.1.0" \
  --notes "Local AI planning workspace. See README, evaluation and the optional demo-samples-v1 release."
~~~

GitHub provides a source ZIP and tarball for a published tag. The application version release need not duplicate the sample assets. The offline CI now checks a clean ZIP of the tracked tree, extracts it into an isolated directory and tests the locked Python installation, CLI entry point and generated schema. Do not claim this gate passed before the actual workflow completes. Final report and agent-table deliverables are separate and have not been prepared here.

## 5. Reader workflow after an approved asset is published

~~~bash
# Normal mode (no sample download)
bash start.sh

# Stop normal mode if it uses the same port
docker compose -p planforge -f compose.yml stop
# Demo mode: download/verify/cache/launch automatically
LEHMUS_API_KEY= bash start.sh --demo
~~~

The demo requires host Python 3.11+ and setfacl on Linux. For private repositories, authenticate gh if public HTTPS cannot access the release. The exact cache is in ignored data/demo-auto-seed. If a reader has already downloaded the archive, placing it at data/planforge-demo-seed.tar.gz uses the same checksum and extraction checks without the network. The original verified manifest and database hashes are independently checked in the container. See [demo samples](DEMO_SAMPLES.md) for the manual seed override and UID mapping.

A later launch reuses the demo volume; the original sample archive is not modified. To verify initial bootstrap, use a genuinely fresh isolated workspace rather than deleting the existing demo volume. No model key is needed for historical browsing. A new live plan requires authorized provider access.

## 6. Release status

Current state: pinned automatic sample preparation implemented; exact source CI is required for each final candidate. The original archive integrity has been checked; both files are already attached to the private draft `demo-samples-v1` release, and GitHub reports the expected archive digest. The owner confirmed local startup. Sample privacy/licensing approval, project license, public-history review, a fresh remote download test and publication remain outstanding. This guide deliberately does not claim that a public sample asset exists. See [evaluation](EVALUATION.md) for unresolved live/human quality criteria.
