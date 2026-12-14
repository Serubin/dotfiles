# Reaching the laptop from this devbox

`ssh laptop` opens a shell on my laptop, with the same username and paths (`~/Devel`, `~/claude`). It runs through a reverse tunnel that only exists while I run `devbox-tunnel` on the laptop.

- "Connection refused" means the tunnel is down. Ask me to start it; don't retry in a loop or look for another route to the laptop.
- The laptop is my primary personal machine. Investigate read-only unless I ask for changes there, and the usual confirmation rules apply to anything run on it.
- Claude transcripts, memory and history sync from the laptop's side: every 2 minutes, and when a session ends there. Nothing on the devbox can trigger it. A session resumed here right after leaving the laptop may be missing its last turn until the next sync.
