# PR mode

The rest of the `commit` skill applies. These are the differences.

**Base.** The PR's `baseRefName`, not always `origin/main`. Stacked workflows (spr, graphite,
ghstack, `gh pr create --base <branch>`) target another branch. `git-ctx pr` resolves it, and
falls back to the trunk when no PR exists. Outside PR mode, don't call `gh pr *` unless the user
asks.

**An existing PR.** `git-ctx pr` prints its title and body. The user may want that text refined
rather than replaced.

**The body describes the merged result.** Where PRs squash-merge, the title and body become the
single commit, so hold them to the lead-commit standard:

- Don't aggregate the branch's commits. No `## Changes` list, and no "commit 1 did X" recap.
  Branch commits don't survive the merge.
- A single lead commit that already passes the guide can supply the body as-is: the commit
  message minus its subject line, via `tail -n +3 "$msgfile"`. For a multi-commit branch, draft
  fresh against the merged diff.
- If the repo has a `.github/pull_request_template.md`, build the body around its required
  sections and remove its instruction lines (`>` hints and `<!-- -->` comments). Leave out any
  section that would hold only filler.
- For a stacked PR, end the body with `---\nStacked PR:\n\n- #<num>` (or `Builds on #<num>`).
  The reference goes in the body, never the title. Each PR's body must still stand on its own.
- The title follows the subject rules: Conventional Commits, imperative sentence case, ≤ 70
  characters, no period.

**Lint.**

```bash
python3 ~/.claude/skills/commit/lint-commit-msg.py "$msgfile" --mode pr --title "<title>" --tier <tier>
```

**Apply.** Show the command to the user, and run it only if they ask:

- existing PR: `gh pr edit <num> --title "<title>" --body-file "$msgfile"`
- new PR: `gh pr create --title "<title>" --body-file "$msgfile" --base <base>`

Don't request reviewers, add labels, or change draft state unless asked.
