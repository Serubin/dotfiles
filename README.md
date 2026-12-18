# Serubin's Dotfiles

Personal dotfiles managed with [chezmoi](https://www.chezmoi.io/). The chezmoi
source lives under [`home/`](home/) (set via [`.chezmoiroot`](.chezmoiroot));
repo tooling (this README, `Dockerfile`, `.spr.yml`) stays at the top level.

## Installation

### New machine

One command — installs chezmoi (if needed), then inits + applies:

```bash
sh -c "$(curl -fsLS https://raw.githubusercontent.com/Serubin/dotfiles/main/install.sh)"
```

Or from a local clone (`./install.sh` uses the checkout as the source):

```bash
git clone https://github.com/Serubin/dotfiles.git && dotfiles/install.sh
```

Or drive chezmoi directly without the wrapper:

```bash
sh -c "$(curl -fsLS get.chezmoi.io)" && chezmoi init --apply Serubin/dotfiles
```

`chezmoi init` prompts once for the machine environment/class (see
[Machine targeting](#machine-targeting)) and your git name/email/signingkey
(press Enter to accept defaults), clones the plugin managers, installs packages
for your OS, and writes the managed files into `$HOME`.

### Migrating an existing machine from the old GNU Stow setup

This repo previously used GNU Stow. To switch a machine over:

```bash
brew install chezmoi                                  # or: sh -c "$(curl -fsLS get.chezmoi.io)"
chezmoi init --source="$HOME/.dotfiles"               # use this checkout as the source
chezmoi diff                                          # PREVIEW every change first
chezmoi apply                                         # applies; auto-removes legacy Stow symlinks
```

The first `apply` runs a `run_once_before` hook that removes the old Stow
symlinks (only symlinks pointing into `.dotfiles`; real files are untouched).
You can also run it manually beforehand: [`scripts/uninstall-stow.sh`](scripts/uninstall-stow.sh).

> **Review the diff.** `chezmoi apply` overwrites managed paths. In particular
> `~/.claude/CLAUDE.md` may differ from the repo copy — confirm via `chezmoi diff`
> before applying.

### Supported platforms

- macOS (Homebrew)
- Debian / Ubuntu (apt; Neovim via Homebrew if present, else built from source)

Package installs use `sudo` on Linux.

## Machine targeting

Every machine resolves two facts at `chezmoi init`, persisted in the local config
(`~/.config/chezmoi/chezmoi.toml`) and used to gate config, scripts, and packages:

- **`environment`** — the trust boundary, **validated** to `personal` or `work`.
  The axis behind personal-only vs work-only gating.
- **`class`** — a free-form role tag, **not validated**. Defaults to a value
  derived from `environment` + OS, but you can override it with any string.

The four default classes are the cross-product of `environment` and OS:

|              | macOS            | Linux              |
|--------------|------------------|--------------------|
| **personal** | `personal-mac`   | `personal-server`  |
| **work**     | `work-mac`       | `work-devbox`      |

One more built-in class, `personal-devbox`, is never derived: pass it explicitly
(see [personal-devbox](#personal-devbox-remote-mac)). It is an always-on Mac reached
over SSH that runs Orca and AI tooling.

Custom classes (e.g. `homelab`, `work-ci`) are allowed — they just won't match the
default-class gates, so add your own gate for them.

### Setting it

`chezmoi init` prompts once (press Enter to accept the derived class default). To
answer non-interactively — scripted installs, CI, `curl | sh`:

```bash
DOTFILES_ENV=work chezmoi init --apply                          # environment only
DOTFILES_ENV=work DOTFILES_CLASS=work-ci chezmoi init --apply   # custom class
./install.sh --env work                                         # bootstrap wrapper
./install.sh --env work --class work-ci                         # env + custom class
```

`install.sh` also accepts `--env`/`--class` as `--env=work`, and a bare
`personal`/`work` positional still works as an `--env` shorthand.

To change a machine later, edit `[data]` in `~/.config/chezmoi/chezmoi.toml`
(`environment` / `class`) and `chezmoi apply`, or re-init. Both values are exported
into your shell as `$DOTFILES_ENV` / `$DOTFILES_CLASS` (via `~/.zsh/zz-env`), so
scripts and interactive config can branch on them.

> **Existing machines:** a machine initialized before this feature has no
> `environment`/`class` in its config. Run `chezmoi init` once (git identity is
> remembered; you'll only be asked the new prompts) to populate them before the
> next `chezmoi apply`.

### Feature matrix

Hand-maintained — keep in sync with the gating logic.

| Feature | personal-mac | personal-devbox | personal-server | work-mac | work-devbox |
|---|:---:|:---:|:---:|:---:|:---:|
| Core: zsh, git, tmux, Neovim | ✅ | ✅ | ✅ | ✅ | ✅ |
| Homebrew base packages | ✅ | ✅ | — | ✅ | — |
| yabai + skhd (config + install) | ✅ | — | — | ✅ | — |
| `~/.local/bin` on PATH | ✅ | ✅ | ✅ | ✅ | ✅ |
| Homebrew on PATH before `~/.zsh/*` (`~/.zprofile`) | ✅ | ✅ | opt-in | ✅ | opt-in |
| Per-class packages (`run_once_after_21`) | — | ✅ | — | opt-in | opt-in |
| `/etc/zsh` startup-cost optimization (`apply-etc-zsh-perf.sh`) | — | — | — | — | ✅ |
| `example-work-mac` script | — | — | — | ✅ | — |
| `example-work-devbox` script | — | — | — | — | ✅ |
| Claude session state synced with the devbox (launchd agent) | ✅ | — | — | — | — |
| `laptop` / `devbox` commands to work with the other machine | ✅ | ✅ | — | — | — |
| Reverse SSH tunnel from the devbox (launchd agent) | ✅ | — | — | — | — |
| Orca kept running (launchd agent) | — | ✅ | — | — | — |
| Never sleep + Spotlight off (`pmset`, `mdutil`) | — | ✅ | — | — | — |
| Hourly `sr gc` (Overseer build-output gc) | — | ✅ | — | — | ✅ |

### Adding a class-gated file or script

Drop the file in the chezmoi source (e.g. `home/dot_local/bin/executable_foo`
→ `~/.local/bin/foo`), then gate it in [`home/.chezmoiignore`](home/.chezmoiignore)
at whichever level fits — patterns match target paths and can branch on any
`[data]` value:

```gotemplate
{{ if ne .chezmoi.os "darwin" }}.config/yabai{{ end }}    # by OS  (any mac)
{{ if ne .environment "work" }}.local/bin/vpn{{ end }}    # by environment
{{ if ne .class "work-mac" }}.local/bin/foo{{ end }}      # by exact class tag
```

For per-machine *shell* config, add it to
[`home/dot_zsh/zz-env.tmpl`](home/dot_zsh/zz-env.tmpl) (which branches on `.class`)
rather than ignore-gating a sourced file: `.chezmoiignore` never removes an
already-applied file, so a reclassified machine would keep sourcing a stale one.

### personal-devbox (remote Mac)

An always-on Mac (e.g. a Mac mini) that you reach over SSH to run Orca and AI tooling.
It is the personal counterpart of `work-devbox` without the Coder workarounds: the
machine keeps its disk across reboots, so there is no `~/personalize` boot script and
root-owned settings are applied once by chezmoi.

What the class does:

- **Fewer background apps.** It skips yabai, skhd and borders (packages and config).
- **Packages** (`run_once_after_21`): `spr`, `jj`, `mosh`, `glow`, `sccache` and the
  `claude-code@latest` cask.
- **Orca stays up.** The `net.serubin.orca-keepalive` agent runs
  `~/.local/bin/orca-keepalive` at GUI login and then every minute. If Orca isn't
  running, it reopens it with `open -g`. It does nothing when Orca.app isn't installed
  or while Squirrel's `ShipIt` is installing an update. It checks instead of supervising
  Orca directly because Orca allows only one instance: a launchd-spawned copy would quit
  at once whenever Orca was already running from Finder, a login restore or an update.
  Quitting Orca therefore only lasts up to a minute. To keep it down, run
  `launchctl bootout gui/$(id -u)/net.serubin.orca-keepalive` or turn the agent off in
  Login Items.
- **Overseer gc.** `net.serubin.sr-gc` runs `~/.local/bin/sr gc --all --parked` hourly
  at :17, and does nothing if `sr` is not installed.
- **System settings** (`run_onchange_after_31`, via `sudo`):
  `pmset -a sleep 0 disksleep 0 autorestart 1 womp 1`, `pmset -a disablesleep 1` and
  `mdutil -a -i off`. It warns when FileVault is off. `disablesleep` is an undocumented
  setting, and it is the only one that keeps a MacBook awake with the lid closed and no
  external display. With the lid shut the laptop cools worse, so keep it on power and
  somewhere with airflow. Run `sudo pmset -a disablesleep 0` before packing it in a bag;
  otherwise it stays awake in there and heats up.

Setup:

1. Turn on Remote Login and set up SSH access. This repo does not manage sshd.
2. Turn on FileVault. Orca needs a logged-in GUI session, so after a reboot someone has
   to unlock the disk: at the console, or over SSH on macOS 26+. For a planned reboot,
   `sudo fdesetup authrestart` unlocks and logs in for you. Check that an SSH unlock
   leaves you with a GUI login and not just the login window; if it doesn't, log in
   once over Screen Sharing.
3. Install Orca.app from its release DMG. The Homebrew `orca` cask is an unrelated
   plotly tool. Orca updates itself after that.
4. Run `./install.sh --env personal --class personal-devbox` (or
   `DOTFILES_ENV=personal DOTFILES_CLASS=personal-devbox chezmoi init --apply`) while you
   are logged in to the GUI, because `launchctl bootstrap gui/<uid>` needs that session.

The agent loader (`run_onchange_after_50`) runs after every other apply step. It fails
the apply when there is no GUI login or an agent doesn't load, so the next apply
retries. An agent you've turned off in Login Items is left off. The system script
retries the same way when `pmset` or `mdutil` fails.

### Laptop and devbox commands

`laptop` on the personal-devbox and `devbox` on the personal-mac are the same script
(`~/.local/bin/peer-host`). Each one works with the other machine:

```bash
laptop run kubectl get pods            # login PATH, ssh-agent and the matching directory
laptop run -c 'git log | head'         # a bash one-liner; -s reads a script from stdin
laptop ssh some-host uptime            # ssh onward with the laptop's keys and network
laptop push report.zip                 # to ~/Downloads, or -d DIR
laptop pull 'Downloads/*.xip'          # to the current directory, or -d DIR
laptop open http://localhost:3000      # opens there, with the port forwarded back here
laptop forward 10.0.0.5:6443           # reach it from here through the laptop
laptop sync                            # run the Claude session sync now
laptop status
```

`push` and `pull` refuse to replace existing files without `-f`. `status` also tests each
`NAME HOST PORT` line in `~/.config/peer-host/checks` on the other machine, if it exists.

The devbox reaches the laptop through a reverse tunnel. The `net.serubin.devbox-tunnel`
agent on the laptop runs a separate sshd on `127.0.0.1:2200` and forwards the devbox's
`127.0.0.1:2222` to it, retrying every 30 seconds while disconnected. It works only while
the laptop is awake. That sshd allows `ssh -L` through the laptop and refuses `ssh -R`.

The agent loader (`run_after_52`) restarts the tunnel when its files change, or when the
agent isn't loaded. It restarts in the background, because an apply started from the devbox
arrives through that same tunnel.

Keys and `~/.ssh/config` are not managed here. To pair two machines:

1. On the laptop, add a `devbox` host to `~/.ssh/config`.
2. On the devbox, create a key with
   `ssh-keygen -t mldsa44-ed25519 -f ~/.ssh/id_mldsa44_laptop`, and add its public half to
   `~/.config/devbox-sshd/authorized_keys` on the laptop, prefixed with
   `from="127.0.0.1,::1",no-agent-forwarding,no-X11-forwarding`.
3. On the devbox, add this to `~/.ssh/config`. The timeouts stop a half-dead tunnel from
   hanging plain `ssh laptop`:

   ```
   Host laptop
     HostName 127.0.0.1
     Port 2222
     HostKeyAlias laptop
     IdentityFile ~/.ssh/id_mldsa44_laptop
     IdentitiesOnly yes
     ConnectTimeout 10
     ServerAliveInterval 15
     ServerAliveCountMax 4
   ```

### Claude session sync (personal-mac)

The `net.serubin.claude-devbox-sync` agent runs `~/.local/bin/claude-devbox-sync` every
2 minutes, and on every Claude session end. It uses Unison to sync `projects`, `plans`,
`file-history` and `paste-cache` under `~/.claude` with the `devbox` SSH host, then
union-merges `history.jsonl`. Both machines need `unison` and `rsync` from Homebrew, and
the same Unison version.

When both sides change a file, the sync resolves it in this order:

- `file-history/*/starter.json`: the newer copy wins. It is per-session state that only
  diverges when one session is open on both machines.
- Only mode or mtime changed on both sides: the devbox copy gets the laptop's mode. The
  contents are identical and never copied.
- Transcripts (`*.jsonl`, `*.jsonl.record` under `projects`) are append-only, so their
  lines are union-merged.
- Any other text file of 64 KiB or less goes to `claude-conflict-merge`. It runs
  `claude -p` on Sonnet with no tools, no settings, hooks or MCP servers, and no saved
  session. The size limit is what bounds one call's cost; the $0.50 budget is only
  checked after it. The merge is rejected unless it uses only lines from the two
  copies, keeps every line both copies share, and repeats no line more often than either
  copy does. So text inside a synced file can't get Claude to write anything
  new or drop what both copies share, though it can still drop lines only one copy
  added. A run makes at most 5 Claude calls; the rest wait for the next run. Each
  pair of versions gets one paid try. The two originals
  and the merge are kept for 30 days in
  `~/.local/state/claude-devbox-sync/claude-merges`.

Each merged file is swapped in on both machines with a compare-and-swap, so a session
that writes during the merge wins and the next run tries again. Anything still unresolved
goes to `~/.local/state/claude-devbox-sync/conflicts.log` and raises a notification, once
per new set of conflicts.

## Day-to-day workflow

chezmoi manages **copies**, not symlinks — editing `~/.zshrc` directly does *not*
update the repo. Instead:

```bash
chezmoi edit ~/.zshrc        # edit the source for a file, then apply
chezmoi apply                # write pending changes into $HOME
chezmoi diff                 # preview pending changes
chezmoi cd                   # drop into the source dir (home/) to edit/commit
chezmoi re-add               # pull live edits of already-managed files back into the source
chezmoi update               # git pull the source + apply
```

## What's included

| Tool | Target | Description |
|------|--------|-------------|
| Git | `~/.config/git/{config,ignore}`, `~/.gitconfig_local` | Aliases, templated identity, global ignore, `gh` credential helper, machine-local overrides |
| Zsh | `~/.zshrc`, `~/.zshenv`, `~/.zsh/` | Modular config, zinit plugins, custom prompt |
| tmux | `~/.tmux.conf` | 256-color, TPM plugins, session restore |
| Neovim | `~/.config/nvim/` | Lua config with lazy.nvim |
| Claude Code | `~/.claude/` (curated) + `~/.claude-{personal,work}` | CLAUDE.md, settings.json, statusline, skills, plugin config; two logins via `claude --work` / `--personal` |
| yabai + skhd | `~/.config/{yabai,skhd}` | macOS tiling WM + hotkey daemon (macs only) |

## Repository layout

```
.dotfiles/
├── .chezmoiroot                      # → home   (chezmoi source root)
├── home/
│   ├── .chezmoi.toml.tmpl            # init prompts (environment/class + git identity)
│   ├── .chezmoiignore                # runtime/secret paths chezmoi must not manage
│   ├── .chezmoiexternal.toml.tmpl    # zinit, tpm, gitstatus (cloned & auto-updated)
│   ├── .chezmoiscripts/
│   │   ├── run_once_before_10-uninstall-stow.sh
│   │   ├── run_once_before_20-install-packages.sh.tmpl      # base tools (incl. gh) BEFORE configs render
│   │   ├── run_once_after_15-migrate-git-xdg.sh            # one-time: drop legacy ~/.gitconfig
│   │   ├── run_once_before_17-share-claude-session-state.sh # one-time: fold per-account state back into ~/.claude
│   │   └── run_once_after_21-install-env-packages.sh.tmpl  # per-class packages
│   ├── dot_zshenv  dot_zshrc  dot_zprofile.tmpl
│   ├── dot_zsh/                      # 00-os executable_02-zinit alias env function promptrc zz-env prompt/
│   ├── .chezmoiremove                # targets to delete on apply (e.g. retired ~/.zsh files)
│   ├── dot_local/bin/               # → ~/.local/bin (on PATH); class-gated scripts
│   ├── dot_tmux.conf
│   ├── create_dot_custom             # ~/.custom (created once, never overwritten)
│   ├── create_dot_gitconfig_local    # ~/.gitconfig_local (created once; machine-local git overrides)
│   ├── dot_config/git/               # → ~/.config/git/{config.tmpl,ignore} (XDG git config)
│   ├── dot_config/nvim/
│   ├── .chezmoitemplates/            # shared template bodies (claude-settings-merge.py)
│   ├── dot_claude/                   # CURATED shared root: CLAUDE.md, settings.json, statusline, hooks, skills/, plugins/*.json
│   └── dot_claude-{personal,work}/   # per-login dirs; symlink into dot_claude for everything but auth
├── scripts/
│   ├── uninstall-stow.sh             # remove legacy Stow symlinks (manual)
│   └── docker-test.sh                # → `dotfiles-test` in the container: apply + login zsh
├── Dockerfile  docker-compose.yml    # Debian test harness (non-root sudo user)
├── LICENSE  .spr.yml  README.md
```

## How it works

- **Source naming.** chezmoi maps source names to targets: `dot_` → `.`,
  `executable_` → `+x`, `create_` → create-if-absent, `private_` → `0600`,
  `*.tmpl` → Go-templated. OS differences are handled by templates
  (`.chezmoi.os`, `.chezmoi.osRelease.id`).
- **Externals.** zinit, tpm, and (on Linux) gitstatus are declared in
  `.chezmoiexternal.toml.tmpl` as `git-repo` externals — chezmoi clones them and
  keeps them updated. macOS gets gitstatus via Homebrew. *Cloning only installs
  the managers:* zinit auto-installs its plugins on first interactive shell; for
  tmux run `prefix + I` once.
- **Package installs.** `run_once_before_20-install-packages.sh.tmpl` installs
  base packages per-OS (Homebrew / apt); `run_once_after_21-install-env-packages`
  adds per-class packages. Each re-runs only if its rendered content changes. The
  base install is a `run_before_` hook so its tools exist before configs render —
  e.g. gh must be present for the git template's `lookPath "gh"` credential-helper
  block to render on the first apply, so a single apply converges.
- **Machine targeting.** `environment` (personal/work) and `class` are set at init
  and gate templates, `.chezmoiignore`, and the package scripts — see
  [Machine targeting](#machine-targeting).

## Tool details

### Git

- Aliases: `g s` (status), `g l` (pretty graph log), `g ap` (add -p), `g co`
  (checkout), `g br` (branch), plus `lg`, `ll`, `lm`, `su`, `reorder`, `contrib`.
- Identity (name/email/signingkey) is templated and prompted once on
  `chezmoi init`. No name or address is hardcoded in the repo, so fill them in when
  prompted (values persist afterward).
- **GPG commit signing** is enabled automatically when you provide a signingkey at
  init (`[commit] gpgsign = true`); leave the signingkey blank to keep it off.
- `pull.rebase = true`, `rebase.autoStash = true`.
- Editor set to `nvim`.

### Zsh

`.zshrc` sources every file in `~/.zsh/` in lexicographic order (`00-os`,
`02-zinit`, `alias`, `env`, `function`, `promptrc`, …) for interactive shells only,
making it easy to add or reorder config. `~/.zprofile` (`dot_zprofile.tmpl`) runs
before that, for every login shell — that's where Homebrew lands on `PATH`:
prepended along with GNU coreutils on macOS, appended on Linux where linuxbrew is
present. The asymmetry is forced, not stylistic: on the Debian devbox
`/etc/zsh/zshrc` re-sources `/etc/zsh/zprofile.d/*sh*` (rust, nvm, goenv, pyenv,
spark, …) *after* `~/.zprofile`, so nothing `~/.zprofile` prepends can hold the
front. Appending is enough for what's actually needed — `02-zinit` gates `deja` on
`${commands[deja]}`, which only requires the binary to be findable — and it keeps
brew from displacing the system toolchain in the non-interactive login shells that
never reach `/etc/zshrc` or `~/.zsh/*`. `.zshrc` then has the last word for
interactive shells: it moves Homebrew to the front of `PATH` and collapses any
duplicate entries left behind by scalar `PATH=…` assignments.

**Plugins** (via [zinit](https://github.com/zdharma-continuum/zinit)):
- `zsh-syntax-highlighting` — command highlighting
- `zsh-jump-target` — quick directory jumping
- `dircolors-solarized` — solarized color scheme for `ls`

Inline suggestions come from [deja](https://github.com/Giammarco-Ferranti/deja)
— predictive ghost-text autosuggestions (replaces `zsh-autosuggestions`).
It's a standalone Go binary + daemon, initialized in `02-zinit`, not a zinit
plugin. On Debian/Ubuntu it comes from Homebrew when brew is available
(`brew install serubin/tap/deja`, the canary build as a checksum-verified prebuilt
binary), falling back to upstream's prebuilt release into `~/.local/bin` on brew-less
boxes — the difference is which release you get, canary or upstream, not prebuilt versus
source. Both are spelled `deja`, so the source is the tap, not the name. On work-devbox the
brew prefix is wiped by a host restart, so `~/personalize` reinstalls it each boot.

The prompt is a custom theme powered by
[gitstatus](https://github.com/romkatv/gitstatus) for fast git status.

**Startup cost on work-devbox.** The Coder base image initializes goenv, pyenv and nvm
eagerly in `/etc/zsh/zprofile.d`, and `/etc/zsh/zshrc` re-sources that whole directory
even for login shells, which `/etc/zprofile` has already done. That was ~874ms of a
~1018ms tmux pane. `~/.local/bin/apply-etc-zsh-perf.sh`, run at startup by
`~/personalize` (root-owned `/etc` does not survive a host restart), regenerates those
snippets with each tool's init output *cached* rather than re-derived per shell, taking a
pane to ~150ms. Two behavior changes follow from it:

- `goenv rehash` is manual — run it after installing a new Go version.
- `nvm` loads lazily, so its first call in a shell pays ~250ms. `node`, `npm`, `npx` and
  the nvm-installed `claude` stay on `PATH` regardless.

Every step is guarded on the image's current content and validated afterward by
re-deriving the full command-resolution map, so an image change or an unexpected `PATH`
effect restores `/etc` instead of leaving a broken shell. Re-run it by hand after
switching a Go/Python/node version, since the selected versions are baked in.

**Notable aliases**: `vim` → `nvim`, `cd` → `cdls` (auto-`ls` after cd), `_` →
`sudo`, `cm` → `chezmoi`, `extract` → `aunpack`. Named directories (`hash -d`) give
`cd ~dotfiles` plus work-gated shortcuts to the `~/lwcode` checkouts; the prompt still
shows real paths.

**Customization**: Add personal/private overrides to `~/.custom` (sourced at the
end of `.zshrc`). chezmoi creates it once from a template (`create_dot_custom`)
and never overwrites it.

See [`home/dot_zsh/README.md`](home/dot_zsh/README.md) for the full breakdown
(per-file structure, functions, and the complete alias reference).

### tmux

- 256-color terminal with a blue status bar
- 1-based window/pane indexing
- `prefix + \` / `prefix + -` for horizontal/vertical splits (preserves the
  working directory)
- Session auto-save every 5 minutes and auto-restore on start

**Plugins** (via [TPM](https://github.com/tmux-plugins/tpm)):
- `tmux-sensible` — sensible defaults
- `tmux-prefix-highlight` — visual prefix indicator
- `tmux-resurrect` — session save/restore
- `tmux-continuum` — automatic session saving

TPM itself is cloned by chezmoi (external); run `prefix + I` once to install the
plugins.

### Neovim

Lua-based configuration on [LazyVim](https://www.lazyvim.org/) using
[lazy.nvim](https://github.com/folke/lazy.nvim) for plugin management. Plugin
versions are intentionally **unpinned** (`lazy-lock.json` is not managed).

**Plugins**:
- `neo-tree` — file explorer
- `solarized` — color scheme
- `blink` — completion
- `better-whitespace` — trailing whitespace highlighting
- `snacks` — UI utilities / picker

See [`home/dot_config/nvim/README.md`](home/dot_config/nvim/README.md) for the
full breakdown (options, keymaps, per-plugin notes, autocommands).

### Claude Code

Only curated config is managed — `CLAUDE.md`, `settings.json`,
`statusline-command.sh`, `check-comment-length.py`, `skills/`, and
`plugins/blocklist.json`. Everything else (sessions, projects, history, caches,
`settings.local.json`, credentials) is left untouched.

`check-comment-length.py` is a `PostToolUse` hook on `Edit`/`Write`: it flags comment
runs longer than the two lines CLAUDE.md allows, scoped to the lines an edit actually
added, with file headers and doc comments exempt. It carries comment syntax for code
files only, so documents — `.md` and the like — are never inspected. `hooks` lives in the
merge script's `FORCE` block, so the repo owns the hook list and a live `/hooks` edit does
not survive the next `apply`.

**Private skills and agents.** Skills and subagents that shouldn't be public live in a
separate private repo laid out as `skills/<name>/SKILL.md` and `agents/<name>.md`. Each
machine opts in on its own:
`chezmoi init` asks for the repo's SSH URL (or set `DOTFILES_CLAUDE_SKILLS_REPO`), and
leaving it blank turns the feature off. On a machine set up before this existed, re-run
`chezmoi init` to get the prompt. The URL is stored only in that machine's
`~/.config/chezmoi/chezmoi.toml`, never in this repo.

On every `apply`, `run_after_40-link-claude-private-skills.sh` calls
`~/.local/bin/claude-skills-sync`, which:

- clones the repo to `~/.local/share/claude-skills-private` if it isn't there yet;
- symlinks each skill into `~/.claude/skills/<name>` and each agent into
  `~/.claude/agents/<name>.md` (both logins see them through the shared dirs);
- refuses to replace anything that isn't already one of its own links, so a private
  skill can't shadow a public one like `commit`;
- removes links whose skill or agent was deleted. It removes all of its links when the URL is
  blank, or when the clone no longer tracks the configured URL (repointing the URL
  unloads the old repo).

A failed clone or pull only prints a warning, so a machine without the SSH key still
applies everything else.

Updates are deliberate: `apply` never pulls. Run `claude-skills-sync --pull` to
fast-forward and relink. The clone is a normal checkout, so author skills there,
then commit and push.

> **Trust:** the `claude` wrapper runs with `--dangerously-skip-permissions`, so anything
> pulled from that repo becomes instructions, and possibly scripts, that run without a
> prompt. Treat the repo, and the GitHub account behind it, as code execution on every
> opted-in machine: keep 2FA and branch protection on.

> **Don't leak names:** never `chezmoi add` a linked private skill. That commits a
> `symlink_` entry naming it in this public repo. Use placeholders, not real repo or skill
> names, in anything committed here.

**Two logins on one machine.** Claude Code keys its entire identity — auth,
`.claude.json`, projects, history — off `CLAUDE_CONFIG_DIR`, so a second account needs a
second directory. `~/.claude` stays the one store and each account dir symlinks into it,
so switching accounts does not fork your conversations:

```
~/.claude/            everything: CLAUDE.md, skills/, agents/, settings*.json, statusline,
                      projects/ (incl. per-project memory/), sessions/, history.jsonl,
                      plans/, tasks/, teams/, file-history/, paste-cache/, …
~/.claude-personal/   ─┐ all of the above are symlinks back into ~/.claude; only
~/.claude-work/       ─┘ .claude.json, credentials and the org-pushed
                         policy-limits.json / remote-settings.json are per-account
```

Sharing `projects/` is what makes `-c` and `--resume` reach a conversation from either
login, and it carries `memory/` with it. `.claude.json` is the one piece that cannot be
shared: it fuses `oauthAccount` with the project list, so linking it would collapse the
account distinction.

> **Caveat:** only one account can be signed in at a time. The macOS Keychain entry is
> shared across config dirs for writes, so a `/login` on one account signs the other out.
> The split gives you two settings profiles and one shared history, not two concurrent
> sessions.

> **Caveat:** Claude Code rewrites `settings.json` on `/config`, `/model` and `/theme`. If
> it ever does so atomically it will replace the symlink with a real file; `chezmoi apply`
> puts the link back, but a toggle made in between is lost.

`~/.zsh/zz-env` exports `CLAUDE_CONFIG_DIR=~/.claude-$DOTFILES_ENV`, so the machine's
`environment` picks the default account and anything launched from the shell agrees with
it. The `claude` wrapper in `~/.zsh/function` overrides that per invocation:

```zsh
claude                    # the machine default
claude --work -c          # work account, --work eaten, -c passed through
claude --personal --model opus "…"
```

It also adds `--dangerously-skip-permissions` by default, skipping that for subcommands
(`claude mcp list`) and whenever you pass your own `--permission-mode`.

> **Caveat:** anything started *without* the shell — a GUI-launched editor, cron — still
> resolves `~/.claude` and its own `~/.claude.json`, so it keeps working but accumulates a
> second, separate history. `launchctl setenv CLAUDE_CONFIG_DIR …` would close that gap on
> macOS if it ever matters.

> **Caveat:** `plugins/blocklist.json` carries an app-maintained `fetchedAt` field
> that Claude Code rewrites, so `chezmoi status` may show it as drifted and `apply`
> reverts it. Its blocked-plugin entries are worth tracking anyway.
> `plugins/known_marketplaces.json` is deliberately *not* managed: on top of a
> `lastUpdated` stamp it records each marketplace's clone path, which is absolute
> and per-machine, making it generated state rather than config.

## Docker testing (Debian)

Spins up a Debian container as a **non-root user with passwordless sudo** (so the
`sudo` package installs are actually exercised) with the repo mounted read-only at
`/workspace`.

```bash
docker compose up -d --build
docker compose exec debian dotfiles-test   # bootstrap (prompts) + drop into login zsh
# or, without applying:
docker compose exec debian zsh
```

`dotfiles-test` runs `chezmoi init --apply` against the mounted source and drops
you into the configured login zsh; it's idempotent, so re-running is a fast
re-apply. Seed the env/class prompts non-interactively via the commented
`environment:` block in `docker-compose.yml` (or `DOTFILES_ENV=… DOTFILES_CLASS=…
docker compose exec debian dotfiles-test`).

> **Neovim caveat:** the image pre-installs Debian's `nvim` so the harness skips
> the multi-minute from-source build (`run_once_before_20`). That apt build is
> older than what a real machine gets; it's fine for testing the dotfiles config,
> but to exercise the source-build path, drop `neovim` from the `Dockerfile`.

## License

MIT — see [LICENSE](LICENSE).
