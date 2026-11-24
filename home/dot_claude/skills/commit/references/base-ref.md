# Resolving the base by hand

`git-ctx commit` does this for git. Use this file only when `git-ctx` is missing, or the repo is
jj.

The base is both the comparison point for the diff and the test for lead versus follow-up.

**spr repos** (`.spr.yml` in the checkout): every commit is its own PR. Every commit is a
**lead**, and its base is `HEAD`.

**Committing straight to the trunk branch** (`main` with no feature branch): every commit stands
alone. It is a **lead**, and its base is `HEAD`.

**Commit mode.** Walk back from the change's parent (`HEAD` in git, `@-` in jj) and stop at the
first match:

1. **The tip of another local or remote branch** (a stacked-PR parent), other than this
   branch's own upstream. The change is a **lead** on top of it.
2. **A substantive commit on this branch**, meaning its subject doesn't start with `fixup:`,
   `cleanup:` or `review-response:`. The change is a **follow-up** of it. Fixup chains squash
   into their parent, so the walk passes over them.
3. **The merge-base with the trunk**: `origin/main` in git, `trunk()` in jj. The change is a
   **lead**.

When in doubt, call it a lead. A wrong lead costs only a full review.

To list the candidates, newest first:

```bash
git log --decorate --oneline $(git merge-base HEAD origin/main)..HEAD
jj log -r 'ancestors(@-) & ~ancestors(trunk())' --no-graph -T 'change_id.shortest() ++ " [" ++ bookmarks ++ "] " ++ description.first_line() ++ "\n"'
```

For `--amend`, start the walk from `HEAD~`.

**The diff to describe:**

- git: `git diff --cached <base>`, which is staged work plus any fixups since the base;
- jj: `jj diff -r '<base>..@'`.

Leave unstaged work out. It isn't part of the commit.

**PR mode.** The base is `gh pr view --json baseRefName --jq .baseRefName`, or `origin/main`
when no PR exists. To see the diff and the commits:

```bash
git diff $(git merge-base HEAD <base>)...HEAD
git log --oneline $(git merge-base HEAD <base>)..HEAD
```
