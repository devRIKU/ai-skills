# Troubleshooting (symptom → cause → fix)

| symptom | cause | fix |
|---|---|---|
| Shots after a time-lapse are pure white/black, odd overlays appear | virtual time jumped backwards → negative dt in the game loop | use `clock.js` as is (it keeps an offset); never reset `performance.now` to real time |
| A clip in the edit is frozen on its first frame | the static server has no HTTP Range support → Chrome can't seek large videos | serve with `scripts/serve.mjs` (render.mjs does); never `python -m http.server` |
| `page.evaluate: Execution context was destroyed` during capture | the game reloaded the page (level change, travel, save/restore) | split the shot: record until the reload, wait for the new state, record the rest |
| Footage saved into a folder literally named `…%20…` | `new URL(...).pathname` keeps URL-encoding of spaces | `fileURLToPath` (already in capture.mjs) |
| Capture waits forever / CPU at 100 % | a lock directory's parent disappeared, or a stale lock | `withLock` creates parents and expires stale locks after 9 min; delete `.trailer-gpu.lock` if a job was killed |
| FPS/timing tests disagree wildly between runs | other jobs on the GPU, laptop on battery (energy saver caps fps) | capture is immune (virtual clock), but plug the laptop in and serialize heavy jobs |
| Camera inside a building, empty map, wrong UI | shot set-up assumptions | look at `clips_sheet.png` after each batch, re-shoot |
| Voice lines overlap | real speech is longer than planned | move `start` values, `tts.py --retime` |
| Audio tag read aloud ("excited, hello…") | model doesn't support tags | use `elevenlabs/eleven-v4`/v3 for tags, or remove tags and use `instructions` (Gemini) |
| `stt_check` says a line is wrong, it sounds fine | transcriber noise | similarity ≥ 0.85 is fine; re-check once with `--model openai/gpt-audio` |
| Fonts look like Times in the render | Google Fonts blocked/offline | `document.fonts.ready` waits, but if offline download the fonts into `comp/` and use `@font-face` |
| One black frame at a cut | sections don't overlap | start each section ~0.05–0.1 s before the previous one ends |
| Subtitles duplicate a giant title | both say the same words | add the time range to `CONFIG.noSubs` |
| Edge TTS / free endpoints return "No audio received" randomly | throttling | prefer OpenRouter; if you must use them, retry with backoff and different rates |
| Final file too big for a messenger | CRF 16 master | send `"<name> (light).mp4"` (CRF 24, ~1/4 of the size) |
