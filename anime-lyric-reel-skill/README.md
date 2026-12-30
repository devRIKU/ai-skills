# 🎞️ Anime Lyric Reel

> Turn any song into a vertical anime-style lyric reel: one painterly tableau per
> lyric fragment — generated with an image model — cut on the beat, with small
> warm subtitles sitting inside the letterbox bar.

An **Agent Skill** (`SKILL.md` + runnable reference code). The agent uses
`SKILL.md` as the playbook; the `scripts/` are real Python you can drive yourself.

---

## What it does

1. **Plans the edit** — splits the lyrics into 1–5 word cues, matches each one to
   a motif (eyes, flowers, rain, healing, bazaar, sky…), assigns a visual device,
   a camera move and a beat-snapped duration, and writes a full image prompt for
   every shot.
2. **Generates the frames** — one image-model call per line of `prompts.jsonl`,
   with an approved earlier frame passed back as a style/cast reference.
3. **Animates and grades** — slow push/pull/drift/sway on every still, hard cuts
   on beats, then sepia grade, bloom, grain, vignette, letterbox, subtitles,
   loudness-normalised audio, 1080×1920 H.264.
4. **Rehearses first** — `--mock` renders the entire edit with placeholder cards
   and a click track in under a minute, so timing is locked before spending any
   image generation.

---

## Folder map

```
anime-lyric-reel-skill/
├── SKILL.md                  # the agent playbook (start here)
├── README.md                 # you are here
├── requirements.txt
├── config/
│   ├── style.default.json    # palette, devices, motion, grade, subtitles
│   └── cast.default.json     # cast sheet, motif lexicon, prompt scaffold
├── scripts/
│   ├── render.py             # one-command orchestrator
│   ├── reel_plan.py          # lyrics + beats -> shot plan + prompts
│   ├── beatgrid.py           # beats, bars, energy
│   ├── lyrics.py             # .txt/.lrc/.srt/.json -> cues
│   ├── animate.py            # zoompan moves + assembly
│   ├── overlay.py            # ASS/SRT subtitles
│   ├── grade.py              # film look + audio + encode
│   ├── mock_frames.py        # instant placeholder cards
│   ├── mock_audio.py         # click track for rehearsals
│   ├── storyboard.py         # contact sheet
│   ├── check.py              # QA gate
│   ├── common.py             # helpers
│   └── quickstart.sh         # zero-config demo
├── references/
│   ├── visual_language.md    # decoding the reference look
│   ├── prompt_cookbook.md    # prompt formula + failure modes
│   ├── audio_sync.md         # beat grid, energy mapping, subtitle timing
│   └── render_pipeline.md    # ffmpeg internals, speed, troubleshooting
└── examples/
    ├── demo_lyrics.json      # original demo lyrics, beat-timed
    ├── demo_direction.json   # art-direction overrides
    ├── walkthrough.md        # end-to-end session
    └── preview/              # storyboard + short mock reel
```

---

## Install

```bash
pip install -r anime-lyric-reel-skill/requirements.txt
```

Plus **ffmpeg** on your `PATH` (`brew install ffmpeg` / `apt install ffmpeg`), or
`pip install imageio-ffmpeg` — the scripts use its bundled binary automatically.
`librosa` is optional but improves beat detection; `ffmpeg -filters | grep
subtitles` tells you whether your build can burn subtitles.

---

## Try it

```bash
# 30 seconds, no song, no image credits — hear the edit
bash anime-lyric-reel-skill/scripts/quickstart.sh
```

Or step by step:

```bash
cd anime-lyric-reel-skill

# 1. rehearse the cut (placeholder frames + click track)
python scripts/render.py --lyrics examples/demo_lyrics.json --duration 32 \
    --mock --out /tmp/rehearsal.mp4 --build /tmp/reel_build

# 2. plan against the real song
python scripts/reel_plan.py --lyrics song.lrc --audio song.mp3 --out build

# 3. generate build/frames/*.png from build/prompts.jsonl (image model)
#    ... optionally art-direct first: --direction build/direction.todo.json

# 4. check, then render
python scripts/check.py --plan build/plan.json --frames build/frames --audio song.mp3
python scripts/render.py --lyrics song.lrc --audio song.mp3 --build build \
    --out reel.mp4 --skip-plan
```

`examples/preview/` holds the storyboard and a 32-second mock reel produced from
the demo lyrics.

---

## Use it (agent)

Talk to the agent naturally:

- *"Make an anime lyric reel of this song, like these screenshots."*
- *"Turn these lyrics into illustrated scenes and cut it to the track."*
- *"Aesthetic 9:16 edit for Reels — anime frames, lyrics at the bottom."*

The agent reads `SKILL.md`, rehearses with `--mock`, art-directs
`direction.todo.json`, generates frames one shot at a time, gates with
`check.py`, and renders.

---

## Make it yours

- `config/style.default.json` — palette, device rotation, motion range, grade,
  subtitle typography, loudness.
- `config/cast.default.json` — who is on screen, the motif lexicon (words →
  objects), and the prompt scaffold every frame inherits.
- `scripts/reel_plan.py` — `STAGES`, `GESTURES`, `COMPOSITIONS` if you want new
  devices or staging.
- `config/cast.default.json → motifs` — add vocabulary in another language; the
  matcher is plain string matching, no model required.

License: inherits the repository `LICENSE`. Go make something pretty.
