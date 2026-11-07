#!/usr/bin/env python3
"""Guts 2-kun: boy ovoz dizayni (fon + ko'p effektlar), har sahna ko'rinishiga sinxron."""
import numpy as np, wave, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import timeline

SR = 44100
rng = np.random.RandomState(11)


def lowpass(x, n):
    return np.convolve(x, np.ones(max(1, n)) / max(1, n), mode='same')


def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def env(m, a=.01, d=.2):
    e = np.ones(m); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-np.linspace(0, 1, m - na) / d * 5); return e


def tt(dur): return np.arange(int(dur * SR)) / SR


def norm(y): return y / (np.abs(y).max() + 1e-9)


# ---------------- effekt sintezi ----------------
def thud(f=90, dur=.15):
    t = tt(dur); return np.sin(2 * math.pi * f * t * (1 - .3 * t / dur)) * env(len(t), .002, .12)


def blip(f=1300, dur=.09):
    t = tt(dur); return np.sin(2 * math.pi * f * t) * env(len(t), .002, .08)


def ding(f=1500, dur=.6):
    t = tt(dur); return (np.sin(2 * math.pi * f * t) + .4 * np.sin(2 * math.pi * f * 2.01 * t)) * env(len(t), .002, .35)


def click():
    m = int(.012 * SR); return rng.randn(m) * env(m, .0005, .3)


def noise_burst(dur, lo, hi, a=.01, d=.3):
    x = bandpass(rng.randn(int(dur * SR)), lo, hi); return norm(x) * env(len(x), a, d)


def whoosh(dur=.9, hi=1500):
    m = int(dur * SR); x = rng.randn(m); y = np.zeros(m); sweep = np.linspace(hi, 80, m)
    for k in range(0, m, 441):
        w = max(2, int(SR / sweep[k] / 2)); y[k:k + 441] = lowpass(x[k:k + 441 + w], w)[:len(y[k:k + 441])]
    return norm(y * np.sin(np.linspace(0, math.pi, m)) ** 1.5)


def riser(dur=1.2):
    m = int(dur * SR); x = rng.randn(m); y = bandpass(x, 800, 6000) * np.linspace(0, 1, m) ** 2
    t = np.arange(m) / SR; y += .4 * np.sin(2 * math.pi * (200 + 600 * (t / dur) ** 2) * t) * np.linspace(0, 1, m)
    return norm(y)


def boom(dur=1.6):
    m = int(dur * SR); t = np.arange(m) / SR
    n = lowpass(rng.randn(m), 60) * env(m, .005, .6) * 6
    return norm(n + np.sin(2 * math.pi * 42 * t * (1 - .3 * t / dur)) * env(m, .002, .8))


def groan(dur=1.6, f0=75):
    t = tt(dur); f = f0 * (1 - .35 * t / dur) + 4 * np.sin(2 * math.pi * 5 * t)
    ph = 2 * math.pi * np.cumsum(f) / SR
    saw = (np.sin(ph) + .5 * np.sin(2 * ph) + .33 * np.sin(3 * ph) + .25 * np.sin(4 * ph))
    y = bandpass(saw + .25 * rng.randn(len(t)), 90, 900)
    return norm(y) * np.sin(np.pi * t / dur) ** 1.4


def scream(dur=.9):
    t = tt(dur); f = 700 + 500 * np.sin(np.pi * t / dur) + 30 * np.sin(2 * math.pi * 9 * t)
    ph = 2 * math.pi * np.cumsum(f) / SR
    y = np.tanh(2.5 * (np.sin(ph) + .6 * np.sin(2 * ph))) + .2 * rng.randn(len(t))
    return norm(bandpass(y, 500, 4000)) * np.sin(np.pi * t / dur) ** .7


def siren(dur=5.0):
    t = tt(dur); f = 650 + 220 * np.sin(2 * math.pi * .35 * t)
    y = np.sin(2 * math.pi * np.cumsum(f) / SR); y = lowpass(y, 6)
    return y * np.sin(np.pi * t / dur) ** 1.5


def creak(dur=1.4):
    t = tt(dur); f = 160 + 90 * (t / dur) + 12 * np.sin(2 * math.pi * 13 * t)
    ph = 2 * math.pi * np.cumsum(f) / SR
    y = (np.sin(ph) + .6 * np.sin(2 * ph) + .4 * np.sin(3 * ph)) * (.6 + .4 * np.sin(2 * math.pi * 23 * t))
    y += .3 * bandpass(rng.randn(len(t)), 500, 3000)
    return norm(y) * np.sin(np.pi * t / dur) ** .8


