# Public repository and sample release checklist

[Home](../README.md) · [Deployment](DEPLOYMENT.md) · [Samples](DEMO_SAMPLES.md) · [Security](SECURITY.md)

PlanForge is intended to be readable and runnable by new GitHub visitors. A public source repository does not mean a public hosted service: deployment remains localhost-only. The owner has made the repository public. Both existing releases and their assets are publicly accessible. No project license has been selected and comprehensive historical privacy and sample redistribution review has not been confirmed. Public access must not be interpreted as clearance.

<a name="1-before-making-the-repository-public"></a>

## 1. Public repository review and ongoing maintenance

| Check | Required action |
|---|---|
| Source | Verify exact merged main CI, review current tracked paths and run repository audit |
| All Git history | Review all reachable commits, retained branches and tags for personal information, credentials, private paths, data, course material and third-party content |
| GitHub metadata | Review issue/PR bodies, comments, attachments, Actions logs/artifacts, release assets, wiki and other repository content; a clean current checkout does not sanitize those |
| Credentials | Rotate any exposed API key/token; if any historical secret is found, rotate it immediately and address the exposure |
| Rights | Confirm authors' consent and course/provider terms; choose a project license only after authorization; public visibility alone is not an open-source license |
| Knowledge | Preserve attribution/licenses; optional imported upstream documents are not distributed |
| Figma | Confirm rights to publish the exported design images and embedded assets |
| Samples | Independently review every manifest, journal, snapshot and residual SQLite content before any upload |
| Documentation | Check URLs and instructions from a fresh clone; do not advertise a download that does not exist |

The repository audit is a current-tree path and packaging check, not a full secret scan. Review history and GitHub content separately. GitHub states that making a repository public exposes Actions history and logs; see [visibility guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility). Deleting a Markdown file from the active tree does not delete its older copies. If sensitive content is discovered, promptly restrict exposure as appropriate and consider an independently reviewed clean public source repository. That would be a separate explicit decision; do not rewrite or publish existing history automatically.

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

If review identifies sensitive data or restricted source text, restrict access to the affected public asset and remediate the exposure. Do not edit the existing original, simply recompute hashes or disable the pin. A separate public-safe sample set, versioned manifest/bootstrap compatibility and new verification/explicit approval would be required. Synthetic examples must be clearly labelled and must not impersonate historical live traces.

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

<a name="4-finalize-the-software-release"></a>

## 4. Maintain the existing software releases

The [application release v0.1.0](https://github.com/Aliz-f/planforge/releases/tag/v0.1.0) and [demo-samples-v1](https://github.com/Aliz-f/planforge/releases/tag/demo-samples-v1) are published. The fixed sample release remains at `7b20ee88964dbe4bafce1080f85d495c1a395b26` with its original archive and checksum. Do not move the sample tag, duplicate the release or change its pinned bytes.

The default installation uses the latest main branch. For the existing application release, verify all four exact merged-main CI workflows before packaging a documentation update. The owner requested keeping the two existing releases and synchronizing the application release with the latest verified main commit. This is a specific exception to the usual published-version immutability convention; record the previous and new application commit and verify the actual tag/asset rather than relying on release target metadata. Do not change the sample tag. For future application versions, prefer a new version instead of moving a published tag.

The custom source archive and GitHub-generated source archives must be distinguished. GitHub generates its source archives from the tag; a custom ZIP must be built from the intended verified commit, checked after download and identified by commit and checksum in release notes. Do not attach private files or duplicate demo databases.

~~~bash
git switch main
git pull --ff-only origin main
git status --short
sha=$(git rev-parse HEAD)
gh release view v0.1.0 --repo Aliz-f/planforge
git archive --format=zip --prefix=planforge-v0.1.0/ \
  --output=/tmp/planforge-v0.1.0.zip "$sha"
sha256sum /tmp/planforge-v0.1.0.zip
~~~

After exact main CI passes, authorized maintainers can replace the existing custom asset using `gh release upload v0.1.0 /tmp/planforge-v0.1.0.zip --repo Aliz-f/planforge --clobber`. Verify the downloaded ZIP, source commit, locked installation and documentation. No new release is required for this owner-requested synchronization. Record completion in issue #15.

## 5. Reader workflow after an approved asset is published

~~~bash
# Normal mode (no sample download)
bash start.sh

# Stop normal mode if it uses the same port
docker compose -p planforge -f compose.yml stop
# Demo mode: download/verify/cache/launch automatically
LEHMUS_API_KEY= bash start.sh --demo
~~~

The demo requires host Python 3.11+ and setfacl on Linux. The public release downloads over HTTPS without GitHub authentication. The exact cache is in ignored data/demo-auto-seed. If a reader has already downloaded the archive, placing it at data/planforge-demo-seed.tar.gz uses the same checksum and extraction checks without the network. The original verified manifest and database hashes are independently checked in the container. See [demo samples](DEMO_SAMPLES.md) for the manual seed override and UID mapping.

A later launch reuses the demo volume; the original sample archive is not modified. To verify initial bootstrap, use a genuinely fresh isolated workspace rather than deleting the existing demo volume. No model key is needed for historical browsing. A new live plan requires authorized provider access.

## 6. Release status

Status checkpoint, 11 December 2026: both releases are published and the repository is public; the sample tag and original asset hashes are preserved. The exact software baseline passed all four main workflows. The owner reported successful fresh demo readback after using a home-directory checkout (5 projects, 19 snapshots, 35 journals; no provider calls and unchanged original seed). The earlier missing bind-source error did not recur; its root cause and actual download transport/cache state were not independently observed. See [issue #15](https://github.com/Aliz-f/planforge/issues/15) for the current release checklist and [evaluation](EVALUATION.md) for evidence and outstanding quality criteria.

Final release synchronization/download verification, public-history/privacy and sample redistribution review, and owner-approved licensing remain separate tasks. Public availability is not evidence that these reviews have passed.
