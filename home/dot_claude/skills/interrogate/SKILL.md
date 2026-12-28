---
name: interrogate
description: Adversarial review of a change, design or plan where only findings proven by a run survive. Fresh reviewers try to break it, then every repro is rerun before it is reported. Use for "interrogate", "/interrogate", "tear this apart", "stress test this", "challenge this". For an ordinary diff review use code-review.
argument-hint: "[branch | commit range | path | plan file]"
disable-model-invocation: true
---

# Interrogate

Reviewers try to break a change or a design. A finding survives only when a run proves it.
Report the findings; do not apply fixes.

Adapted from pstack's `interrogate` (MIT, see `LICENSE`).

## Frame

The scope is what the user names: $ARGUMENTS

With nothing named, it is the branch diff from its merge base with the default branch through
the working tree, untracked files included.

Write the intent in two or three sentences of your own, from the user's message, the commits
and the PR description: what must be true when this works. Every finding is judged against it,
so ask the user when it is unclear.

## Snapshot the scope

Reviewers work in their own detached worktrees, all made from one commit:

- **A named branch, commit range or PR:** use its tip commit. Skip the snapshot command.
- **The working tree, or nothing named:** make a commit object that holds HEAD plus every
  uncommitted change. Copying files into a worktree after a reviewer has started would race it.
- **A plan or file outside the repo:** use HEAD or the snapshot, and copy the file into each
  worktree before starting its reviewer.

Before the snapshot command, run `git status --short -uall`. The command writes every untracked
file it lists into git's object store, so stop and ask if one could hold a secret. Then run this
from the repository root. It leaves the files, index and branches as they were:

```bash
GIT_INDEX_FILE=$(mktemp -u) sh -c 'git read-tree HEAD && git add -A &&
  git commit-tree "$(git write-tree)" -p HEAD -m interrogate-scope'
```

Create one worktree per reviewer under the session scratchpad:
`git worktree add --detach <scratchpad>/interrogate-<n> <commit>`.

Ignored files such as `node_modules` are not in the worktrees. Before starting the reviewers,
confirm in one worktree that the build and test commands run, and set up whatever is missing in
all of them. Ask before installing anything. If the project can't run there, tell the user instead of
fanning out.

## Fan out

Start two reviewers in one message with the Agent tool: `general-purpose`, one on `fable` and one
on `opus`. Different models miss different things. Use three only when the user asks for more.

Give each one its worktree path, the scope, the intent, the commands that build and test this
repo, and this brief. Give it no persona, no suspicions of your own, and no word about the other
reviewer, because a hint gets confirmed rather than tested.

> Break this change. Prove each finding with a run against the real code, such as a failing test,
> a repro script, or command output that shows the wrong behavior. For a design or plan, run a
> prototype or probe the current tree. Keep repros in your own worktree. Report each finding with
> a title, the exact command, the output it printed, and the output the intent requires. Leave out
> anything you did not run. That covers style, naming, structure, and risks that need a future
> change to matter. No findings is a valid result, but if something stopped you from running the
> code, say what, and do not report it as no findings.
>
> Work only inside the worktree you were given. Do not push, post, deploy, install packages
> globally, or touch live services, real credentials or user data.

## Verify

Read each repro before running it, then rerun its command yourself in that reviewer's worktree.

- Keep a finding when your run shows the failure and the failure breaks the intent.
- When the behavior might predate the change, run the repro at the merge base too, in one more
  detached worktree with the repro copied in. Never switch the user's checkout. If it also fails
  there, report it as pre-existing.
- Drop the rest, and merge findings that share a root cause.

A finding from one reviewer counts as much as one from both.

## Output

- **Intent**: the restatement.
- **Findings**: worst first. For each: the command, its output, how it breaks the intent, and
  whether one or both reviewers found it. Say "no verified findings" when none survive.
- **Dropped**: how many, and why.
- **Not covered**: anything a reviewer could not run.

Then clean up. List what is in the worktrees you created, save any repro behind a kept finding to
the session scratchpad and give its full path, and remove only those worktrees with
`git worktree remove --force <path>`.
