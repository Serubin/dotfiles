# Reaching the laptop from this devbox

Use the `laptop` command to work with my laptop. It has the same username and paths (`~/Devel`, `~/claude`). `laptop --help` lists everything.

- `laptop run CMD ARG...` runs a command there, in the directory matching yours under `~` (or in `~` when you're outside it). It fails if the laptop doesn't have that directory, so pass `-C ~` when the directory doesn't matter: `laptop run -C ~ kubectl get pods`.
- For pipes, loops or nested quotes, use `laptop run -s <<'EOS'` with a bash script instead of escaping through ssh.
- `laptop push FILE...` copies to its `~/Downloads`. `laptop pull 'Downloads/*.zip'` copies back to the current directory.
- When a host is unreachable or refuses the key from here, go through the laptop: `laptop ssh HOST CMD`. Run `kubectl` there too; there is no kubeconfig here.
- `laptop open URL` opens my browser there. Sign-in links that call back to `127.0.0.1` on the devbox work.
- `laptop forward HOST:PORT` makes something only the laptop can reach available here. It runs until stopped, so run it in the background.

When a command can't connect, run `laptop status`. The tunnel reconnects by itself, usually within two minutes of the laptop being awake and online. If it stays down, ask me; don't retry in a loop or look for another route to the laptop.

The laptop is my primary personal machine. Investigate read-only unless I ask for changes there, and the usual confirmation rules apply to anything run on it.

Repos on the two machines are separate checkouts and don't sync. Check the branch and `git status` on the laptop before running anything there that deploys from a working tree.

Claude transcripts, memory and history sync every 2 minutes, and when a session ends on the laptop. `laptop sync` runs one now and waits for it.
