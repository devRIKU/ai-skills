---
name: update
description: Check the ai-skills GitHub repo (devRIKU/ai-skills) for skills you do not have yet, or that changed since you installed them, and install them. Use when the user says "update", "check for new skills", "any new skills on GitHub", "pull the latest skills", "is my skills folder current", or after a skill was pushed to the repo.
---

# update — is there anything new in the skills repo?

One command compares this computer's skills folder with the GitHub repo and
tells you what is **new**, what **changed**, and what is already **current**.

```bash
python tools/update.py            # the list
python tools/update.py --install  # fetch the new + changed ones
```

## What it does

- Reads the repo's file tree from the GitHub API (one request, no checkout).
- A **skill** is a top-level folder of the repo that contains a `SKILL.md`.
- Hashes every file the way git does (blob SHA-1), so "changed" means
  *any file in the skill changed*, not just the SKILL.md.
- Compares that with the skills folder on this computer.
- With `--install`, downloads the repo zipball and unpacks the selected
  skills into the skills folder.

## The output

```
repo      devRIKU/ai-skills@main
skills in /home/me/.claude/skills

  NEW      block-song-edit
  CHANGED  blender-3d-edit-skill
  CURRENT  cinema-song-skill, update
```

| Column | Meaning | What to do |
|---|---|---|
| **NEW** | in the repo, not on this computer | install it |
| **CHANGED** | on both, but some file differs | install to update — it replaces that folder |
| **CURRENT** | identical | nothing |
| **LOCAL** | only on this computer | left alone, never touched |

## Asking first

`--install` replaces the folder of every CHANGED skill. Show the user the
list and the names that will be replaced **before** running it; then run:

```bash
python tools/update.py --install
```

Say which skills were installed and remind them to restart the agent so the
new skills are picked up.

## Options

| Flag | What it does |
|---|---|
| `--repo owner/name` | a different repo (default from `config.json`: `devRIKU/ai-skills`) |
| `--branch main` | another branch |
| `--dir PATH` | the skills folder to compare (default: the folder this skill sits in) |
| `--json` | machine-readable output |
| `--token` | GitHub token; or set `GITHUB_TOKEN` |

## When it cannot reach GitHub

- **Rate limit** (60 requests an hour without a token): set `GITHUB_TOKEN`
  to any personal access token (no scopes needed for a public repo) and re-run.
- **404**: check the repo name and branch, and that the repo is public.
- **No network**: nothing to do offline; the skills already installed keep
  working.

## Where it looks

By default the skills folder is the parent of this skill's folder — i.e. the
folder `update/` itself was installed into (`~/.claude/skills`, `~/.agents/skills`,
or wherever the user put it). Point it elsewhere with `--dir`.

To change the repo for good, edit `config.json`:

```json
{"repo": "devRIKU/ai-skills", "branch": "main", "skills_dir": ""}
```

`skills_dir` empty means "wherever this skill is installed".
