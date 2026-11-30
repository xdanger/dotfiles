# GitHub & git command reference

Exact invocations for the loop, focused on the non-obvious parts: resolving review threads
(GraphQL only — there is no REST endpoint or `gh pr` subcommand) and reading the true
merge state. `OWNER`, `REPO`, and `PR` are placeholders; `gh` must be authenticated and
`jq` installed.

Sections: 1 read state · 2 failing checks · 3 reply · 4 resolve threads · 5 re-request
review · 6 update branch · 7 merge method · 8 merge and remote delete · 9 local cleanup ·
10 state values · 11 optional webhook wakes

## 1. Read state — always via the bundled script

```bash
scripts/pr_status.sh <PR>                 # current repo
scripts/pr_status.sh OWNER/REPO <PR>      # explicit
scripts/pr_status.sh <pr-url>
```

Prints one JSON object; the exit code is the verdict: `0 GREEN`, `10 WAITING_CI`,
`20 NEEDS_WORK`, `30 BLOCKED_HUMAN`, `40 NOT_ELIGIBLE`, `50 ERROR`. The JSON includes
`blockers[]`, `checks.failing_runs[]`, `reviewThreads.open_threads[]` (each with `threadId`
and `reply_to_comment_id`), `mergeable`, and `mergeStateStatus`.

## 2. Inspect a failing check

```bash
gh pr checks <PR>                     # all checks at a glance
gh run view <run-id> --log-failed     # failed step logs only
gh run rerun <run-id> --failed        # genuine flakes only, once
```

`failing_runs[].url` links to the run; for GitHub Actions, take the run id from it.

## 3. Reply to a review comment

```bash
gh api -X POST repos/OWNER/REPO/pulls/PR/comments/COMMENT_ID/replies \
  -f body="Done in <sha> — renamed as suggested."
```

`COMMENT_ID` is the thread's `reply_to_comment_id`. For a top-level PR comment, use
`gh pr comment <PR> --body "..."`.

## 4. Resolve a review thread (GraphQL only)

```bash
gh api graphql -f threadId="THREAD_NODE_ID" -f query='
mutation($threadId:ID!){
  resolveReviewThread(input:{threadId:$threadId}){ thread { isResolved } }
}'
```

`THREAD_NODE_ID` is `open_threads[].threadId` (a node id like `PRRT_kwDO...`), **not** the
numeric comment id. `unresolveReviewThread` takes the same shape if you resolved one
prematurely.

## 5. Re-request review after fixing CHANGES_REQUESTED

```bash
gh pr edit <PR> --add-reviewer LOGIN
```

Re-requesting doesn't clear CHANGES_REQUESTED; only that reviewer's new review does. That
is why `approval_outstanding` is `BLOCKED_HUMAN`, not something to push through.

## 6. Update a branch that is behind base

```bash
gh pr update-branch <PR>    # merges base into head (or rebases if configured)
```

Rebase locally only when the user wants linear history and no one else pushes to the head
branch. Never force-push a shared or long-lived branch.

## 7. Detect allowed merge methods

```bash
gh api repos/OWNER/REPO \
  --jq '{merge:.allow_merge_commit, squash:.allow_squash_merge, rebase:.allow_rebase_merge}'
```

## 8. Merge and delete the remote branch

```bash
gh pr merge <PR> --merge                                    # or --squash / --rebase
gh pr view <PR> --json state,mergeCommit,headRefOid,isCrossRepository,headRepositoryOwner,headRepository
gh api -X DELETE repos/HEAD_OWNER/HEAD_REPO/git/refs/heads/HEAD_REF   # skip for long-lived branches
```

Delete only once `state` is `MERGED`: with a merge queue, `gh pr merge` can return after
merely enqueueing the PR. The head ref lives in the head repository, which differs from
the base for a fork PR (`isCrossRepository`); if you can't write there, skip the deletion
rather than removing a same-named branch from the base repository.

`gh pr merge --delete-branch` also tries to delete the local branch, which fails or
misbehaves when that branch is checked out in a worktree. In worktree flows, merge without
it, delete the remote as above, and clean up locally per §9.

## 9. Local cleanup — from a worktree outside any worktree being removed

Use `<wt>` outside `<head-worktree>` when removing a secondary worktree (typically the
primary worktree); when `HEAD_REF` lives in the primary/only worktree, run in `<primary>`
directly. Let `<base-remote>` be the remote matching the PR's base `OWNER/REPO` (`origin`
in a normal clone, `upstream` in a fork clone; verify with `git remote -v`):

```bash
git -C <wt> worktree list --porcelain   # find where HEAD_REF and BASE_REF live
git -C <wt> fetch --prune <base-remote>
```

**Disposable head branch** (skip for long-lived branches, and for fork PRs where local
`HEAD_REF` is absent or unrelated): confirm local `HEAD_REF` has no unpushed commits
beyond the merged PR's `headRefOid` from §8 — if it does, leave the branch/worktree in
place and report why:

