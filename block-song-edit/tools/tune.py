"""python tune.py OUT.wav      makes the tune of the example film: our own melody, plucked strings, bass and small drums, all computed"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env; _env.inside()
import numpy as np
R = 48000; B = .2865; D = 23.; Y = np.zeros((int(D * R) + R * 3, 2)); rg = np.random.default_rng(3); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(y, t, g, pan=0): i = int(t * R); y = y[:len(Y) - i]; Y[i:i + len(y)] += np.stack([y * (1 - max(0, pan)), y * (1 + min(0, pan))], 1) * g
def pluck(m, d=1.6, br=.5):
    n = int(R / hz(m)); x = rg.uniform(-1, 1, n); x = np.convolve(x, np.ones(3) / 3, 'same') * (1 - br) + x * br; out = np.empty(int(d * R)); b = x.copy()
    for i in range(0, len(out), n): k = min(n, len(out) - i); out[i:i + k] = b[:k]; b = .996 * (.5 * b + .5 * np.roll(b, 1))
    return out * np.linspace(1, 0, len(out)) ** .5
def drum(f, d, bend, click): u = np.arange(int(d * R)) / R; return np.sin(2 * np.pi * (f * u + bend * (1 - np.exp(-u * 30)) / 30)) * np.exp(-u * 4 / d) + click * rg.standard_normal(len(u)) * np.exp(-u * 180)
def pad(ms, d): u = np.arange(int(d * R)) / R; return sum(np.sin(2 * np.pi * hz(m) * u * (1 + k)) * .5 for m in ms for k in (-.0015, .0015)) * np.minimum(1, u / .5) * np.minimum(1, (d - u) / .6)
CH = [[50, 57, 62, 66], [47, 54, 59, 62], [43, 50, 55, 59], [45, 52, 57, 61]]; bar = 8 * B; n = int(D / bar) + 1            # D, Bm, G, A
W = [1.24, 2.64, 3.64, 5.16, 6.00, 7.42, 8.28, 9.32, 10.58, 12.80, 14.14, 15.16, 16.60, 17.42, 18.46, 19.70, 21.02, 22.00]; ML = [74, 78, 81, 79, 78, 74, 71, 76, 74, 81, 83, 86, 85, 83, 81, 78, 76, 74]
for k in range(n):
    c = CH[k % 4]; t = k * bar; put(pad([m + 12 for m in c[1:]], bar + .5), t, .035 if 7.3 < t < 12 else .028)
    for i in range(8): put(pluck(c[[0, 2, 1, 3, 2, 3, 1, 2][i]] + 12, 1.2, .3), t + i * B, .16, [-.4, .3][i % 2])
    if t > 4.5 and not 7.2 < t + .1 < 11.8:                      # drums leave the storm alone
        for i, d in enumerate('x.t.xxt.'):
            if d == 'x': put(drum(62, .32, 60, .05), t + i * B, .34)
            if d == 't': put(drum(240, .14, 40, .12), t + i * B, .15, .2)
        for i in range(8): put(rg.standard_normal(1400) * np.exp(-np.arange(1400) / 240), t + i * B, .022, -.3)
    put(pluck(c[0] - 12 + 12, 1.8, .15), t, .26)
for t, m in zip(W, ML): put(pluck(m, 2.0, .6), t, .30, .05); put(pluck(m + 12, 1.2, .4), t + .012, .09, -.2); put(pluck(m - 5, 1.4, .4), t + B, .10, .3)
for d, g in ((.21, .22), (.37, .13), (.53, .08)): k = int(d * R); Y[k:] += Y[:-k][:, ::-1] * g
Y = Y[:int(D * R)]; Y[-R // 2:] *= np.linspace(1, 0, R // 2)[:, None]; Y *= .8 / np.abs(Y).max(); _env.save_wav(sys.argv[1], Y); print('Made', sys.argv[1])
