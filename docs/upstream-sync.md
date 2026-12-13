# Reviewing upstream updates

`origin` is https://github.com/tacohouse-core/authsome-mcp-proxy and `upstream`
is https://github.com/stephaneberle9/authsome-mcp-proxy. Never push TacoHouse
branches to upstream. The offline-access provider lives in one small module;
its configuration and factory wiring are separate from release infrastructure.

1. Begin with a clean worktree; preserve any uncommitted work before switching.
2. `git fetch origin` and `git fetch upstream --tags` are read-only remote updates.
3. Review `git log --oneline main..upstream/main` and
   `git diff main...upstream/main`, particularly FastMCP provider hooks, token
   storage, consent, dependencies, Dockerfile and publishing workflows.
4. Create `maintenance/upstream-YYYY-MM-DD` from our current main, then
   `git merge --no-commit --no-ff upstream/main`. This preserves shared history.
   Review and resolve conflicts; use `git merge --abort` to abandon the merge.
5. Keep upstream changes distinct from the OAuth enhancement. Never blindly
   restore upstream PyPI or branch-publishing workflows over our manual release.
6. Run frozen-lock formatting, lint, types, dependency audit, full tests and the
   production Docker build. Dependency updates require review of the protected
   FastMCP scope hooks and an eventual real post-expiration test.
7. Commit and push the maintenance branch and open a PR within our fork. Review
   CI and merge only with explicit approval. Do not automate upstream merges.

Rebasing is appropriate only for a private/unpublished branch. Do not rebase
shared main or force-push published branches. Resolve shared changes by merging.
The initial integration is based on upstream 207cfa2, which includes b36d5f8.
The frozen lockfile retains FastMCP 4.1.7; it is not an unlocked upgrade promise.
