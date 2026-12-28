---
name: create-verification-skill
description: Generate a repo's own verify skill, which drives the real app the way a user does (launch, health check, drive, capture evidence, clean up) with a map of its user-facing features. Works for web, CLI/TUI, desktop, API or library. Use for "/create-verification-skill", "make a verify skill for this repo", or "refresh the feature map".
argument-hint: "[repo path]"
disable-model-invocation: true
---

# Create a verification skill

This writes a skill into the target repo that launches the real app, exercises a feature the way a
user would, and captures evidence. The reader of the generated skill is an agent that opens it cold,
mid-task, and has never seen the app.

Adapted from pstack's `create-verification-skill` (MIT, see `LICENSE`).

Target: $ARGUMENTS (the current repo when empty). Follow the repo's own rules on worktrees and
commits.

## 0. Look for one that exists

Check `.claude/skills/` for a skill that already launches or verifies this app. If there is one,
extend it: run its recipe, fix the steps that no longer work, and add the features missing from its
map. Do not create a second one beside it.

## 1. Interview the repo, not the user

Answer these from the code, and ask only about what you cannot observe:

- **Surface:** what does a user touch? A web UI, CLI, TUI, desktop app, API, mobile app or library?
  Pick the primary one and note the rest.
- **Run:** how does it start locally? Prefer the repo's documented command. Note ports, env vars,
  seed data and auth.
- **Drive:** how can an agent operate it? Existing harnesses first: Playwright or Cypress specs,
  expect scripts, PTY helpers, endpoints, a debug port. Otherwise use a browser for web and
  Electron, tmux for a CLI or TUI, plain HTTP for a service, and the accessibility API or
  screenshots for a native desktop app.
- **Observe:** what evidence is there? Screenshots, transcripts, response bodies, logs, exit codes,
  database state.
- **Isolate:** can a second instance run beside the user's own (ports, data directories, profiles,
  bundle IDs)? If not, the generated skill must say so and refuse to drive the shared one.

If the checkout does not build or start, report exactly what is broken, and ask before installing
packages, running migrations or editing the app's source. A skill written against a broken base
teaches wrong steps. If a missing asset that does not matter blocks startup, the generated skill may create it, marked as scaffolding,
and remove it in cleanup.

## 2. Generate the skill

Write `.claude/skills/verify/SKILL.md`, or `.claude/skills/verify-<app>/SKILL.md` for each app when
the repo has several. The frontmatter needs a `name` that matches the folder and a `description`
that names the app, the surface and when to use it. Leave it invocable by the model. Fill every
section from what you found, with no placeholders:

- **Launch:** the exact command, and how to tell the app is usable rather than only running. It must
  work from a fresh clone and an empty data directory, including migrations and seed data. For a
  short-lived CLI, launch means build once and start each drive in its own session.
- **Doctor:** one read-only check that this instance is worth driving: process up, right build, port
  owned by this run, auth valid. Run it first whenever something looks off.
- **Drive:** real commands and selectors from this repo. Prefer stable handles (ARIA labels, data
  attributes, prompt strings, routes) over coordinates and tab order.
- **Evidence:** what to capture and where it goes. Use the real user path, not internal setters or
  test-only endpoints. Capture the action and the resulting state, check side effects (files, rows,
  messages) as well as the screen, and try one thing that should fail. Mock only at a boundary
  production already isolates. For a dry-run mode, observe what it really skips.
- **Cleanup:** stop only what this run started, by PID or handle, never by process name. Keep the
  evidence.
- **Helpers:** any script it ships is executable, and the skill shows how to call it.

Use test data and fake credentials only. The generated skill must not read or print a secret, and
must not touch production.

## 3. Seed the feature map

Create `features/README.md` beside the generated `SKILL.md`, plus one file each for the top three to
five user-facing features, taken from routes, commands, menus or docs. Follow
[`references/feature-map-example/`](references/feature-map-example/README.md). Each file uses four
H2s: `Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>` and `Gotchas`.

List every way in to a feature. A proof that drives one convenient entry point is incomplete when
the map lists others. If a journey fails because the seed data lacks something, it reports a failure
and the reason goes in `Gotchas`; never weaken the journey to make it pass.

## 4. Prove it

Run the generated skill once from its own text: launch, doctor, drive one mapped feature, capture
evidence, clean up. Then confirm the evidence is still there. Run its cleanup after every failed
attempt too. A generated skill that was never run is a draft, so say so if you could not run it.

If you proved it somewhere that differs from the real target, such as a container in place of a
fresh machine, list the setup steps still unverified.

## 5. Report

Run `git check-ignore -v <skill path>`. A global gitignore often covers `.claude/`, and then
`git status` hides the new skill and it is lost with the worktree. If it is ignored, say so and
stage it with `git add -f <skill path>`.

Give the skill's path, the feature you drove, the evidence paths, and what is unverified. Mention
that rerunning `/create-verification-skill` refreshes the map when the app changes.
