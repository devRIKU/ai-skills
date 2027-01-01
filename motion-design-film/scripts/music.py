"""
Procedural trailer score — no samples, no licenses. numpy + scipy only.

  python3 music.py                       # default 120 s plan → music.wav
  python3 music.py --plan plan.json      # your own structure
  python3 music.py --print-default-plan  # dump the default plan to edit

The plan is a list of sections in BARS (at 120 BPM one bar = 2 s, so cuts land on
even seconds — design the edit on the same grid). Section kinds:

  intro      pad + ticking hats + bells, riser into the first drop
  drop       four-on-the-floor, offbeat bass, supersaw stabs, 16th arp
  light      lighter drop: pad instead of stabs, bells
  rolling    driving 8th bass, tom fills
  breakdown  no kick, pad + bell melody, riser + snare roll at the end
  anthem     full drop + lead melody (the big moment)
  bounce     plucky lead, claps — playful
  outro      impact + ringing chord, fade

`impacts` (seconds) get a sub boom + crash: put them where the edit cuts hardest
(logo slam, the big reveal, the final logo). `whooshes` mark section changes.
Output: 44.1 kHz stereo WAV, normalized, soft-clipped, ~-14 LUFS after mix.py.
"""
import argparse
import json
import sys

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100

DEFAULT_PLAN = {
    'bpm': 120,
    'duration': 120,
    'seed': 67,
    # A minor → C major anthem progression: Am F C G (vi IV I V)
    'progression': [[[57, 60, 64], 33], [[57, 60, 65], 29], [[55, 60, 64], 36], [[55, 59, 62], 31]],
    'sections': [
        {'kind': 'intro', 'bars': [0, 4]},
        {'kind': 'drop', 'bars': [4, 12]},
        {'kind': 'light', 'bars': [12, 20]},
        {'kind': 'rolling', 'bars': [20, 28]},
        {'kind': 'breakdown', 'bars': [28, 32]},
        {'kind': 'anthem', 'bars': [32, 44]},
        {'kind': 'bounce', 'bars': [44, 52]},
        {'kind': 'anthem', 'bars': [52, 56]},
        {'kind': 'outro', 'bars': [56, 60]},
    ],
    'impacts': [8, 64, 112],
    'whooshes': [23.2, 39.2, 87.2, 103.2],
}

LEAD_A = [(0, 1, 76), (1, .5, 74), (1.5, .5, 72), (2, 1, 74), (3, 1, 76), (4, 1.5, 77), (5.5, .5, 76), (6, 1, 74),
          (7, 1, 72), (8, 1, 72), (9, .5, 74), (9.5, .5, 76), (10, 1.5, 79), (11.5, .5, 76), (12, 2, 74), (14, 1, 71), (15, 1, 74)]
LEAD_B = LEAD_A[:13] + [(12, 1, 74), (13, 1, 76), (14, 2, 81)]
PLUCK_LEAD = [(0, .5, 81), (.75, .5, 79), (1.5, .5, 76), (2.5, .5, 79), (3, .5, 81), (4, .5, 77), (4.75, .5, 76),
              (5.5, .5, 72), (6.5, .5, 76), (7, .5, 77), (8, .5, 79), (8.75, .5, 76), (9.5, .5, 72), (10.5, .5, 76),
              (11, .5, 79), (12, .5, 74), (12.75, .5, 71), (13.5, .5, 67), (14.5, .5, 71), (15, .5, 74)]


