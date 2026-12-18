# Reaching the devbox from this laptop

Use the `devbox` command to work with my devbox, an always-on Mac with the same username and paths (`~/Devel`, `~/claude`). `devbox --help` lists everything.

- `devbox run CMD ARG...` runs a command there, in the directory matching yours under `~` (or in `~` when you're outside it). Pass `-C ~` when the directory doesn't matter, and use `devbox run -s <<'EOS'` with a bash script for anything that needs nested quotes.
- `devbox push FILE...` copies to its `~/Downloads`. `devbox pull PATH...` copies back to the current directory.
- `devbox forward PORT` makes a dev server on the devbox available at the same port here. It runs until stopped, so run it in the background.
- When something can't connect, run `devbox status`.

Agent sessions are often running on the devbox. Don't kill processes or change a checkout there without checking what is using it.

Repos on the two machines are separate checkouts and don't sync. Claude transcripts, memory and history do, every 2 minutes; `devbox sync` runs one now.
