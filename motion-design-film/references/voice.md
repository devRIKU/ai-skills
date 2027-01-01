# Voiceover with OpenRouter TTS

## Endpoint

`POST https://openrouter.ai/api/v1/audio/speech` (OpenAI-compatible):
`{ model, input, voice, response_format: "mp3", instructions?, speed? }` → raw audio bytes.
List current speech models: `GET https://openrouter.ai/api/v1/models?output_modalities=speech`.

| model | notes |
|---|---|
| `elevenlabs/eleven-v4` | most expressive; inline audio tags (`[excited]`, `[softly]`, `[laughs]`, `[curious]`) shape delivery and are not read aloud; voices: george, sarah, adam, alice, bella, bill, brian, callum, charlie, chris, daniel, eric, harry, jessica, laura, liam, lily, matilda, river, roger, will. Multilingual (Russian sounded natural with `liam`). |
| `google/gemini-3.8-flash-tts` (and `-lite`) | cheap, supports `instructions` (describe the read: "energetic trailer narrator, smiling"), voices like Puck, Kore, Charon, Fenrir. |
| others | Microsoft MAI-Voice, MiniMax, Fish Audio, Qwen, Deepgram… — check the list. |

Cost for a 2-minute script (~1500 characters) is a few cents.

## The key

Read from `OPENROUTER_API_KEY`, `OPENROUTER_KEY_FILE` or `./.openrouter_key`. Never echo it,
never commit it (add `.openrouter_key` to `.gitignore`). If the user asks you to find one on
their machine, search their own config/env files, validate candidates with
`GET /api/v1/key` (prints usage, not the key) and `GET /api/v1/credits`, and report only the
last 4 characters.

## Timing and subtitles

OpenRouter returns audio only. `tts.py` estimates word times: ffmpeg `silencedetect` finds
leading/trailing silence and pauses inside the line; words are spread across the speech by
letter count, punctuation adds weight. For karaoke highlighting this is indistinguishable from
real alignment. It also prints where each line really ends — if a line overlaps the next one,
move the *next* line's `start` (or the current one earlier), then `tts.py --retime`.

## Verification (do not skip)

`stt_check.py` sends each line to an audio-understanding model (`openai/gpt-audio-mini`) and
compares the transcript with the script. It catches: audio tags read aloud, swallowed words,
a wrong language or accent, a truncated file. Typical noise you can ignore: ё/е, a dropped
leading conjunction, a plural/singular slip of the *transcriber*. If in doubt, re-synthesize
just that line (delete `vo/NN.mp3`, rerun `tts.py`) and check again.

## Writing for the ear

- 2–2.5 words per second at most; short sentences; verbs first ("Build. Live. Travel.").
- Address the viewer ("you"), name concrete things they will see on screen in that moment.
- Leave silence around the big hits; let the music carry the logo slam and the montage.
- Write numbers as words if the TTS mangles digits in your language.
