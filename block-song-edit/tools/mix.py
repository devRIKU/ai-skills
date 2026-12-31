"""python mix.py FILM SONG [--from 33.0] [--fx 0.5]     song (from this second) + soft effects on every word and scene change -> FILM/out/mix.wav
--fx 0 = only the song. The effects come by themselves from the film (FILM/cues.json is written new each time). Then render preview or final again: the picture pieces are kept."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env; _env.inside()
import json, subprocess, glob, numpy as np
A = []; O = {}; a = sys.argv[1:]
while a:
    x = a.pop(0)
    if x.startswith('--'): O[x[2:]] = a.pop(0) if a else ''
    else: A.append(x)
if len(A) < 2: sys.exit(__doc__)
D, SONG = os.path.abspath(A[0]), A[1]; SONG = SONG if os.path.exists(SONG) else os.path.join(D, 'song', SONG); R = 48000
if subprocess.run([sys.executable, os.path.join(_env.SKILL, 'tools', 'render.py'), D, 'cues']).returncode: sys.exit(1)
C = json.load(open(os.path.join(D, 'cues.json'), encoding='utf-8')); N = int(C['dur'] * R); fx = np.zeros((N + R * 3, 2)); rg = np.random.default_rng(7)
db = lambda v: 10 ** (v / 20)
S = {}
for f in glob.glob(os.path.join(_env.SKILL, 'sounds', '*.ogg')):
    y = _env.audio(f); pk = np.abs(y).max(); S.setdefault(os.path.basename(f).rsplit('_', 1)[0], []).append(y / (pk or 1))
def put(y, t, g, pan=0.):
    y = y if y.ndim == 2 else np.stack([y, y], 1); i = int(t * R); j = max(0, -i); i = max(0, i); y = y[j:j + len(fx) - i] * db(g) * np.array([min(1, 1 - pan), min(1, 1 + pan)]); fx[i:i + len(y)] += y
def hit(name, t, g, pan=0., speed=1.):
    L = S.get(name)
    if not L: return
    y = L[int(rg.integers(len(L)))]; sp = speed * rg.uniform(.94, 1.06); n = int(len(y) / sp); x = np.arange(n) * sp; y = np.stack([np.interp(x, np.arange(len(y)), y[:, k]) for k in (0, 1)], 1); put(y, t - np.abs(y).max(1).argmax() / R, g, pan)
def band(n, f):
    """noise whose middle frequency follows the curve f (Hz per sample): a soft state-variable filter in blocks"""
    x = rg.standard_normal(n); lo = b = 0.; out = np.empty(n); F = 2 * np.sin(np.pi * np.minimum(f, 7000) / R); x = x.tolist(); F = F.tolist(); o = [0.] * n
    for i in range(n): lo += F[i] * b; h = x[i] - lo - .7 * b; b += F[i] * h; o[i] = b
    return np.array(o)
def whoosh(t, g, d=.55, f0=250, f1=2600, pan=0.):
    n = int(d * R); u = np.linspace(0, 1, n); e = np.sin(np.pi * u ** .8) ** 2.2; y = band(n, f0 * (f1 / f0) ** np.sin(np.pi * u)) * e; y /= np.abs(y).max() + 1e-9
    p = np.linspace(-.5, .5, n) * (1 if pan >= 0 else -1); put(np.stack([y * (1 - np.maximum(p, 0)), y * (1 + np.minimum(p, 0))], 1), t - d * .5, g)
def boom(t, g):
    n = int(.9 * R); u = np.arange(n) / R; y = np.sin(2 * np.pi * (48 * u + 30 * (1 - np.exp(-u * 14)) / 14 * 2)) * np.exp(-u * 5) * np.minimum(1, u * 300); put(y, t, g)
def shine(t, g, base=1760):
    for i, k in enumerate((1, 1.25, 1.5, 2, 2.5)): n = int(.9 * R); u = np.arange(n) / R; put(np.sin(2 * np.pi * base * k * u) * np.exp(-u * 7) * np.minimum(1, u * 400) * .5, t + i * .045, g - i * 1.5, (-1) ** i * .3)
def splash(t, g):
    n = int(.8 * R); u = np.linspace(0, 1, n); y = band(n, 2400 * np.exp(-u * 2.2) + 200) * np.exp(-u * 5) * np.minimum(1, u * 60); put(y / (np.abs(y).max() + 1e-9), t - .03, g)
def rows(t, n, gap, g, name='impactWood_light'):
    for i in range(n): hit(name, t + i * gap, g - (i % 3), (i / max(1, n - 1) - .5) * .7)
for i, w in enumerate(C.get('words', [])):                               # cubes land one after another, the last one on the sung second
    rows(w['t'] - .10, 4, .045, -17, 'impactPlank_medium' if i % 2 else 'impactWood_light'); hit('impactSoft_heavy', w['t'] + .08, -14)
    if w.get('out') is not None: whoosh(w['out'] + .1, -22, .4)
for c in C.get('changes', []):
    t, k = c['t'], c['kind']
    if k == 'word': whoosh(t, -13, .7, 200, 3000); shine(t - .1, -24)
    elif k == 'flip': rows(t - .22, 9, .045, -17); whoosh(t, -20)
    elif k == 'columns':
        for i in range(6): hit('impactWood_heavy', t - .18 + i * .075, -13 - (i % 2) * 2, (i / 5 - .5) * .8)
        whoosh(t - .1, -17, .5, 120, 1800)
    elif k == 'water': whoosh(t - .25, -15, .5, 120, 1200); splash(t - .1, -10); splash(t + .22, -15)
    elif k == 'heart': shine(t - .12, -18, 1320); whoosh(t + .05, -18); hit('impactBell_heavy', t, -22)
    elif k == 'block': whoosh(t, -12, .75, 90, 1500); hit('impactWood_heavy', t + .24, -12)
    elif k == 'pixels': rows(t - .2, 9, .045, -19, 'impactGlass_light'); whoosh(t, -20)
    elif k == 'gold': whoosh(t - .05, -13, .8, 150, 4200); shine(t, -20)
    elif k == 'blocks': whoosh(t, -13, .7, 160, 2600); rows(t - .2, 8, .05, -18, 'impactPlank_medium')
for h in C.get('hits', []):
    t = h['t']; (boom(t, -7), hit('impactSoft_heavy', t, -12)) if h.get('kind') == 'boom' else shine(t, -18)
if N > R * 3: whoosh(.3, -16, .8)
fx = fx[:N]; s = _env.audio(SONG); i = int(float(O.get('from', 0) or 0) * R); s = s[i:i + N]; s = np.pad(s, ((0, N - len(s)), (0, 0)))
fd = int(.03 * R); s[:fd] *= np.linspace(0, 1, fd)[:, None]; s[-fd * 4:] *= np.linspace(1, 0, fd * 4)[:, None]
rms = lambda y: float(np.sqrt((y ** 2).mean()) + 1e-9); s *= .16 / rms(s); m = s + fx * float(O.get('fx', .5) or 0) * 1.6
q = .7; k = np.abs(m); m = np.where(k > q, np.sign(m) * (q + (.97 - q) * np.tanh((k - q) / (.97 - q))), m)       # soft ceiling, nothing crackles
os.makedirs(os.path.join(D, 'out'), exist_ok=True); o = os.path.join(D, 'out', 'mix.wav'); _env.save_wav(o, m); r = subprocess.run([_env.ffmpeg(), '-hide_banner', '-i', o, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr; I = [l for l in r.splitlines() if ' I: ' in l]
print('Made', o, '| song %.1f dB, effects %.1f dB, loudness %s, highest %.2f' % (20 * np.log10(rms(s)), 20 * np.log10(rms(fx * float(O.get('fx', .5) or 0) * 1.6)), I[-1].split('I:')[1].strip() if I else '?', np.abs(m).max()))
