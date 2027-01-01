"""
Voiceover through OpenRouter TTS (/api/v1/audio/speech) + subtitle timing.

  python3 tts.py script.json                 # synthesize missing lines → vo/NN.mp3, vo/subs.json
  python3 tts.py script.json --force         # re-synthesize everything
  python3 tts.py script.json --retime        # only recompute subs.json (after editing start times)

script.json:
  {
    "model": "elevenlabs/eleven-v4",          # or google/gemini-3.8-flash-tts, … (list: /api/v1/models?output_modalities=speech)
    "voice": "liam",                          # ElevenLabs: george sarah adam alice bella bill brian callum charlie chris daniel eric harry jessica laura liam lily matilda river roger will
                                              # Gemini: Puck, Kore, Charon, Fenrir, …
    "instructions": "…",                      # optional, models that support it (Gemini)
    "lines": [
      {"start": 0.6, "text": "What if you had a whole city?", "spoken": "[curious] What if you had a whole city?"},
      …
    ]
  }
`text` is what the subtitles show; `spoken` (optional) is what the voice reads — put
ElevenLabs v3/v4 audio tags there ([excited], [softly], [laughs]). Tags are NOT read
aloud by v4, but verify with stt_check.py anyway.

Key: OPENROUTER_API_KEY env, or a file named by OPENROUTER_KEY_FILE, or ./.openrouter_key.
OpenRouter returns audio only, so word timings are estimated: speech/silence is found
with ffmpeg silencedetect, then words are spread over the speech by letter count with
extra weight on punctuation. That is good enough for karaoke-style highlighting.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request


def api_key():
    k = os.environ.get('OPENROUTER_API_KEY')
    if not k and os.environ.get('OPENROUTER_KEY_FILE'):
        k = open(os.environ['OPENROUTER_KEY_FILE']).read().strip()
    if not k and os.path.exists('.openrouter_key'):
        k = open('.openrouter_key').read().strip()
    if not k:
        sys.exit('No OpenRouter key: set OPENROUTER_API_KEY or put it in ./.openrouter_key (and gitignore it).')
    return k


def synth(cfg, text, out):
    body = {'model': cfg['model'], 'input': text, 'response_format': 'mp3'}
    if cfg.get('voice'):
        body['voice'] = cfg['voice']
    if cfg.get('instructions'):
        body['instructions'] = cfg['instructions']
    if cfg.get('speed'):
        body['speed'] = cfg['speed']
    req = urllib.request.Request('https://openrouter.ai/api/v1/audio/speech', data=json.dumps(body).encode(),
                                 headers={'Authorization': f'Bearer {api_key()}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = r.read()
    if len(data) < 2000:
        raise RuntimeError(f'suspiciously short response: {data[:300]!r}')
    open(out, 'wb').write(data)


def speech_span(path):
    err = subprocess.run(['ffmpeg', '-i', path, '-af', 'silencedetect=noise=-38dB:d=0.12', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]))
    starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    sil = list(zip(starts, ends + [dur] * (len(starts) - len(ends))))
    head = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    tail = sil[-1][0] if sil and sil[-1][1] >= dur - 0.05 else dur
    inner = [(a, b) for a, b in sil if a > head + 0.05 and b < tail - 0.05]
    return dur, head, tail, inner


def word_timing(text, head, tail, inner):
    words = text.split()
    segs, cur = [], head
    for a, b in inner:
        segs.append((cur, a))
        cur = b
    segs.append((cur, tail))
    weights = [max(2, len(re.sub(r'[^\w]', '', w))) + (3 if re.search(r'[.,!?—:…]$', w) else 0) for w in words]
    total_w, total_s = sum(weights), sum(b - a for a, b in segs)

    def at(pos):  # «pure speech» position → real time, skipping pauses
        acc = 0.0
        for a, b in segs:
            if pos <= acc + (b - a):
                return a + (pos - acc)
            acc += b - a
        return segs[-1][1]

    out, acc = [], 0.0
    for w, wt in zip(words, weights):
        t0, t1 = at(acc / total_w * total_s), at((acc + wt) / total_w * total_s)
        out.append({'t': round(t0, 3), 'd': round(max(0.08, t1 - t0), 3), 'w': w})
        acc += wt
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cfg = json.load(open(sys.argv[1]))
    force, retime = '--force' in sys.argv, '--retime' in sys.argv
    os.makedirs('vo', exist_ok=True)
    lines = cfg['lines']
    subs, problems = [], 0
    for i, ln in enumerate(lines):
        out = f'vo/{i:02d}.mp3'
        if not retime and (force or not os.path.exists(out)):
            for attempt in range(4):
                try:
                    synth(cfg, ln.get('spoken', ln['text']), out)
                    break
                except Exception as e:
                    print(f'  retry {i}: {e}')
            else:
                sys.exit(f'line {i} failed')
        dur, head, tail, inner = speech_span(out)
        words = word_timing(ln['text'], head, tail, inner)
        end = ln['start'] + tail
        nxt = lines[i + 1]['start'] if i + 1 < len(lines) else cfg.get('duration', 1e9)
        flag = ''
        if end > nxt - 0.1:
            flag = f'  <-- OVERLAPS next line by {end - nxt + 0.1:.2f} s'
            problems += 1
        print(f'{i:02d} {ln["start"]:6.2f}–{end:6.2f}  speech {tail - head:4.1f} s{flag}  {ln["text"][:50]}')
        subs.append({'i': i, 'start': ln['start'], 'file': out, 'words': words})
    json.dump(subs, open('vo/subs.json', 'w'), ensure_ascii=False, indent=1)
    print(f'✓ vo/subs.json — {len(subs)} lines' + (f', {problems} overlap(s): move start times and run --retime' if problems else ''))


if __name__ == '__main__':
    main()
