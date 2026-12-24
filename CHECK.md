# before you push: the privacy check

`tools/check_private.py` looks for things that must not become public. It
checks two places: the files that git tracks now, and every commit that your
branches and tags can reach. It stops on:

- **private paths** — a folder from someone's computer, such as a user folder,
  a home folder, or a folder on a local disk drive (Windows drive paths are
  checked too; normal web URLs and Windows system folders are not flagged)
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

The same check also runs automatically in GitHub Actions on pushes and pull requests.

- When the repository is clean, it prints `OK: no private data found. Safe to push.` and exits with code 0.
- When it finds something, it prints `PROBLEMS FOUND` and lists the file, the commit (for history), the line and the reason. **Do not push.** Fix the file, or remove the data from history (ask for help before rewriting history), then run the check again.
- It needs Python 3 and git. It uses only the Python standard library, so there is nothing to install.

## install the hook (run the check automatically)

The hook script is `.githooks/pre-push`. It runs `tools/check_private.py` on
every `git push` (also from GitHub Desktop) and stops the push when it finds
something.

Turn it on once in each clone. Open Git Bash in the repository folder and run:

```bash
git config core.hooksPath .githooks
```

It is already turned on in the author's copies. Git does not copy hooks when
you clone, so run the command again after a fresh clone.

- If the check passes, the push continues.
- If the check finds something, the push stops and you see the list. Fix it, then push again.
- To push once without the hook (not recommended), use `git push --no-verify`.
