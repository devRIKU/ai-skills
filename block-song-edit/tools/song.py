"""python song.py SONG       where the song is loud, its beat, and the best 20 to 30 seconds for a reel"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env; _env.inside()
import numpy as np
if len(sys.argv) < 2: sys.exit(__doc__)
R = 22050; y = _env.audio(sys.argv[1], R, 1)[:, 0]; H = 512; n = 2048; T = len(y) / R; P = np.hanning(n); F = [np.abs(np.fft.rfft(y[i:i + n] * P)) for i in range(0, len(y) - n, H)]; S = np.array(F, 'f4'); f = np.fft.rfftfreq(n, 1 / R); fps = R / H
rms = 20 * np.log10(np.sqrt((S ** 2).mean(1)) + 1e-6); fl = np.r_[0, np.maximum(0, np.diff(np.log1p(S * 5), axis=0)).sum(1)]; o = np.maximum(0, fl - np.convolve(fl, np.ones(43) / 43, 'same'))
ac = np.correlate(o, o, 'full')[len(o) - 1:]; L = np.arange(int(fps * 60 / 180), int(fps * 60 / 65)); w = ac[L] * np.exp(-.5 * (np.log2(60 * fps / L / 105) / .7) ** 2); b = L[int(np.argmax(w))]; k = b + (0 if b < 1 or b + 1 >= len(ac) else .5 * (ac[b - 1] - ac[b + 1]) / (ac[b - 1] - 2 * ac[b] + ac[b + 1] + 1e-9)); beat = k / fps
ph = max(np.arange(0, beat, .005), key=lambda p: o[np.minimum(len(o) - 1, ((p + np.arange(0, T - 1, beat)) * fps).astype(int))].sum())
print('length %.1f s, about %.1f beats a minute: one beat every %.3f s, the first at %.2f s (some songs count double or half)' % (T, 60 / beat, beat, ph))
v = (f > 300) & (f < 3400); vb = S[:, v].sum(1) / (S.sum(1) + 1e-9); q = lambda a, t: a[int(t * fps):int((t + 4) * fps)].mean()
for t in np.arange(0, T - 2, 4): print('%5.0f s  %6.1f dB  %s' % (t, q(rms, t), '#' * max(0, int(q(rms, t) - np.percentile(rms, 10)))))
W = min(24, T); best = sorted(((rms[int(t * fps):int((t + W) * fps)].mean() + 12 * vb[int(t * fps):int((t + W) * fps)].mean(), t) for t in np.arange(0, max(.1, T - W), 1)), reverse=True); pick = []
for s, t in best:
    if all(abs(t - p) > 12 for p in pick): pick.append(t)
    if len(pick) == 3: break
print('fullest parts of %d s start near: ' % W + ', '.join('%.0f s' % p for p in pick) + '. Choose the part where the main line is sung whole, and start it on a beat.')
