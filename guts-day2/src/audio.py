#!/usr/bin/env python3
"""Guts 2-kun: fon ovozi (drone, shamol, whoosh, tomchi, radio shovqini, yurak urishi, qadam tovushi)."""
import numpy as np, wave, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import timeline

SR = 44100


def lowpass(x, n):
    k = np.ones(n) / n
    return np.convolve(x, k, mode='same')


def main(out):
    tl, total = timeline()
    n = int((total + 0.6) * SR); t = np.arange(n) / SR
    rng = np.random.RandomState(7)
    L = np.zeros(n); R = np.zeros(n)
    # drone
    drone = sum(a * np.sin(2 * math.pi * f * t + p) for f, a, p in ((55, .5, 0), (82.4, .35, 1.1), (110.5, .2, 2.3), (164.8, .08, .4)))
    drone *= .6 + .4 * np.sin(2 * math.pi * .08 * t)
    L += drone * .10; R += np.roll(drone, 300) * .10
    # shamol
    wind = lowpass(np.cumsum(rng.randn(n)) * .002, 2000); wind -= lowpass(wind, 40000)
    wind = wind / (np.abs(wind).max() + 1e-9) * (.5 + .5 * np.sin(2 * math.pi * .05 * t + 1))
    L += wind * .06; R += np.roll(wind, 900) * .06

    def add(sig, at, pan=0.0, gain=1.0):
        i = int(at * SR); j = min(n, i + len(sig))
        if i < 0 or i >= n: return
        L[i:j] += sig[:j - i] * gain * (1 - max(pan, 0)); R[i:j] += sig[:j - i] * gain * (1 + min(pan, 0))

    def env(m, a=.01, d=.2):
        e = np.ones(m); na = int(a * SR); e[:na] = np.linspace(0, 1, na); e[na:] = np.exp(-np.linspace(0, 1, m - na) / d * 5); return e

    def whoosh(dur=.9):
        m = int(dur * SR); x = rng.randn(m); sweep = np.linspace(1500, 80, m)
        y = np.zeros(m)
        for k in range(0, m, 441):
            w = max(2, int(SR / sweep[k] / 2)); y[k:k + 441] = lowpass(x[k:k + 441 + w], w)[:len(y[k:k + 441])]
        y *= np.sin(np.linspace(0, math.pi, m)) ** 1.5
        return y / (np.abs(y).max() + 1e-9)

    def thud(f=90, dur=.14):
        m = int(dur * SR); tt = np.arange(m) / SR
        return np.sin(2 * math.pi * f * tt * (1 - .3 * tt / dur)) * env(m, .002, .12)

    def blip(f=1300, dur=.09):
        m = int(dur * SR); tt = np.arange(m) / SR
        return np.sin(2 * math.pi * f * tt) * env(m, .002, .08)

    def click():
        m = int(.012 * SR); return rng.randn(m) * env(m, .0005, .3)

    for sc in tl:
        s0 = sc['start']
        add(whoosh(), max(0, s0 - .15), 0, .25)
        key = sc['key']
        d = sc['dur']
        if sc.get('portrait'):
            add(blip(880, .15), s0 + sc['cues'][1][0], 0.3, .2)
        if key in ('kitchen', 'firstaid'):
            k = 0
            while True:
                tt = s0 + (k + .95) / (1.1 if key == 'kitchen' else 1.4)
                if tt > s0 + d - .3: break
                add(blip(1300 + 100 * (k % 3), .08), tt, .5, .18); k += 1
        if key == 'radio':
            tt = s0 + .8
            while tt < s0 + d - .5:
                m = int(rng.uniform(.08, .35) * SR); burst = lowpass(rng.randn(m), 3) * env(m, .005, .5)
                add(burst, tt, -.3, .10); tt += rng.uniform(.25, .9)
        if key == 'run':
            tt = s0 + .1
            while tt < s0 + d - .3:
                add(thud(85 + 10 * rng.rand(), .13), tt, 0, .30); tt += .37
            tt = s0
            while tt < s0 + d - .3:
                add(thud(55, .16), tt, 0, .28); add(thud(50, .16), tt + .22, 0, .2); tt += .66
        if key in ('roof', 'dawn'):
            for _ in range(int(d * 5)):
                add(click(), s0 + rng.uniform(0, d - .2), rng.uniform(-1, 1), .12)
        if key == 'quiet':
            for r in range(3):
                add(thud(70, .3), s0 + 1.5 + r * 1.5, -.5, .15)
    pk = max(np.abs(L).max(), np.abs(R).max()); L /= pk; R /= pk
    st = np.stack([L, R], 1) * .8
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    print('bed', out, f'{n / SR:.1f}s')


if __name__ == '__main__':
    main(sys.argv[1])
