# bloodshot-setup

Install the **Blood** compiler and the **Bloodshot** CLI on Linux x86_64 or
macOS arm64, SHA-256 verified from the official GitHub releases.

No compiler or binary lives in this skill — it always downloads the latest
release, so a new release is one re-run away.

```bash
python tools/install.py            # install both
python tools/install.py --check    # verify
```

| Command | What it installs |
|---|---|
| `python tools/install.py` | latest Blood compiler + std store, latest Bloodshot CLI |
| `--blood-only` / `--bloodshot-only` | just one of them |
| `--blood-version X --bloodshot-version Y` | pin a version (default: latest) |

Everything goes under `~/.local`:

```
~/.local/bin/blood -> ~/.local/opt/blood-0.0.30/blood
~/.local/bin/blood-dev
~/.local/bin/bloodshot
~/.local/bin/lib/bloodshot/libavcodec.so.62 ...
```

**Needs** Python 3.9+ (stdlib only), and for building Blood programs a
Clang 16+ on PATH (`apt install clang lld`, or `xcode-select --install`).
The Bloodshot CLI build needs glibc 2.38+ on Linux.

**Companion skills** (bundled in the same repo): `blood` (the language) and
`bloodshot` (the film studio).

Sources: https://github.com/anomalyco/blood · https://github.com/anomalyco/bloodshot
