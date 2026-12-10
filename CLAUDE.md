# Notes for Claude

- This repo is **public**. Never commit personal info, usage/consumption
  data, or chat transcripts. The owner's private notes (usage analysis,
  manual backfill prices with sources) live in their private Miscellaneous
  repo at `~/Miscellaneous/Heating Oil Consumption/heating-oil-notes.md`;
  only the price numbers from its section 1 may be copied here.
- README.md holds the settled plan; don't re-litigate it.
- README.md "Operations" explains how runs are triggered (cron-job.org +
  backup GitHub cron), the token expiry, and the data rules. Read it first.
- Previewing the page locally: `python3 -m http.server 8765 --bind 127.0.0.1`
  in the repo, then Firefox (snap) headless screenshots. Snap Firefox can't
  read `/tmp`, so use a profile and output under `~/snap-shots-tmp`:
  `firefox --headless --no-remote --profile "$(mktemp -d -p ~/snap-shots-tmp)"
  --window-size=390,1000 --screenshot ~/snap-shots-tmp/x.png
  http://127.0.0.1:8765/#weekly`. It often captures "Loading…" before data
  arrives; retry until the PNG is larger (~45 KB+). Hashes: none = daily,
  `#weekly`, `#monthly`.
