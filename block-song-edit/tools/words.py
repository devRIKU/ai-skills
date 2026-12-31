"""python words.py SONG lyrics.txt [--from 33 --to 56] [--lang hi] [--model small]     the second of every sung word -> words.json next to lyrics.txt
lyrics.txt = the words exactly as they are sung, in order, every repeat written out. Needs: python check.py --words. The model (about 0.5 GB) comes on first use. A bigger one (--model medium, 1.5 GB) was not better on our test song.
Sung words are hard to hear for a machine: on a test song many words came out 0.1 to 0.5 s early. Take this as a first draft. "guess" = placed between its neighbours, set it by ear with tap.html (open it in a browser: song in, one tap per word)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env; _env.inside()
import json, re, unicodedata, difflib, numpy as np
A = []; O = {}; a = sys.argv[1:]
while a:
    x = a.pop(0)
    if x.startswith('--'): O[x[2:]] = a.pop(0) if a else ''
    else: A.append(x)
if len(A) < 2: sys.exit(__doc__)
try: from faster_whisper import WhisperModel
except ImportError: sys.exit('First run:  python check.py --words      (or set the times by hand: open tools/tap.html in a browser)')
W = open(A[1], encoding='utf-8-sig').read().split(); R = 16000; y = _env.audio(A[0], R, 1)[:, 0]; t0 = float(O.get('from', 0) or 0); t1 = float(O.get('to', 0) or len(y) / R); y = y[int(t0 * R):int(t1 * R)]
cl = lambda s: ''.join(c for c in unicodedata.normalize('NFC', s.lower()) if unicodedata.category(c)[0] in 'LMN').translate(str.maketrans('ीूँईऊ', 'िुंइउ'))
m = WhisperModel(O.get('model', 'small'), device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4); H = []
seg, _ = m.transcribe(y, language=O.get('lang', 'hi'), word_timestamps=True, initial_prompt=' '.join(W[:40]), condition_on_previous_text=False, beam_size=5, vad_filter=False)
for s in seg:
    for w in s.words or []:
        if cl(w.word): H.append((w.word.strip(), w.start, w.end))
print('heard:', ' '.join(h[0] for h in H))
# the heard words and the real words are laid beside each other, so that they fit best in order
n, k = len(W), len(H); sim = lambda p, q: difflib.SequenceMatcher(None, cl(p), cl(q)).ratio(); D = np.zeros((n + 1, k + 1)); B = np.zeros((n + 1, k + 1), int)
for i in range(1, n + 1):
    for j in range(1, k + 1):
        c = (D[i - 1, j - 1] + (lambda s: s if s > .45 else -.6)(sim(W[i - 1], H[j - 1][0])), D[i - 1, j], D[i, j - 1]); B[i, j] = int(np.argmax(c)); D[i, j] = c[B[i, j]]
T = [None] * n; i, j = n, k
while i > 0 and j > 0:
    if B[i, j] == 0: T[i - 1] = (H[j - 1][1], sim(W[i - 1], H[j - 1][0])); i -= 1; j -= 1
    elif B[i, j] == 1: i -= 1
    else: j -= 1
kn = [i for i in range(n) if T[i]]; dur = len(y) / R; out = []
if not kn: sys.exit('No word was found again. Set the times by hand with tools/tap.html')
for i in range(n):
    if T[i]: t, mk = T[i][0], 'ok' if T[i][1] > .6 else 'check'
    else:
        l = max([q for q in kn if q < i], default=None); r = min([q for q in kn if q > i], default=None)
        t = T[l][0] + (T[r][0] - T[l][0]) * (i - l) / (r - l) if l is not None and r is not None else max(0, T[r][0] - .5 * (r - i)) if r is not None else min(dur, T[l][0] + .5 * (i - l)); mk = 'guess'
    out.append(dict(t=round(float(t), 2), s=W[i], mark=mk)); print('%7.2f s  %-14s %s' % (t, W[i], '' if mk == 'ok' else mk))
o = os.path.join(os.path.dirname(os.path.abspath(A[1])), 'words.json'); json.dump(out, open(o, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Made', o, '| seconds count from', t0, 's of the song |', sum(w['mark'] == 'guess' for w in out), 'guessed of', n)
