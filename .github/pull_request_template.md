## Scope and linked issue
Related issue: #

Use closing keywords only if the issue is fully satisfied and automatic closure is intended.

## Changes / decisions
## Acceptance criteria
- [ ] Scope met
- [ ] uv lock --check and locked offline tests pass
- [ ] If dependencies changed, pyproject.toml and uv.lock are both updated
- [ ] Live checks performed if relevant (or marked pending)
- [ ] Docs/contracts/config updated
- [ ] No secrets, hidden reasoning, raw transport dumps or private personal data; journal redaction and bounded capture tested if affected
- [ ] Actual execution/metrics evidence distinguished from unavailable values and planned targets
- [ ] Merge commit method only; automatic branch deletion disabled
- [ ] After merge, accepted source SHA is ancestor of main and source branch remains (record evidence)
## Actual commands and results
## Risks, blockers and next action
## AI assistance
## Optional peer feedback
Peer review and formal approval are not required. Merge after CI and relevant acceptance checks pass. Use a standard merge commit and record the source tip and verify ancestry before any separately authorized cleanup; never squash or rebase.
