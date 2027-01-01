# 🎬 motion-design-film — a Claude skill for motion-design films, rendered by code

Describe a product, an app, a startup, a feature launch, a research result, a school project or
just an idea — and Claude directs, scores, voices and cuts a **30–180-second motion-design film**:
kinetic typography, animated mock UI, charts, maps, people, transitions on a music grid, an
original score, an AI voiceover checked by speech-to-text, karaoke subtitles and a proper mix.
Every frame is rendered by code into an MP4. No video editor, no stock footage, no music licenses.

![frames from the example film «Orbit»](docs/showcase.jpg)

*Frames from the example film above — made entirely of motion graphics, no footage at all.*

Have a live product? The skill can also film your website, web app or browser game
**frame-perfectly** (a virtual clock makes even a heavy WebGPU game look perfectly smooth) and
cut that footage into the film.

## How it works

| step | where | what happens |
|---|---|---|
| brief & story | `SKILL.md` | one feeling, one audience; a beat sheet on a 120 BPM grid (hook → name → problem → turn → how → what → feeling → proof → growth → people → pulse → action) |
| music | `scripts/music.py` | procedural score from a section plan (intro, drops, breakdown, anthem, outro, impacts) — numpy + scipy, royalty-free by construction |
| voice | `scripts/tts.py` | OpenRouter TTS — ElevenLabs v4 with audio tags, Gemini TTS, … — word timings for subtitles, overlap warnings |
| voice QA | `scripts/stt_check.py` | every line is transcribed by an audio model and scored against the script |
| scenes | `assets/comp-template/` | a deterministic DOM motion engine + a complete 120-s film template: living gradients, kinetic type, chaos → collapse, numbered steps with skeleton UI, flipping tiles, marker highlight, odometers, growing chart, route with a rocket, network of people, beat-synced words, CTA end card |
| footage (optional) | `scripts/capture.mjs`, `scripts/clock.js` | frame-perfect capture of a live site/app/game; time-lapse; keys inside one frame; GPU lock |
| render | `scripts/render.mjs`, `scripts/serve.mjs` | frame-by-frame render in headless Chrome: contact sheet / one part / full film |
| mix & deliver | `scripts/mix.py`, `scripts/finalize.sh` | sidechain ducking, −14 LUFS, mux, a light copy for messengers, a final contact sheet |

`references/` holds the craft: **motion-design.md** (rhythm, easing, hierarchy, colour, type,
transitions that mean something, reviewing like a director), capture.md, voice.md,
troubleshooting.md. `examples/timelines/game-trailer.timeline.js` is an alternative edit built
around captured gameplay.

## Install

```bash
git clone https://github.com/artkruglov/motion-design-film ~/.claude/skills/motion-design-film
cd ~/.claude/skills/motion-design-film && npm install     # playwright-core
pip install numpy scipy                                   # for the score
# plus Google Chrome, ffmpeg, and an OpenRouter API key for the voice (optional)
```

Then ask Claude something like *"make a 2-minute motion design video about my app Orbit — calm
to-do list, here's the site"* or *«сделай классный моушн-ролик про мою идею»*.

## Try the example in a few minutes

```bash
S=~/.claude/skills/motion-design-film
mkdir /tmp/film && cd /tmp/film
python3 $S/scripts/music.py
cp $S/examples/script.example.json script.json
OPENROUTER_API_KEY=… python3 $S/scripts/tts.py script.json && python3 $S/scripts/stt_check.py script.json
cp -r $S/assets/comp-template comp
node $S/scripts/render.mjs sheet 0.5 120 2.5      # look at contact_sheet.png
node $S/scripts/render.mjs                        # ~4 min for 120 s
python3 $S/scripts/mix.py
bash $S/scripts/finalize.sh "Orbit — example film"
```

## Costs

Everything runs locally except the voice: ~1 500 characters through OpenRouter (ElevenLabs v4)
cost a few cents; the speech-to-text check costs less. A 120-s film renders in ~4 minutes on an
Apple M-series laptop.

## Русский

Скилл для Claude: делает моушн-дизайн-ролики на 30–180 секунд про что угодно — продукт,
приложение, стартап, запуск, исследование, школьный проект или просто идею. Всё рисуется
кодом, без видеоредактора.

В ролике:
- кинетическая типографика, анимированный интерфейс, графики, карты, люди, переходы в ритм музыки;
- своя музыка, без лицензий;
- голос через OpenRouter (ElevenLabs v4 или Gemini TTS), проверенный распознаванием речи;
- субтитры с подсветкой слов, сведённый звук.

Если продукт уже есть, скилл покадрово и без рывков снимет живой сайт, приложение или браузерную игру. Появился, когда папа с сыном делали трейлер своей игры для школы.

Установка — выше; дальше достаточно попросить Claude: «сделай классный моушн-ролик про мою идею».

## License

MIT — see `LICENSE`. Fonts load from Google Fonts (Unbounded, Onest — SIL OFL).
