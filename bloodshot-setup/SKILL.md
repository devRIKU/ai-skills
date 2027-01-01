---
name: bloodshot-setup
description: Install and check the Blood compiler and the Bloodshot CLI (Anomaly's code-first film studio) on Linux x86_64 or macOS arm64 — SHA-256 verified from the official GitHub releases. Use when the user says "install bloodshot", "install the blood compiler", "set up bloodshot", or when a blood / bloodshot skill cannot find its `blood` or `bloodshot` command.
---

# bloodshot-setup — install the Blood compiler and Bloodshot

Two binaries make the `blood` and `bloodshot` skills work:

| What | Repo | Lands at |
|---|---|---|
| **Blood** compiler (0.0.30) + `blood-dev` + std store | `anomalyco/blood` | `~/.local/opt/blood-<ver>/`, linked into `~/.local/bin/blood` |
| **Bloodshot** CLI (0.1.2) + its FFmpeg libs | `anomalyco/bloodshot` | `~/.local/bin/bloodshot`, libs in `~/.local/bin/lib/bloodshot/` |

## Install

```bash
python tools/install.py            # both
python tools/install.py --check    # what is there, and does it run?
python tools/install.py --blood-only
python tools/install.py --bloodshot-only
python tools/install.py --blood-version 0.0.30 --bloodshot-version 0.1.2
```

It downloads the release tarball, checks its SHA-256 against the release's
`SHA256SUMS.txt` (Blood) or `.sha256` file (Bloodshot), extracts under
`~/.local`, and links the commands. Nothing else on the machine is touched.
Python 3.9+, standard library only.

After installing, tell the user to add `~/.local/bin` to PATH if it is not
already, and to restart the agent so the skills pick the binaries up.

## What it checks

```
  OK       blood      blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)
  OK       bloodshot  bloodshot 0.1.2
```

plus three notes that decide whether the tools will actually work:

| Note | Meaning | Fix |
|---|---|---|
| glibc older than 2.38 (Linux) | the Bloodshot CLI build needs 2.38+ | upgrade the distro, or run from a bloodshot checkout (`./scripts/bloodshot`) |
| no `clang` on PATH | `blood build` needs Clang 16+ to emit binaries | `apt install clang lld`, or `xcode-select --install` |
| `~/.local/bin` not on PATH | the shell cannot find the commands | add it to the shell profile |

## Platforms

Linux x86_64 and macOS arm64 only — the two targets the official builds
cover. The installer stops with a clear message on anything else.

## If the user wants the full Bloodshot repository

The `bloodshot` skill assumes a bloodshot checkout (`./scripts/bloodshot
setup`, `verify`, `render`, `catalog`, …). That checkout installs its own
pinned toolchain:

```bash
git clone https://github.com/anomalyco/bloodshot
cd bloodshot && ./scripts/bloodshot setup
```

The CLI installed here is the standalone build — it can render films, run
`project`, `qa`, `measure`, `sheet`, `image` and the other commands listed by
`bloodshot --help`.

## The other two skills

- **`blood`** — writing `.blood` code: syntax, packages, tests, diagnostics.
- **`bloodshot`** — making a film: scene, camera, materials, simulation,
  sound, grading, QA.

Read those after this one succeeds.
