# update

Check the **devRIKU/ai-skills** GitHub repo for skills you don't have yet (or
that changed) and install them.

```bash
python tools/update.py            # NEW / CHANGED / CURRENT
python tools/update.py --install  # fetch the new + changed ones
```

No dependencies — Python 3.9+ and the standard library.

| Flag | What it does |
|---|---|
| `--repo owner/name` | another repo (default in `config.json`: `devRIKU/ai-skills`) |
| `--branch main` | another branch |
| `--dir PATH` | the skills folder to compare (default: the folder this skill is in) |
| `--json` | machine-readable output |
| `--token` | GitHub token, or set `GITHUB_TOKEN` |

**How it decides.** A skill is a top-level folder of the repo with a
`SKILL.md`. Every file is hashed the way git hashes blobs, so any change in
any file marks the skill CHANGED. With `--install` it downloads the repo
zipball and unpacks only the skills it needs — no git checkout required.

**Rate limit.** The unauthenticated GitHub API allows 60 requests an hour.
One check costs two requests. Set `GITHUB_TOKEN` if you hit the limit.

Install it next to your other skills (`~/.claude/skills/update` or
`~/.agents/skills/update`); the skills folder it checks is the one it lives
in, unless `--dir` says otherwise.