def knock():
    t = tt(.18); return (np.sin(2 * math.pi * 210 * t) + .5 * np.sin(2 * math.pi * 420 * t)) * env(len(t), .001, .06)


def pour(dur=1.2):
    n = rng.randn(int(dur * SR)); y = bandpass(n, 700, 5000)
    mod = lowpass(rng.randn(len(y)), 400); mod = .6 + .4 * norm(mod)
    return norm(y * mod) * np.sin(np.pi * np.arange(len(y)) / len(y)) ** .5


def glass_tink(f=3200, dur=.5):
    t = tt(dur); return (np.sin(2 * math.pi * f * t) + .5 * np.sin(2 * math.pi * f * 1.51 * t)) * env(len(t), .001, .25)


def match_strike():
    a = noise_burst(.25, 2000, 9000, .005, .2); fl = whoosh(.7, 2500)
    out = np.zeros(len(a) + len(fl)); out[:len(a)] += a; out[len(a) - 4000:len(a) - 4000 + len(fl)] += fl * .8; return out


def buzzer(dur=.35):
    t = tt(dur); y = np.sign(np.sin(2 * math.pi * 150 * t)) * .5 + np.sign(np.sin(2 * math.pi * 157 * t)) * .5
    return lowpass(y, 3) * env(len(t), .005, .8)


def static_tune(dur=2.0):
    t = tt(dur); n = bandpass(rng.randn(len(t)), 300, 6000) * .6
    wh = np.sin(2 * math.pi * np.cumsum(400 + 1800 * (t / dur) ** 2 * (1 + .3 * np.sin(2 * math.pi * 3 * t))) / SR) * .3
    return norm(n + wh) * (.5 + .5 * np.sin(np.pi * t / dur))


def morse(pattern):
    out = []
    for ch in pattern:
        d = .07 if ch == '.' else .22
        t = tt(d); out.append(np.sin(2 * math.pi * 820 * t) * env(len(t), .004, 2)); out.append(np.zeros(int(.07 * SR)))
    return np.concatenate(out)


def pop(f0=500, dur=.08):
    t = tt(dur); return np.sin(2 * math.pi * (f0 + 900 * t / dur) * t) * env(len(t), .001, .06)


def squeak(dur=.18):
    t = tt(dur); return np.sin(2 * math.pi * (2400 + 500 * np.sin(2 * math.pi * 14 * t)) * t) * env(len(t), .01, .3) * .4


def scribble(dur=.6):
    y = np.zeros(int(dur * SR)); n = int(dur * 22)
    for _ in range(n):
        d = rng.uniform(.015, .04); b = noise_burst(d, 2500, 7000, .002, .6); i = rng.randint(0, len(y) - len(b)); y[i:i + len(b)] += b * rng.uniform(.4, 1)
    return y


def breath(dur=.9):
    m = int(dur * SR); x = bandpass(rng.randn(m), 300, 2500); return norm(x) * np.sin(np.pi * np.arange(m) / m) ** 2


def debris(dur=.5):
    y = np.zeros(int(dur * SR))
    for _ in range(9):
        b = noise_burst(rng.uniform(.03, .09), 400, 4000, .001, .3); i = rng.randint(0, len(y) - len(b)); y[i:i + len(b)] += b * rng.uniform(.4, 1)
    return y


def fire_crackle(dur=3.0):
    y = np.zeros(int(dur * SR))
    for _ in range(int(dur * 22)):
        c = click() * rng.uniform(.3, 1.6); i = rng.randint(0, len(y) - len(c)); y[i:i + len(c)] += c
    return y