```bash
git -C <wt> cat-file -e HEAD_OID^{commit} 2>/dev/null \
  || git -C <wt> fetch <base-remote> refs/pull/<PR>/head

# If HEAD_REF is in a secondary worktree (skip worktree remove if it has none):
if git -C <wt> merge-base --is-ancestor refs/heads/HEAD_REF HEAD_OID; then
  git -C <wt> worktree remove <head-worktree> \
    && git -C <wt> branch -D HEAD_REF \
    && git -C <wt> worktree prune
fi
```

Use `--force` on `worktree remove` only after verifying no unsaved changes; `-d` refuses
after squash/rebase merges, while `-D` is safe once §8 confirms `MERGED` and the ancestry
check above succeeds (a GREEN verdict alone only proves it was ready to merge).

If `HEAD_REF` is checked out in `<primary>` (primary or sole worktree) instead, run the
same ancestry check, confirm no uncommitted changes in `<primary>`, switch `<primary>` off
`HEAD_REF` with `--no-overwrite-ignore` (to `BASE_REF` if it exists locally and is not
checked out elsewhere, otherwise
`git -C <primary> fetch <base-remote> refs/heads/BASE_REF && git -C <primary> switch --no-overwrite-ignore --detach FETCH_HEAD`),
then `git -C <primary> branch -D HEAD_REF`.

**Base branch** (never `switch` another worktree just to pull `BASE_REF`; if dirty,
colliding with an ignored/untracked file, or diverged, skip updating `BASE_REF` and
report why rather than failing cleanup):

```bash
# Checked out in <base-wt> (primary or secondary):
git -C <base-wt> fetch <base-remote> refs/heads/BASE_REF \
  && [ "$(git -C <base-wt> symbolic-ref --quiet HEAD)" = "refs/heads/BASE_REF" ] \
  && [ -z "$(git -C <base-wt> status --porcelain --untracked-files=no)" ] \
  && git -C <base-wt> merge --ff-only --no-overwrite-ignore FETCH_HEAD

# Not checked out anywhere (only if the local branch exists):
if git -C <wt> show-ref --verify --quiet refs/heads/BASE_REF; then
  git -C <wt> fetch <base-remote> refs/heads/BASE_REF:refs/heads/BASE_REF  # rejects non-ff without touching <wt>
fi
```

## 10. State values

- **CheckRun.status:** QUEUED, IN_PROGRESS, COMPLETED.
- **CheckRun.conclusion:** SUCCESS, NEUTRAL, SKIPPED pass; FAILURE, TIMED_OUT, CANCELLED,
  STALE, STARTUP_FAILURE fail; ACTION_REQUIRED needs a human (e.g. a deployment gate).
- **StatusContext.state:** SUCCESS passes; PENDING, EXPECTED are still running; FAILURE,
  ERROR fail.
- **PR.mergeable:** MERGEABLE, CONFLICTING, UNKNOWN (still computing — re-poll).
- **PR.mergeStateStatus:** CLEAN (ready), BLOCKED (branch protection, e.g. missing
  review), BEHIND (head behind base), DIRTY (conflict), UNSTABLE (non-required checks
  pending or failing), DRAFT, HAS_HOOKS, UNKNOWN.
- **PR.reviewDecision:** APPROVED, CHANGES_REQUESTED, REVIEW_REQUIRED, or null (no review
  required).

## 11. Optional: webhook wakes (repo admin + local host)

The default wait (`scripts/wait_for_settle.sh`) polls the full gate and needs only `gh`.
Use webhooks only when all of these hold: you have **repo admin** (required to create the
hook), you run on a **local host** that can keep a long-running foreground process (not
an API/MCP-only surface), and you need fast wakes on review, thread, or branch events. The
official `cli/gh-webhook` extension tunnels deliveries through GitHub, so no public
endpoint, smee, or ngrok is needed:

```bash
gh extension install cli/gh-webhook
gh webhook forward --repo=OWNER/REPO \
  --events=pull_request,check_run,check_suite,status,pull_request_review,pull_request_review_thread,workflow_run \
  --url=http://localhost:PORT/hook    # a minimal local receiver
```

A delivery is only a wake signal: re-run `scripts/pr_status.sh` and act on its verdict.
There is no `mergeable` event — GitHub computes mergeability asynchronously, so only a
fresh query can confirm it.

Caveats:

- One forwarder per repo (a second fails with `Hook already exists`). Officially dev/test
  only, and unsupported on GitHub Enterprise Server.
- Repo-level events need no extra scope. Org-level events need
  `gh auth refresh -s admin:org_hook`, which persistently lets your token manage every
  webhook in the org; skip it unless you truly need org events.
- Use placeholders (`OWNER/REPO`, `PORT`); never commit a real URL, port, token, or local
  path to this public repository.