class Score:
    def __init__(self, plan):
        self.p = plan
        self.beat = 60.0 / plan['bpm']
        self.bar = self.beat * 4
        self.dur = plan['duration']
        self.n = int(SR * self.dur) + SR
        self.rng = np.random.default_rng(plan.get('seed', 1))
        self.bus = {k: np.zeros((2, self.n)) for k in ['drums', 'bass', 'pad', 'saw', 'arp', 'lead', 'fx', 'bell']}
        self.kick_spans = []

    # ── helpers
    def add(self, name, t0, sig, pan=0.0, gain=1.0):
        i0 = int(t0 * SR)
        if i0 >= self.n or i0 < 0:
            return
        if sig.ndim == 1:
            l, r = sig * gain * np.sqrt(0.5 * (1 - pan)), sig * gain * np.sqrt(0.5 * (1 + pan))
        else:
            l, r = sig[0] * gain, sig[1] * gain
        k = min(len(l), self.n - i0)
        self.bus[name][0, i0:i0 + k] += l[:k]
        self.bus[name][1, i0:i0 + k] += r[:k]

    @staticmethod
    def mtof(m):
        return 440.0 * 2 ** ((m - 69) / 12)

    @staticmethod
    def env(n, a=0.005, d=0.1, s=0.6, r=0.1, sus=None):
        an, dn, rn = max(1, int(a * SR)), max(1, int(d * SR)), max(1, int(r * SR))
        sus = max(0, n - an - dn - rn) if sus is None else sus
        e = np.concatenate([np.linspace(0, 1, an, endpoint=False), np.linspace(1, s, dn, endpoint=False), np.full(int(sus), s), np.linspace(s, 0, rn)])
        return np.pad(e, (0, max(0, n - len(e))))[:n]

    @staticmethod
    def lp(x, fc, order=2):
        b, a = signal.butter(order, min(fc, SR * 0.45) / (SR / 2), 'low')
        return signal.lfilter(b, a, x)

    @staticmethod
    def hp(x, fc, order=2):
        b, a = signal.butter(order, fc / (SR / 2), 'high')
        return signal.lfilter(b, a, x)

    @staticmethod
    def bp(x, lo, hi, order=2):
        b, a = signal.butter(order, [lo / (SR / 2), min(hi, SR * 0.45) / (SR / 2)], 'band')
        return signal.lfilter(b, a, x)

    @staticmethod
    def saw(freq, n, phase=0.0):
        return signal.sawtooth(2 * np.pi * freq * np.arange(n) / SR + phase)

    # ── instruments
    def kick(self, t0, g=1.0):
        n = int(0.45 * SR); t = np.arange(n) / SR
        body = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-t * 28)) / SR) * np.exp(-t * 7.5)
        click = self.hp(self.rng.standard_normal(n) * np.exp(-t * 220), 2000) * 0.25
        self.add('drums', t0, np.tanh((body + click) * 1.6) * 0.9, 0, g)

    def clap(self, t0, g=0.42):
        n = int(0.35 * SR); t = np.arange(n) / SR
        e = np.zeros(n)
        for off in (0, 0.011, 0.022):
            i = int(off * SR); e[i:] += np.exp(-t[:n - i] * 90)
        e += np.exp(-t * 14) * 0.35
        s = self.bp(self.rng.standard_normal(n), 900, 4200) * e
        self.add('drums', t0, np.stack([s * 0.95, s]), gain=g)
        self.add('fx', t0, s * 0.25)

    def hat(self, t0, open_=False, g=0.08, pan=0.25):
        n = int((0.22 if open_ else 0.05) * SR); t = np.arange(n) / SR
        self.add('drums', t0, self.hp(self.rng.standard_normal(n), 7000) * np.exp(-t * (14 if open_ else 90)), pan, g)

    def tom(self, t0, m, g=0.45):
        n = int(0.35 * SR); t = np.arange(n) / SR
        f = self.mtof(m) * (1 + 0.5 * np.exp(-t * 30))
        self.add('drums', t0, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9), 0, g)

    def bass(self, t0, m, length, g=0.5, cut=950, sub=0.6):
        n = int(length * SR); f = self.mtof(m)
        s = self.lp(0.6 * self.saw(f, n) + 0.4 * self.saw(f * 1.005, n), cut) + sub * np.sin(2 * np.pi * f * np.arange(n) / SR)
        self.add('bass', t0, np.tanh(s * self.env(n, 0.004, 0.08, 0.75, 0.03) * 1.4) * 0.8, 0, g)

    def supersaw(self, t0, notes, length, g=0.1, cut=5000, a=0.01, rel=0.12):
        n = int((length + rel) * SR); l = np.zeros(n); r = np.zeros(n)
        for m in notes:
            for det in (-0.11, -0.07, -0.03, 0.0, 0.03, 0.07, 0.11):
                v = self.saw(self.mtof(m) * 2 ** (det / 12), n, self.rng.uniform(0, 6.28)); pan = det / 0.11 * 0.8
                l += v * np.sqrt(0.5 * (1 - pan)); r += v * np.sqrt(0.5 * (1 + pan))
        e = self.env(n, a, 0.2, 0.8, rel, sus=max(0, int((length - a - 0.2) * SR)))
        self.add('saw', t0, np.stack([self.lp(l, cut) * e, self.lp(r, cut) * e]) / len(notes) / 3, gain=g)

    def pad(self, t0, notes, length, g=0.1, cut=1400):
        n = int((length + 1.0) * SR); l = np.zeros(n); r = np.zeros(n); t = np.arange(n) / SR
        for m in notes:
            for det, pan in ((-0.08, -0.7), (0.0, 0.0), (0.08, 0.7)):
                v = self.saw(self.mtof(m) * 2 ** (det / 12), n, self.rng.uniform(0, 6.28)) * (1 + 0.15 * np.sin(2 * np.pi * 0.3 * t + pan))
                l += v * np.sqrt(0.5 * (1 - pan)); r += v * np.sqrt(0.5 * (1 + pan))
        e = self.env(n, 0.6, 0.5, 0.85, 1.0, sus=max(0, int((length - 1.1) * SR)))
        self.add('pad', t0, np.stack([self.lp(l, cut), self.lp(r, cut)]) * e / len(notes) / 2.5, gain=g)

    def pluck(self, t0, m, length=0.18, g=0.09, pan=0.0, bright=4500):
        n = int((length + 0.15) * SR); t = np.arange(n) / SR; f = self.mtof(m)
        raw = 0.5 * self.saw(f, n) + 0.5 * np.sign(np.sin(2 * np.pi * f * 1.002 * t)); k = np.exp(-t * 18)
        self.add('arp', t0, (self.lp(raw, bright) * k + self.lp(raw, 600) * (1 - k)) * np.exp(-t * 7), pan, g)

    def bell(self, t0, m, length=1.2, g=0.1, pan=0.0):
        n = int((length + 0.6) * SR); t = np.arange(n) / SR; f = self.mtof(m)
        s = np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * f * 3.5 * t) * 2.2 * np.exp(-t * 4)) * np.exp(-t * 2.6)
        self.add('bell', t0, s + 0.3 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 5), pan, g)

    def lead(self, t0, m, length, g=0.15):
        n = int((length + 0.12) * SR); t = np.arange(n) / SR
        f = self.mtof(m) * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) * 4, 0, 1))
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = sum(signal.sawtooth(ph * 2 ** (d / 12)) for d in (-0.06, 0.0, 0.06)) + 0.5 * np.sin(ph * 0.5)
        s = self.lp(s, 3800) * self.env(n, 0.01, 0.15, 0.85, 0.12, sus=max(0, int((length - 0.16) * SR)))
        self.add('lead', t0, np.stack([s, np.concatenate([np.zeros(int(0.012 * SR)), s])[:n]]) / 3, gain=g)

    def riser(self, t0, length, g=0.3):
        n = int(length * SR); t = np.arange(n) / SR; x = self.rng.standard_normal(n); out = np.zeros(n); seg = int(0.05 * SR)
        for i in range(0, n, seg):
            fc = 300 + 9000 * (i / n) ** 2; blk = x[i:i + seg]
            if len(blk) > 10:
                out[i:i + len(blk)] = self.bp(blk, fc * 0.7, fc * 1.4, 1)
        tone = signal.sawtooth(2 * np.pi * np.cumsum(200 * 2 ** (t / length * 3)) / SR) * 0.15
        s = (out * 1.2 + self.lp(tone, 3000)) * (t / length) ** 1.5
        self.add('fx', t0, np.stack([s, np.roll(s, 400)]), gain=g)

    def impact(self, t0, g=1.0):
        n = int(3.0 * SR); t = np.arange(n) / SR
        boom = np.sin(2 * np.pi * np.cumsum(38 + 50 * np.exp(-t * 6)) / SR) * np.exp(-t * 1.6)
        s = np.tanh((boom + self.lp(self.rng.standard_normal(n), 6000) * np.exp(-t * 9) * 0.5) * 1.3)
        self.add('fx', t0, np.stack([s, s * 0.97]), gain=g)
        self.crash(t0, 0.22)

    def crash(self, t0, g=0.15):
        n = int(2.2 * SR); t = np.arange(n) / SR; s = self.hp(self.rng.standard_normal(n), 4500) * np.exp(-t * 2.2)
        self.add('drums', t0, np.stack([s, np.roll(s, 300)]), gain=g)

    def snare_roll(self, t0, length, g=0.3):
        t = 0.0
        while t < length:
            fr = t / length
            self.clap(t0 + t, g * (0.4 + 0.6 * fr))
            t += self.beat * (0.5 if fr < 0.5 else 0.25 if fr < 0.8 else 0.125)

    def whoosh(self, t0, length=0.8, g=0.26):
        n = int(length * SR); t = np.arange(n) / SR; x = self.rng.standard_normal(n); out = np.zeros(n); seg = int(0.03 * SR)
        for i in range(0, n, seg):
            fc = 400 + 6000 * i / n; blk = x[i:i + seg]
            if len(blk) > 10:
                out[i:i + len(blk)] = self.bp(blk, fc * 0.6, fc * 1.6, 1)
        s = out * np.sin(np.pi * t / length) ** 2; pan = np.linspace(-0.8, 0.8, n)
        self.add('fx', t0, np.stack([s * np.sqrt(0.5 * (1 - pan)), s * np.sqrt(0.5 * (1 + pan))]), gain=g)

    # ── arrangement
    def chord(self, b):
        ch, bs = self.p['progression'][b % len(self.p['progression'])]
        return ch, bs

    def groove(self, b0, b1, saws=True, arp=True, rolling=False, bells=False, lead=None, toms=False, cut=5200, light=False, pluck_lead=None):
        self.kick_spans.append((b0 * self.bar, b1 * self.bar))
        for b in range(b0, b1):
            ch, bs = self.chord(b); t = b * self.bar
            for q in range(4):
                self.kick(t + q * self.beat)
                self.hat(t + q * self.beat + self.beat / 2, True, 0.1)
                for s16 in (1, 3):
                    self.hat(t + q * self.beat + s16 * self.beat / 4, False, 0.06, -0.3)
            self.clap(t + self.beat, 0.3 if light else 0.42); self.clap(t + 3 * self.beat, 0.3 if light else 0.42)
            if rolling:
                for e in range(8):
                    self.bass(t + e * self.beat / 2, bs + (12 if e % 4 == 3 else 0), self.beat / 2 * 0.9, 0.42, 1100)
            else:
                for q in range(4):
                    self.bass(t + q * self.beat + self.beat / 2, bs, self.beat / 2 * 0.95)
            if saws:
                for q in range(4):
                    self.supersaw(t + q * self.beat + self.beat / 2, [x + 12 for x in ch], self.beat * 0.4, cut=cut)
            else:
                self.pad(t, [x + 12 for x in ch], self.bar, 0.09, 1600)
            if arp:
                tones = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24, ch[2] + 12, ch[1] + 12, ch[0] + 24, ch[2] + 24]
                for s in range(16):
                    self.pluck(t + s * self.beat / 4, tones[s % 8], 0.18, 0.07 if light else 0.09, 0.5 * np.sin(s))
            if bells and b % 2 == 0:
                for k, m in enumerate([ch[2] + 24, ch[1] + 24, ch[0] + 24]):
                    self.bell(t + k * self.beat * 1.5, m, 1.2, 0.07, 0.3 - 0.3 * k)
            if toms and b % 4 == 3:
                for k, m in enumerate([50, 47, 45, 43]):
                    self.tom(t + 2 * self.beat + k * self.beat / 2, m)
            if b % 4 == 0:
                self.crash(t, 0.14)
        for ph in range(b0, b1, 4):
            if lead:
                for (bt, ln, m) in (lead if (ph // 4) % 2 == 0 else LEAD_B):
                    self.lead(ph * self.bar + bt * self.beat, m, ln * self.beat * 0.95)
            if pluck_lead:
                for (bt, ln, m) in pluck_lead:
                    self.pluck(ph * self.bar + bt * self.beat, m, ln * self.beat, 0.14, 0.0, 6000)

    def build(self):
        for sec in self.p['sections']:
            k = sec['kind']; b0, b1 = sec['bars']
            if k == 'intro':
                for b in range(b0, b1):
                    ch, _ = self.chord(b)
                    self.pad(b * self.bar, [x + 12 for x in ch], self.bar, 0.16, 700 + 250 * (b - b0))
                    if b > b0:
                        for s in range(16):
                            self.hat(b * self.bar + s * self.beat / 4, False, 0.05 + 0.03 * (b - b0) * (s % 2 == 0))
                for i, m in enumerate([81, 76, 79]):
                    self.bell(b0 * self.bar + i * self.bar, m, 2.5, 0.09, [0, -0.4, 0.4][i])
                end = b1 * self.bar
                self.riser(max(0, end - 6), 6.0, 0.32); self.snare_roll(end - self.bar, self.bar, 0.22)
            elif k == 'drop':
                self.groove(b0, b1, cut=4200)
            elif k == 'light':
                self.groove(b0, b1, saws=False, bells=True, light=True)
            elif k == 'rolling':
                self.groove(b0, b1, rolling=True, toms=True, cut=5600)
            elif k == 'breakdown':
                for b in range(b0, b1):
                    ch, bs = self.chord(b)
                    self.pad(b * self.bar, [x + 12 for x in ch], self.bar, 0.18, 900 + 300 * (b - b0))
                    self.bass(b * self.bar, bs, self.bar * 0.98, 0.25, 300, 0.9)
                for i, (bt, ln, m) in enumerate(LEAD_A):
                    self.bell(b0 * self.bar + bt * self.beat, m, ln * self.beat + 0.4, 0.13, 0.2 * np.sin(i))
                end = b1 * self.bar
                self.riser(end - 6, 6.0, 0.38); self.snare_roll(end - self.bar, self.bar, 0.3)
            elif k == 'anthem':
                self.groove(b0, b1, lead=LEAD_A, cut=6800)
            elif k == 'bounce':
                self.groove(b0, b1, light=True, pluck_lead=PLUCK_LEAD, cut=3800)
            elif k == 'outro':
                t = b0 * self.bar
                self.supersaw(t, [69, 72, 76, 81], 6.0, 0.14, 3500, 0.005, 2.0)
                self.bass(t, 33, 4.0, 0.35, 400, 1.0); self.bell(t, 81, 4, 0.12); self.bell(t + 1.5, 88, 4, 0.08, 0.5)
            else:
                sys.exit(f'unknown section kind: {k}')
        for t in self.p.get('impacts', []):
            self.impact(t)
        for t in self.p.get('whooshes', []):
            self.whoosh(t)

    def mixdown(self):
        duck = np.ones(self.n)
        for a, b in self.kick_spans:
            t = a
            while t < b - 1e-6:
                i0 = int(t * SR); k = int(self.beat * SR); x = np.arange(k) / SR
                seg = duck[i0:i0 + k]; duck[i0:i0 + k] = np.minimum(seg, (1 - 0.65 * np.exp(-x * 9))[:len(seg)])
                t += self.beat

        def verb(st, sec=2.2, mix=0.25):
            m = int(sec * SR); x = np.arange(m) / SR
            out = []
            for ch in range(2):
                ir = self.lp(self.rng.standard_normal(m) * np.exp(-x * 6.0 / sec), 6000)
                ir /= np.sqrt(np.sum(ir ** 2))
                out.append(st[ch] + mix * signal.fftconvolve(st[ch], ir)[:self.n])
            return np.stack(out)

        B = self.bus
        mix = B['drums'] + B['bass'] * duck + verb(B['pad'], 3.0, 0.5) * duck + verb(B['saw'], 1.8, 0.3) * duck \
            + verb(B['arp'], 1.5, 0.3) * (0.4 + 0.6 * duck) + verb(B['lead'], 2.0, 0.35) + verb(B['bell'], 3.0, 0.6) + verb(B['fx'], 2.5, 0.4)
        mix = np.stack([self.hp(mix[0], 28), self.hp(mix[1], 28)])
        fade = np.ones(self.n); fe = int((self.dur - 3) * SR); fade[fe:] = np.linspace(1, 0, self.n - fe) ** 1.5
        mix *= fade
        rms = np.sqrt(np.mean(mix[:, int(0.1 * self.n):int(0.8 * self.n)] ** 2)) + 1e-9
        mix = np.tanh(mix * 0.16 / rms * 1.15) / np.tanh(1.15)
        mix *= 0.95 / np.max(np.abs(mix))
        return mix[:, :int(self.dur * SR)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan')
    ap.add_argument('--out', default='music.wav')
    ap.add_argument('--print-default-plan', action='store_true')
    a = ap.parse_args()
    if a.print_default_plan:
        print(json.dumps(DEFAULT_PLAN, indent=1))
        return
    plan = json.load(open(a.plan)) if a.plan else DEFAULT_PLAN
    s = Score(plan)
    s.build()
    mix = s.mixdown()
    wavfile.write(a.out, SR, (mix.T * 32767).astype(np.int16))
    print(f'✓ {a.out}: {plan["duration"]} s, {plan["bpm"]} BPM, bar = {s.bar:.2f} s, impacts at {plan.get("impacts", [])}')


if __name__ == '__main__':
    main()
