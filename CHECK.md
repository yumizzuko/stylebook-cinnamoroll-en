# before you push: the privacy check

`tools/check_private.py` looks for things that must not become public. It
checks two places: the files that git tracks now, and every commit that your
branches and tags can reach. It stops on:

- **private paths** — a folder from someone's computer, such as a user folder
  or a home folder path
- **email addresses** — any address except GitHub noreply addresses, the
  Codebuff/Freebuff bot address, and the reserved `example.com`, `example.org`
  and `example.net` domains
- **keys and tokens** — private key blocks, secret files (`.env`, `.pem`,
  `.key`, `id_rsa` and similar), GitHub tokens and AWS access keys
- **game files** — ROMs, saves and emulator state (`.nds`, `.sav`, `.dsv`,
  `.ml1`, `.ml2`, `.xci`, `.cia`, `.3ds`, `.gba`)

## how to run it

Open Git Bash in this repository's folder and run:

```bash
python tools/check_private.py
```

Run it **before every push**. In GitHub Desktop, run it just before you press
**Push origin**. If you add new commits, run it again.

- When the repository is clean, it prints `OK: no private data found. Safe to push.` and exits with code 0.
- When it finds something, it prints `PROBLEMS FOUND` and lists the file, the commit (for history), the line and the reason. **Do not push.** Fix the file, or remove the data from history (ask for help before rewriting history), then run the check again.
- It needs Python 3 and git. It uses only the Python standard library, so there is nothing to install.