def main(out):
    tl, total = timeline(); n = int((total + .6) * SR); t = np.arange(n) / SR
    bed = np.zeros((2, n)); fx = np.zeros((2, n))
    # --- fon: drone + shamol ---
    drone = sum(a * np.sin(2 * math.pi * f * t + p) for f, a, p in ((55, .5, 0), (82.4, .35, 1.1), (110.5, .2, 2.3), (164.8, .08, .4), (41.2, .4, .7)))
    drone *= .6 + .4 * np.sin(2 * math.pi * .08 * t)
    bed[0] += drone * .16; bed[1] += np.roll(drone, 300) * .16
    wind = lowpass(np.cumsum(rng.randn(n)) * .002, 2000); wind -= lowpass(wind, 40000)
    wind = norm(wind) * (.5 + .5 * np.sin(2 * math.pi * .05 * t + 1))
    bed[0] += wind * .12; bed[1] += np.roll(wind, 900) * .12

    def add(sig, at, pan=0.0, gain=1.0):
        i = int(at * SR)
        if i < 0 or i >= n: return
        j = min(n, i + len(sig)); s = sig[:j - i] * gain
        fx[0, i:j] += s * (1 - max(pan, 0)); fx[1, i:j] += s * (1 + min(pan, 0))

    for si, sc in enumerate(tl):
        s0, d, key = sc['start'], sc['dur'], sc['key']
        (a0, a1, _), (b0, b1, _) = sc['cues']
        # umumiy: sahna almashuvi
        add(whoosh(1.0), max(0, s0 - .2), 0, .75); add(boom(1.0), s0 + .02, 0, .35 if si else .0)
        if si: add(riser(1.1), s0 - 1.1, 0, .35)
        add(whoosh(.45, 2800), s0 + .08, -.6, .45)           # sarlavha kirishi
        for (ca, cb, _) in sc['cues']: add(click() * 2.5, s0 + ca, 0, .5); add(blip(1900, .05), s0 + ca, .6, .12)
        if sc.get('portrait'):
            add(pop(500, .12), s0 + b0, .5, .7); add(ding(1200, .5), s0 + b0, .5, .3)
        # sahnaga xos
        if key == 'dawn':
            add(siren(6.0), s0 + 1.0, .6, .25)
            for k in range(3): add(scream(), s0 + 2.5 + k * 3.7, rng.uniform(-.7, .7), .22)
            for k in range(3): add(groan(1.8, 70 + 6 * k), s0 + 1.5 + k * 3.3, .7, .35)
            add(glass_tink(), s0 + 5.3, .4, .3); add(boom(), s0 + 7.3, 0, .35)
            for k in range(2): add(creak(1.2), s0 + 0.2 + k * 5, -.4, .25)
        elif key == 'kitchen':
            k = 0
            while True:
                x = s0 + (k + .95) / 1.1
                if x > s0 + d - .3: break
                add(blip(1300 + 140 * (k % 3), .08), x, .5, .55); add(blip(2200, .05), x + .02, .5, .2); k += 1
            add(pour(1.6), s0 + 2.2, -.3, .5); add(glass_tink(1800, .6), s0 + 3.9, -.2, .4)
            for k in range(3): add(thud(140, .12), s0 + 1.2 + k * .9, -.5, .35)
            add(ding(1700, .8), s0 + 1.1, 0, .25)
        elif key == 'nofire':
            add(match_strike(), s0 + .9, 0, .75)
            k = 0
            while s0 + 2.0 + k * 1.57 < s0 + d - .5: add(buzzer(.3), s0 + 2.0 + k * 1.57, 0, .35); k += 1
            for k in range(4): add(glass_tink(2600 + 300 * k, .3), s0 + 1.0 + k * 1.3, -.3, .3)   # konservalar
            add(fire_crackle(4.0), s0 + 1.5, 0, .4); add(groan(1.6, 62), s0 + 3.5, .8, .3)
        elif key == 'radio':
            add(static_tune(2.2), s0 + .5, 0, .75)
            for k in range(4): add(noise_burst(rng.uniform(.2, .6), 300, 5000, .005, .6), s0 + 3 + k * .9, 0, .4)
            add(morse('...---...'), s0 + 3.5, .3, .35); add(blip(1000, .2), s0 + 6.5, 0, .25)
            for k in range(3): add(click() * 3, s0 + 2.8 + k * .5, .5, .35)
            add(groan(1.5, 66), s0 + 5.5, -.8, .25)
        elif key == 'firstaid':
            add(pour(3.5), s0 + .8, .5, .5)
            k = 0
            while s0 + 1 + k * .71 < s0 + d - .5: add(blip(1500 + 100 * (k % 2), .07), s0 + 1 + k * .71, .6, .4); k += 1
            for k in range(6): add(pop(450 + 80 * k, .09), s0 + 2.0 + k * .55, rng.uniform(-.3, .3), .4)
            add(squeak(), s0 + 3.5, 0, .55); add(squeak(), s0 + 3.9, 0, .45)
            add(click() * 6, s0 + 1.3, -.4, .7); add(thud(220, .1), s0 + 1.3, -.4, .4)
            add(ding(2000, .6), s0 + 5.2, 0, .3)
        elif key == 'quiet':
            k = 0
            while s0 + .5 + k * 2.0 < s0 + d - .5:
                add(thud(60, .35), s0 + .5 + k * 2.0, 0, .6); add(whoosh(.7, 400), s0 + .5 + k * 2.0, 0, .3); k += 1
            hb = s0
            while hb < s0 + d - .4: add(thud(52, .16), hb, 0, .6); add(thud(48, .16), hb + .24, 0, .45); hb += .9
            for k in range(3): add(groan(2.0, 64 + 5 * k), s0 + 1.0 + k * 3.0, rng.choice([-.8, .8]), .5)
            add(creak(1.5), s0 + 2.2, -.5, .45); add(creak(1.2), s0 + 6.8, .4, .35)
            add(breath(1.0), s0 + 4.0, 0, .35); add(noise_burst(.5, 3000, 8000, .05, .6), s0 + 4.5, 0, .25)  # "shhh"
        elif key == 'map':
            add(scribble(3.0), s0 + 1.2, -.2, .7); add(scribble(3.0), s0 + 3.2, -.2, .7)
            add(ding(1500, .9), s0 + 4.3, .5, .55); add(pop(600, .1), s0 + 1.1, -.5, .5)
            add(squeak(), s0 + 3.1, 0, .35)
            for k in range(3): add(click() * 4, s0 + 6.5 + k * .8, 0, .3)
            add(whoosh(.5, 2000), s0 + 1.2, 0, .3)
        elif key == 'neighbors':
            for k in range(2): add(knock(), s0 + .4 + k * .28, -.2, 1.0)
            add(creak(1.6), s0 + 1.0, .3, .8); add(ding(1100, 1.2), s0 + 1.6, .3, .4)
            add(pop(500, .1), s0 + 2.5, -.6, .8); add(pop(560, .1), s0 + 4.0, .6, .8)
            for k in range(2): add(knock(), s0 + 6.0 + k * .3, .4, .6)
            add(whoosh(.8, 1200), s0 + 5.0, 0, .3)
        elif key == 'run':
            x = s0 + .1
            while x < s0 + d - .3: add(thud(85 + 10 * rng.rand(), .13), x, 0, .9); add(debris(.2), x + .02, rng.uniform(-.2, .2), .18); x += .37
            hb = s0
            while hb < s0 + d - .3: add(thud(55, .16), hb, 0, .7); add(thud(50, .16), hb + .22, 0, .5); hb += .66
            k = 0
            while s0 + .6 + k * 1.2 < s0 + d - .3: add(breath(.7), s0 + .6 + k * 1.2, 0, .3); k += 1
            for k in range(3): add(groan(1.6, 80 - 5 * k), s0 + 1.0 + k * 3.0, -.8, .6)
            for k in range(3): add(scream(), s0 + 1.8 + k * 3.5, rng.uniform(-.7, .7), .3)
            for k in range(4): add(whoosh(.5, 3000), s0 + 1.5 + k * 2.5, rng.uniform(-.5, .5), .35); add(debris(.5), s0 + 2.0 + k * 2.3, .5, .4)
            add(boom(), s0 + 4.5, 0, .5); add(boom(), s0 + 9.5, 0, .5)
        elif key == 'roof':
            add(fire_crackle(8.0), s0 + .5, 0, .6); add(boom(2.0), s0 + 2.5, 0, .4)
            add(siren(7.0), s0 + 3.0, -.6, .25)
            for k in range(2): add(groan(2.2, 68), s0 + 1.0 + k * 5.0, .8, .45)
            add(scream(), s0 + 7.0, -.8, .22)
            hb = s0 + 8
            while hb < s0 + d - .6: add(thud(52, .16), hb, 0, .45); add(thud(48, .16), hb + .24, 0, .3); hb += 1.0
            add(ding(900, 2.0), s0 + d - 3.0, 0, .3)
    # kichik reverb (SFX shinasi)
    wet = np.zeros_like(fx)
    for dl, g in ((.07, .30), (.13, .22), (.23, .14), (.37, .08)):
        k = int(dl * SR); wet[:, k:] += fx[:, :-k] * g
    fx = fx + wet * .8
    mix = bed + fx * 1.0
    pk = np.abs(mix).max(); mix = np.tanh(mix / pk * 1.8) / np.tanh(1.8)   # yumshoq limitlash: ovoz balandroq
    st = mix.T * .95
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    print('bed', out, f'{n / SR:.1f}s')


if __name__ == '__main__':
    main(sys.argv[1])
