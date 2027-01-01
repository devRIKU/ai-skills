#!/usr/bin/env python3
"""
install.py — install the Blood compiler and the Bloodshot CLI from their
GitHub releases, SHA-256 verified, and check that they run.

    python tools/install.py            # install both
    python tools/install.py --check    # what is installed, does it run?
    python tools/install.py --blood-only
    python tools/install.py --bloodshot-only

Targets: Linux x86_64 and macOS arm64 (the platforms the official builds
cover). Everything lands under ~/.local — nothing else on the machine is
touched. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

API = "https://api.github.com"
BLOOD_REPO = "anomalyco/blood"
BLOODSHOT_REPO = "anomalyco/bloodshot"
HOME = Path.home()
BIN = HOME / ".local" / "bin"
OPT = HOME / ".local" / "opt"


# --------------------------------------------------------------------- platform
def target() -> tuple[str, str]:
    """(os, arch) in the naming the releases use."""
    sysname = platform.system().lower()
    machine = platform.machine().lower()
    if sysname == "linux" and machine in ("x86_64", "amd64"):
        return "linux", "x86_64"
    if sysname == "darwin" and machine in ("arm64", "aarch64"):
        return "macos", "arm64"
    sys.exit("Bloodshot ships builds for Linux x86_64 and macOS arm64 only "
             "(this machine: %s %s)." % (platform.system(), platform.machine()))


def glibc_version():
    try:
        name, ver = platform.libc_ver()
        if name == "glibc" and ver:
            return tuple(int(x) for x in ver.split(".")[:2])
    except Exception:
        pass
    return None


# ----------------------------------------------------------------------- github
def get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "bloodshot-setup",
                                               "Accept": "application/vnd.github+json"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def release(repo: str, version: str) -> dict:
    if version and version != "latest":
        return get_json("%s/repos/%s/releases/tags/v%s" % (API, repo, version))
    return get_json("%s/repos/%s/releases/latest" % (API, repo))


def asset_url(rel: dict, name: str) -> str:
    for a in rel["assets"]:
        if a["name"] == name:
            return a["browser_download_url"]
    sys.exit("release %s has no asset %s (has: %s)"
             % (rel.get("tag_name"), name, ", ".join(a["name"] for a in rel["assets"])))


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "bloodshot-setup"})
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as fh:
        shutil.copyfileobj(r, fh)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rmtree(path: Path) -> None:
    """Remove a tree even when the archive made its files read-only."""
    if not path.exists():
        return
    for p in sorted(path.rglob("*"), reverse=True):
        try:
            p.chmod(0o700 if p.is_dir() else 0o600)
        except Exception:
            pass
    shutil.rmtree(path, ignore_errors=True)


def extract(archive: Path, dest: Path) -> None:
    """tar extract; `filter="data"` on Python 3.12+, plain extract on older."""
    with tarfile.open(archive) as tf:
        try:
            tf.extractall(dest, filter="data")
        except TypeError:
            tf.extractall(dest)


def verify(path: Path, expected: str, label: str) -> None:
    got = sha256(path)
    if got.lower() != expected.lower():
        sys.exit("checksum mismatch for %s\n  expected %s\n  got      %s" % (label, expected, got))
    print("  verified %s  sha256 %s…" % (label, got[:16]))


# ----------------------------------------------------------------------- blood
def install_blood(version: str) -> None:
    osname, arch = target()
    rel = release(BLOOD_REPO, version)
    ver = rel["tag_name"].lstrip("v")
    name = "blood-%s-%s-%s.tar.gz" % (ver, osname, "x86_64" if arch == "x86_64" else "arm64")
    sums_url = asset_url(rel, "SHA256SUMS.txt")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        print("blood %s — %s" % (ver, name))
        download(asset_url(rel, name), td / name)
        download(sums_url, td / "SHA256SUMS.txt")
        want = None
        for line in (td / "SHA256SUMS.txt").read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1].lstrip("*") == name:
                want = parts[0]
        if not want:
            sys.exit("no checksum for %s in SHA256SUMS.txt" % name)
        verify(td / name, want, name)

        dest = OPT / ("blood-" + ver)
        rmtree(dest)
        dest.mkdir(parents=True, exist_ok=True)
        extract(td / name, dest)
        for exe in ("blood", "blood-dev"):
            src = dest / exe
            if src.exists():
                src.chmod(0o755)
                link = BIN / exe
                link.parent.mkdir(parents=True, exist_ok=True)
                if link.is_symlink() or link.exists():
                    link.unlink()
                link.symlink_to(src)
        print("  installed -> %s   (bin: %s)" % (dest, BIN / "blood"))


# -------------------------------------------------------------------- bloodshot
def install_bloodshot(version: str) -> None:
    osname, arch = target()
    rel = release(BLOODSHOT_REPO, version)
    ver = rel["tag_name"].lstrip("v")
    plat = "linux-x64" if osname == "linux" else "macos-arm64"
    name = "bloodshot-%s-%s.tar.gz" % (ver, plat)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        print("bloodshot %s — %s" % (ver, name))
        download(asset_url(rel, name), td / name)
        download(asset_url(rel, name + ".sha256"), td / (name + ".sha256"))
        want = (td / (name + ".sha256")).read_text().split()[0]
        verify(td / name, want, name)

        BIN.mkdir(parents=True, exist_ok=True)
        extract(td / name, td / "x")
        src = td / "x" / "bloodshot"
        shutil.copy2(src, BIN / "bloodshot")
        (BIN / "bloodshot").chmod(0o755)
        libdir = BIN / "lib" / "bloodshot"
        libdir.mkdir(parents=True, exist_ok=True)
        for so in (td / "x" / "lib").glob("lib*"):
            shutil.copy2(so, libdir / so.name)
        print("  installed -> %s   (libs: %s)" % (BIN / "bloodshot", libdir))


# ------------------------------------------------------------------------ check
def check() -> int:
    bad = 0
    for name in ("blood", "bloodshot"):
        exe = shutil.which(name) or (BIN / name)
        if not Path(exe).exists():
            print("  MISSING  %-10s — run: python tools/install.py" % name)
            bad += 1
            continue
        try:
            out = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=60)
            line = ((out.stdout or out.stderr).strip().splitlines() or [""])[0]
            if out.returncode != 0:
                print("  BROKEN   %-10s %s" % (name, line))
                bad += 1
            else:
                print("  OK       %-10s %s" % (name, line))
        except Exception as e:
            print("  BROKEN   %-10s %s" % (name, e))
            bad += 1

    if platform.system() == "Linux":
        g = glibc_version()
        if g and g < (2, 38):
            print("  NOTE     glibc %s is older than 2.38 — the Bloodshot CLI build needs 2.38+.\n"
                  "           On Debian/Ubuntu upgrade the distro, or run Bloodshot from a\n"
                  "           bloodshot checkout (./scripts/bloodshot) instead." % ".".join(map(str, g)))
    if shutil.which("clang") is None:
        print("  NOTE     no clang on PATH — `blood build` needs Clang 16+ to emit binaries\n"
              "           (apt install clang lld | xcode-select --install).")
    if str(BIN) not in os.environ.get("PATH", "").split(":"):
        print("  NOTE     %s is not on PATH — add it to your shell profile." % BIN)
    return bad


# ------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description="Install the Blood compiler and the Bloodshot CLI")
    ap.add_argument("--check", action="store_true", help="check what is installed and does it run")
    ap.add_argument("--blood-only", action="store_true")
    ap.add_argument("--bloodshot-only", action="store_true")
    ap.add_argument("--blood-version", default="latest")
    ap.add_argument("--bloodshot-version", default="latest")
    args = ap.parse_args()

    if args.check:
        sys.exit(1 if check() else 0)

    if not args.bloodshot_only:
        install_blood(args.blood_version)
    if not args.blood_only:
        install_bloodshot(args.bloodshot_version)

    print()
    print("check:")
    check()
    print("\ndone — restart the agent so it picks up the skills.")


if __name__ == "__main__":
    main()
