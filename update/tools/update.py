#!/usr/bin/env python3
"""
update.py — check the ai-skills GitHub repo for skills you don't have yet
(or that changed since you installed them), and install them.

    python tools/update.py                 # what is new / changed
    python tools/update.py --install       # fetch the new + changed ones
    python tools/update.py --json          # machine-readable
    python tools/update.py --repo owner/repo --branch main --dir ~/.claude/skills

Stdlib only (urllib, zipfile, hashlib). A "skill" is a top-level folder of
the repo that contains a SKILL.md. Change detection compares git blob SHA-1s
of every file, so it works without a git checkout and without the API's
contents endpoint.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

API = "https://api.github.com"
CONFIG = Path(__file__).resolve().parents[1] / "config.json"
SKIP_DIRS = {".git", "__pycache__", ".DS_Store", ".idea", ".vscode"}


# --------------------------------------------------------------------- helpers
def token_from_env() -> str:
    return os.environ.get("GITHUB_TOKEN", "").strip()


def get(url: str, token: str = "", raw: bool = False):
    req = urllib.request.Request(url, headers={
        "User-Agent": "ai-skills-update",
        "Accept": "application/vnd.github+json",
    })
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 403 and "rate limit" in (e.headers.get("x-ratelimit-remaining") or "") + str(e):
            sys.exit("GitHub API rate limit hit (60 requests/hour without a token).\n"
                     "  Set GITHUB_TOKEN to a token and re-run, or wait an hour.")
        if e.code == 404:
            sys.exit("Not found: %s\n  Check --repo and --branch, and that the repo is public." % url)
        sys.exit("GitHub said %s for %s" % (e.code, url))
    return data if raw else json.loads(data)


def git_blob_sha(data: bytes) -> str:
    """The SHA-1 git stores for a file — same value the GitHub tree API gives."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def tree_hash(files: dict) -> str:
    """One hash for a whole skill folder from {relpath: blob_sha}."""
    h = hashlib.sha1()
    for rel in sorted(files):
        h.update(("%s:%s\n" % (rel, files[rel])).encode())
    return h.hexdigest()


# ---------------------------------------------------------------------- remote
def remote_skills(repo: str, branch: str, token: str):
    tree = get("%s/repos/%s/git/trees/%s?recursive=1" % (API, repo, branch), token)
    if tree.get("truncated"):
        print("note: the repo tree was truncated by GitHub — very large repo", file=sys.stderr)
    blobs = {}
    for e in tree.get("tree", []):
        if e.get("type") != "blob":
            continue
        path = e["path"]
        top, _, rest = path.partition("/")
        if not rest:
            continue
        blobs.setdefault(top, {})[rest] = e["sha"]
    return {name: {"files": f, "hash": tree_hash(f)}
            for name, f in blobs.items() if "SKILL.md" in f}


# ----------------------------------------------------------------------- local
def local_skills(skills_dir: Path):
    out = {}
    if not skills_dir.is_dir():
        return out
    for child in sorted(skills_dir.iterdir()):
        if not child.is_dir() or child.name in SKIP_DIRS:
            continue
        if not (child / "SKILL.md").is_file():
            continue
        files = {}
        for p in child.rglob("*"):
            if p.is_dir() or any(part in SKIP_DIRS for part in p.parts):
                continue
            files[str(p.relative_to(child)).replace(os.sep, "/")] = git_blob_sha(p.read_bytes())
        out[child.name] = {"files": files, "hash": tree_hash(files)}
    return out


# --------------------------------------------------------------------- install
def download_zipball(repo: str, branch: str, token: str) -> zipfile.ZipFile:
    url = "https://codeload.github.com/%s/zip/refs/heads/%s" % (repo, branch)
    data = get(url, token, raw=True)
    return zipfile.ZipFile(io.BytesIO(data))


def install(skills: list, repo: str, branch: str, token: str, skills_dir: Path) -> None:
    zf = download_zipball(repo, branch, token)
    names = zf.namelist()
    root = names[0].split("/", 1)[0]          # "ai-skills-main"
    skills_dir.mkdir(parents=True, exist_ok=True)
    for skill in skills:
        prefix = "%s/%s/" % (root, skill)
        target = skills_dir / skill
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)
        n = 0
        for name in names:
            if not name.startswith(prefix) or name.endswith("/"):
                continue
            rel = name[len(prefix):]
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(name) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
            n += 1
        print("  installed %-24s %3d files -> %s" % (skill, n, target))


# ------------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser(description="Check the ai-skills repo for new or changed skills")
    ap.add_argument("--repo", default="", help="owner/name (default: config.json or devRIKU/ai-skills)")
    ap.add_argument("--branch", default="", help="branch (default: main)")
    ap.add_argument("--dir", default="", help="your skills folder (default: the folder this skill lives in)")
    ap.add_argument("--install", action="store_true", help="download the new + changed skills")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    ap.add_argument("--token", default="", help="GitHub token (or set GITHUB_TOKEN)")
    args = ap.parse_args()

    cfg = {}
    if CONFIG.is_file():
        cfg = json.loads(CONFIG.read_text())

    repo = args.repo or cfg.get("repo") or "devRIKU/ai-skills"
    branch = args.branch or cfg.get("branch") or "main"
    skills_dir = Path(args.dir or cfg.get("skills_dir") or Path(__file__).resolve().parents[1]).expanduser().resolve()
    token = args.token or token_from_env()

    remote = remote_skills(repo, branch, token)
    local = local_skills(skills_dir)

    new = sorted(set(remote) - set(local))
    changed = sorted(n for n in set(remote) & set(local) if remote[n]["hash"] != local[n]["hash"])
    same = sorted(n for n in set(remote) & set(local) if remote[n]["hash"] == local[n]["hash"])
    local_only = sorted(set(local) - set(remote))

    if args.json:
        print(json.dumps({"repo": repo, "branch": branch, "skills_dir": str(skills_dir),
                          "new": new, "changed": changed, "up_to_date": same,
                          "local_only": local_only}, indent=1))
    else:
        print("repo      %s@%s" % (repo, branch))
        print("skills in %s" % skills_dir)
        print()
        print("  NEW      %s" % (", ".join(new) if new else "-"))
        print("  CHANGED  %s" % (", ".join(changed) if changed else "-"))
        print("  CURRENT  %s" % (", ".join(same) if same else "-"))
        if local_only:
            print("  LOCAL    %s   (not in the repo)" % ", ".join(local_only))

    if args.install and (new or changed):
        print("\ninstalling %d skill(s) ..." % (len(new) + len(changed)))
        install(new + changed, repo, branch, token, skills_dir)
        print("\ndone — restart the agent so it picks up the new skills.")
    elif args.install:
        print("\nnothing to install.")
    elif new or changed:
        print("\nrun again with --install to fetch them.")


if __name__ == "__main__":
    main()
