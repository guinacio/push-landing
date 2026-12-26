"""Master the page's audio from the raw takes. Everything that is done to a take is written down here.

    uv run --no-project --with numpy --with scipy --with soundfile python tools/audio/master.py RAW_DIR [name ...]

RAW_DIR holds the untouched takes (prompts: tools/audio/prompts.py). ffmpeg must be on PATH.
Writes assets/audio/*.mp3 and tools/audio/report.json; every number in the report is measured on the decoded mp3.

Loops. An mp3 decoder may or may not strip the encoder's padding, and browsers differ. So a loop file is a *periodic*
signal, longer than one period:

    [ HEAD: silence, for the score with a sync pip at PIP ] [ PRE: end of the loop ] [ the loop, L ] [ POST: its start ]

Any window of length L that starts inside PRE + padding is seamless, whatever the decoder did. The score also has to
land on the beat, so js/sound.js finds the pip, which is never played, and knows where bar 1 is to the sample.
The period is fixed but the instant of the jump is free, so both this file and the page jump where the two copies agree best.
"""
import json, re, subprocess, sys, tempfile, zlib
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.interpolate import CubicSpline
from scipy.signal import butter, lfilter, resample_poly, sosfilt, sosfiltfilt

SR = 48000
BAR = 4 * 60 / 78
HEAD, PIP, PRE, POST = .1, .03, .4, .2
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'assets' / 'audio'
rng = None                                                                          # seeded per file, so one can be rebuilt alone


# ---------------------------------------------------------------- tools

def db(v): return 20 * np.log10(np.maximum(v, 1e-9))
def lin(d): return 10 ** (d / 20)
def n(s): return int(round(s * SR))


def raw(name, a=0., b=None):
    x, sr = sf.read(RAW / f'{name}.wav', always_2d=True)
    assert sr == SR
    x = x[:, :2] if x.shape[1] > 1 else np.repeat(x, 2, 1)
    # Several takes came out with the channels in opposite polarity: wide on headphones, gone on a phone. Put them back.
    if np.corrcoef(x[:, 0], x[:, 1])[0, 1] < -.1: x = x * [1, -1]
    return x[n(a):None if b is None else n(b)].copy()


def mono(x): return np.repeat(x.mean(1, keepdims=True), 2, 1)


def hp(x, f, order=2): return sosfiltfilt(butter(order, f, 'high', fs=SR, output='sos'), x, axis=0)
def lp(x, f, order=2): return sosfiltfilt(butter(order, f, 'low', fs=SR, output='sos'), x, axis=0)
def bp(x, a, b): return lp(hp(x, a), b)


def fades(x, a=.002, b=.05, shape=2.):
    x = x.copy(); i, o = n(a), n(b)
    if i: x[:i] *= np.linspace(0, 1, i)[:, None]
    if o: x[-o:] *= (np.linspace(1, 0, o) ** shape)[:, None]
    return x


def put(y, x, at, gain=0.):
    i = n(at); m = min(len(x), len(y) - i)
    if m > 0: y[i:i + m] += x[:m] * lin(gain)
    return y


def smooth(v, s):
    k = max(1, n(s)); pad = np.pad(v, (k, k), 'edge'); c = np.cumsum(np.insert(pad, 0, 0))
    return ((c[k:] - c[:-k]) / k)[k // 2 + 1:][:len(v)]


def ride(x, win=3., limit=6.):
    """Slow gain riding: takes out drift, leaves events alone."""
    e = np.sqrt(smooth((x ** 2).mean(1), win)); g = np.median(e) / np.maximum(e, 1e-7)
    return x * smooth(np.clip(g, lin(-limit), lin(limit)), .5)[:, None]


def tame(x, over=12., win=1.5):
    """Hold single events to `over` dB above the running level (the cafe's dropped plate, a lone tile)."""
    e = np.sqrt((x ** 2).mean(1)); body = np.sqrt(np.median(e[::97] ** 2)) * 1.4826
    env = np.sqrt(smooth(e ** 2, .006)); g = np.minimum(1, body * lin(over) / np.maximum(env, 1e-9))
    k = n(.004); g = np.min([np.roll(g, s) for s in range(-k, k + 1, 24)], 0)
    return x * smooth(g, .03)[:, None]


def limit(x, ceil=-1.8):
    """Look-ahead limiter working on the 4x oversampled peak."""
    c = lin(ceil); up = np.abs(resample_poly(x, 4, 1, axis=0)).max(1); pk = up[:len(x) * 4].reshape(-1, 4).max(1)
    g = np.minimum(1, c / np.maximum(pk, 1e-9)); k = n(.003)
    for s in (k // 8, k // 4, k // 2): g = np.minimum(np.minimum(np.roll(g, s), np.roll(g, -s)), g)
    r = np.empty_like(g); a = np.exp(-1 / n(.06)); v = 1.
    for i, t in enumerate(g):
        v = t if t < v else 1 - (1 - v) * a if t > v else v
        v = min(v, t); r[i] = v
    return x * np.minimum(smooth(r, .0015), r + .02)[:, None]


def kweight(x):
    x = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0)
    return lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], x, axis=0)


def loud(x, block=.4):
    """BS.1770: integrated loudness and the loudest block."""
    if len(x) < n(block): x = np.pad(x, ((0, n(block) - len(x)), (0, 0)))
    p = (kweight(x) ** 2).sum(1); c = np.cumsum(np.insert(p, 0, 0)); k = n(block)
    z = (c[k::n(.1)] - c[:-k:n(.1)][:len(c[k::n(.1)])]) / k; l = -.691 + 10 * np.log10(np.maximum(z, 1e-12))
    g = z[l > -70]
    if not len(g): return -99., float(l.max())
    r = -.691 + 10 * np.log10(g.mean()) - 10; g = z[(l > -70) & (l > r)]
    return float(-.691 + 10 * np.log10(g.mean())), float(l.max())


def level(x, target, by):
    """Gain to target (LUFS integrated, or the loudest 400 ms for one-shots), then limit; twice, as limiting costs level."""
    for _ in range(3): x = limit(x * lin(target - loud(x)[by]))
    return x


def tp(x): return float(db(np.abs(resample_poly(x, 4, 1, axis=0)).max()))


def join(a, b, xf):
    """Equal-power splice of two pieces that overlap by xf seconds."""
    k = n(xf); t = np.linspace(0, np.pi / 2, k)[:, None]
    return np.concatenate([a[:-k], a[-k:] * np.cos(t) + b[:k] * np.sin(t), b[k:]])


def pieces(x, below, hold=.08):
    """The take without its pauses, as a list of strokes."""
    e = db(np.sqrt(smooth((x ** 2).mean(1), .02))); on = e > below; k = n(hold)
    keep = np.convolve(on, np.ones(k), 'same') > 0; edge = np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0]))
    return [x[a:b] for a, b in zip(edge[::2], edge[1::2]) if b - a > n(.06)]


def chain(parts, xf=.012):
    y = parts[0]
    for q in parts[1:]: y = join(y, q, min(xf, len(q) / SR / 3, len(y) / SR / 3))
    return y


def speed(x, k):
    t = np.arange(0, len(x) - 1, k); return CubicSpline(np.arange(len(x)), x)(t)



# ---------------------------------------------------------------- loops

def periodic(body, head):
    """body (exactly one period) -> file samples, see the top of this file."""
    y = np.concatenate([np.zeros((n(HEAD), 2)), body[-n(PRE):], body, body[:n(POST)]])
    if head: y[n(PIP)] = .5
    else: y[:n(HEAD)] = body[-n(PRE) - n(HEAD):-n(PRE)]
    return y


def texture(x, xf=1.5):
    """A bed: the material after the loop is folded over its start at equal power."""
    k = n(xf); t = np.linspace(0, np.pi / 2, k)[:, None]; y = x[:-k].copy()
    y[:k] = y[:k] * np.sin(t) + x[-k:] * np.cos(t)
    return y


def best_loop(x, lo, hi, ctx=1.):
    """Cut a rhythmic take where one second before and after the cut sound most alike."""
    hop, f = 480, []; m = x.mean(1); w = np.hanning(2048); fr = np.fft.rfftfreq(2048, 1 / SR); e = np.geomspace(40, 8000, 25)
    for i in range(0, len(m) - 2048, hop):
        p = np.abs(np.fft.rfft(m[i:i + 2048] * w)) ** 2
        f.append([10 * np.log10(p[(fr >= a) & (fr < b)].sum() + 1e-7) for a, b in zip(e, e[1:])])
    f = np.array(f); c = int(ctx * SR / hop); best = (1e9,)
    for a in range(c, len(f) - c - int(lo * SR / hop), 3):
        for b in range(a + int(lo * SR / hop), min(len(f) - c, a + int(hi * SR / hop)), 1):
            d = np.abs(f[a - c:a + c:4] - f[b - c:b + c:4]).mean()
            if d < best[0]: best = (d, a, b)
    d, a, b = best; k = n(.12); a, b = a * hop + 1024, b * hop + 1024; t = np.linspace(0, np.pi / 2, k)[:, None]
    y = x[a:b].copy(); y[-k:] = y[-k:] * np.cos(t) + x[a - k:a] * np.sin(t)
    return y


def score(name, blocks, xf=.035, early=0.):
    """Bars of a take, re-ordered. Block = (first bar, last bar, gain dB, nudge s): nudge puts the players' downbeat on
    the grid. Splices are equal-power and finish just before the downbeat, so its attack is never touched; `early` seconds
    before it, when a pick-up note to a bar that is no longer there has to go."""
    src = raw(name); src = np.concatenate([np.zeros((SR, 2)), src, np.zeros((SR, 2))])
    lead, k, e = n(.008), n(xf), n(early); edits, y, bars = [], [], 0
    cut = lambda bar, nudge: SR + n(bar * BAR + nudge) - lead
    t = np.linspace(0, np.pi / 2, k)[:, None]
    for i, (a, b, g, nudge) in enumerate(blocks):
        c, _, g2, nd2 = blocks[(i + 1) % len(blocks)]                        # what follows, round the loop too
        m = n((bars + b - a) * BAR) - n(bars * BAR); s = cut(a, nudge); seg = src[s:s + m] * lin(g)
        if c != b or g2 != g or nd2 != nudge:                                # the next bar is not this take's next bar
            q = cut(c, nd2); new = src[q - k - e:q] * lin(g2); new[:k] *= np.sin(t); seg[-k - e:len(seg) - e] *= np.cos(t); seg[len(seg) - e:] = 0; seg[-k - e:] += new
            edits.append((bars + b - a) * BAR)
        y.append(seg); bars += b - a
    y = np.concatenate(y); edits = [q % (bars * BAR) for q in edits]
    return np.roll(y, -lead, 0), bars, edits


# ---------------------------------------------------------------- the pieces
# music: about -20 LUFS. Beds sit under it, the things in the shops are levelled alike and placed by the page.

def m_street():  # groove 8 bars, dulcimer 8, groove 8, dulcimer 8: it used to arrive after a minute
    return score('m-street', [(12, 20, 0, .004), (20, 28, 2.5, -.016), (4, 12, 0, .004), (28, 36, 2.5, -.016)])
def m_run():     # the 16 bars before the energy drops, rotated so that phrases start with the street's
    return score('m-run', [(4, 19, 0, -.022), (3, 4, 0, -.022)])
def m_hush():    # the plucked middle and the quieter answer to it; long tails, so a long splice
    return score('m-hush', [(4, 20, 0, -.022), (20, 28, 5, -.022)], .6, .5)
def m_on():      # without the piano breakdown at 49 s: it opens full and stays there
    return score('m-on', [(0, 16, 0, .006), (22, 38, .5, .006)])
def m_out():
    x = hp(raw('m-out'), 28); return fades(x[n(.15):], .004, 3.)


def rain():    return texture(ride(hp(raw('a-rain', 2, 25.5), 45)))
def city():    return texture(ride(hp(raw('a-city', 2, 28), 32)), 2.)
def nylon():   return texture(tame(ride(hp(raw('a-umbrella', 3, 23.5), 90)), 14))
def clocks():  return texture(mono(ride(hp(raw('a-clocks', .5, 25), 150), 4)), .8)
def laundry(): return texture(mono(ride(hp(raw('a-laundry', 5, 27.5), 38), 2.5)))
def kitchen(): return texture(mono(tame(hp(raw('a-cafe', 1, 21), 90), 13)))
def mahjong(): return texture(mono(tame(ride(hp(raw('a-mahjong2', 1.2, 23), 200), 2.5, 9), 15)), .8)
def sewing():  return texture(mono(tame(hp(raw('a-sewing', .4, 23.2), 60), 17)), .5)
def karaoke(): return best_loop(mono(hp(raw('a-karaoke', 1.5), 40)), 18, 27)


def push():
    """The take is nearly all below 60 Hz, so a laptop would play nothing: add its overtones and a tail of moving air."""
    x = mono(raw('f-push', .285, 1.0)); y = np.zeros((n(1.5), 2)); put(y, x, 0)
    put(y, bp(np.tanh(6 * x), 110, 900), 0, -7)
    t = np.arange(n(1.25)) / SR; air = bp(rng.standard_normal((len(t), 2)), 180, 1500) * (np.exp(-t * 4.2) * (1 - np.exp(-t * 40)) * (.88 + .12 * np.sin(2 * np.pi * (7 * t - 1.5 * t * t))))[:, None]
    sub = np.sin(2 * np.pi * (62 * t - 11 * t * t)) * np.exp(-t * 6) * (1 - np.exp(-t * 60))
    put(y, air / np.abs(air).max(), .12, -21); put(y, np.repeat(sub[:, None], 2, 1), .12, -20)
    return fades(y, .001, .4)
def pushsoft():
    x = mono(raw('f-pushsoft', .24, .9)); return fades(x + bp(np.tanh(14 * x), 120, 800) * lin(-15), .001, .3)


def boxes(): return fades(join(raw('f-boxes', .33, 1.12), raw('f-boxes', 1.98, 3.75), .06), .002, .5)
def box1():  return fades(raw('f-box1', .305, .95), .002, .3)
def stool(): return fades(raw('f-stool', .195, 1.0), .001, .2)
def glass(): return fades(hp(raw('f-glass', .235, 1.85), 80), .001, .5)
def glassbig(): return fades(hp(raw('f-glassbig', .0, 4.8), 60), .002, 1.2)
def shriek():
    """The take is one glassy whistle at 3.5 kHz. Two slower copies underneath give it a throat; a little drive joins them."""
    x = mono(hp(raw('f-shriek', .9, 7.1), 300)); x /= x.std(); m = len(x)
    y = lp(x, 3600, 1) * .4 + speed(x, .5)[:m] * .9 + speed(x[::-1], .25)[:m] * .8; y = np.tanh(y * .55) + bp(rng.standard_normal((m, 2)), 900, 4200) * .06 * np.abs(y)
    return texture(mono(lp(hp(y, 300), 6500, 1)), .7)


def pen():
    a = pieces(hp(raw('f-pen', .05, 7.6), 110), -52, .05); b = [speed(q, 1.05) for q in rng.permutation(np.array(a, object))]
    return texture(mono(chain(a + b)), .05)
def pen1(): return fades(hp(raw('f-pen', .045, .47), 100), .002, .12)
def pen2(): return fades(hp(raw('f-pen', 5.185, 5.74), 140), .002, .1)
def pen3(): return fades(hp(raw('f-pen', 3.74, 4.12), 100), .002, .12)
def paper(): return fades(hp(raw('f-paper2', .26, 1.6), 120), .03, .55)


def squeak():
    """Rubbing from one take, squeaks from another, each told twice in another order so that nine seconds pass before a repeat."""
    a = pieces(hp(raw('f-squeak'), 250), -58, .06); a = chain(a + [speed(q, .93) for q in a[::-1]] + [speed(q, 1.08) for q in rng.permutation(np.array(a, object))], .02)
    b = hp(raw('f-rub', .15, 4.9), 250); b = join(b, speed(b[::-1], .96), .3); m = min(len(a), len(b)); a, b = a[:m], b[:m]
    return texture(ride(a / a.std() + b / b.std() * .55, .8, 5), .15)


def noise(sec, lo, hi): x = bp(rng.standard_normal((n(sec), 2)), lo, hi); return x / np.abs(x).max()


def dooropen():
    """Push bar, then the seal lets go and the closer breathes out. No take held a door that stays open."""
    y = np.zeros((n(1.5), 2)); put(y, fades(raw('f-door', .145, .62), .001, .25), 0)
    put(y, fades(hp(raw('f-dooropen2', .97, 1.2), 200), .004, .12), .13, 9)
    t = np.linspace(0, 1, n(1.2))[:, None]
    put(y, mono(noise(1.2, 350, 2600)) * np.sin(np.pi * t ** .55) ** 2 * (1 - t), .2, -22)
    put(y, mono(noise(1.2, 45, 190)) * np.sin(np.pi * t ** .5) ** 2, .12, -15)
    return fades(y, .001, .4)
def doorbell(): return fades(hp(raw('f-doorbell', .045, 1.5), 300), .001, .6)


def umbrella(): return fades(hp(raw('f-umbrella', .285, 1.0), 60), .002, .3)
def steam():
    x = hp(raw('f-steam', .045, 2.22), 80); t = np.linspace(0, 2.175, len(x)); return fades(x * np.minimum(1, np.exp(-(t - .75) * 2.1))[:, None], .002, .4)
def coins(): return fades(hp(raw('f-coins', .395, 1.62), 120), .001, .15)
def thought():
    """The take let go of the breath a second before the click. Here it is still drawing in when it shuts."""
    x = hp(raw('f-thought', .3, 4.2), 90); y = join(x[:n(1.75)], x[n(2.72):], .12); t = np.arange(len(y)) / SR; hit = int(np.argmax(np.abs(y).max(1))) / SR
    return fades(y * lin(np.interp(t, [0, .9, hit - .03, hit - .012, hit + .3], [0, 0, 9, -5, 0]))[:, None], .05, .7)
def crowd(): return fades(hp(raw('f-crowd', .1, 4.95), 130), .15, .7)
def cat(): return fades(hp(raw('f-cat', .265, 1.5), 200), .006, .12)


def buzz(sec, f0=100., sag=0., tone=.14):
    """Mains hum as a 50 Hz city makes it: the recorded transformer, gated twice a cycle, over a little 100 Hz."""
    t = np.arange(n(sec)) / SR; ph = 2 * np.pi * (f0 * t - sag * t * t / 2); amp = [.5, 1, .3, .5, .2, .2, .1, .1]
    h = sum(a * np.sin(ph * (i + 1) + i * i * .7) for i, a in enumerate(amp)); open_ = (.25 + .75 * np.abs(np.sin(ph / 2 + .4)) ** 2.5)[:, None]
    far = lambda a, b: chain([raw('f-neonbuzz', a, b)] * int(np.ceil(sec / (b - a - .1)) + 1), .1)[:len(t)]
    body, fizz = far(2.8, 4.7), hp(far(.3, 2.2), 2500); drift = 1 + .12 * smooth(rng.standard_normal(len(t)), .05)[:, None] * np.sqrt(n(.05))
    return (body / body.std() * .1 * open_ + fizz / fizz.std() * .035 * open_ + h[:, None] * tone) * drift


def neonon():
    """Relay, three stutters, a breath, then the tube holds. Built from three takes, because none stuttered on time."""
    y = np.zeros((n(2.9), 2)); b = buzz(2.9); g = np.zeros(len(y)); tick = fades(hp(raw('f-neon-on2', .145, .2), 900), .0005, .02)
    for at, d, a, tg in ((.0, .05, .5, 13), (.23, .09, .8, 17), (.40, .045, .6, 14), (.74, 0, 0, 18)):
        m = n(d); g[n(at):n(at) + m] = a * np.linspace(1, .4, m) * (.8 + .4 * rng.random()); put(y, tick, at, tg)
    i = n(.74); t = np.arange(len(y) - i) / SR; g[i:] = (.7 + .6 * np.exp(-t * 7)) * (1 - np.exp(-t * 120)) * np.clip((2.1 - t) / 1.5, 0, 1) ** 1.5
    y += b * smooth(g, .002)[:, None]; relay = fades(raw('f-neon-on', .15, .42), .001, .15); put(y, relay, 0, 3); put(y, relay, .735, 7)
    return fades(y, .0005, .1)
def neonoff():
    """Relay, and the hum it was holding up goes out from under it."""
    y = np.zeros((n(2.0), 2)); put(y, fades(raw('f-neon-off', .345, 1.6), .0005, 1.0), 0)
    t = np.arange(n(1.3)) / SR; put(y, lp(buzz(1.3, 100, 7, .1), 1500, 1) * (np.exp(-t * 4.2) * (1 - np.exp(-t * 150)))[:, None], .02, 2)
    return fades(y, .0005, .5)


def tram():
    """Three takes of rolling, none of which ever left. Flatten them, then drive a 9 m tram past at 8 m/s: distance sets
    level, brightness and pitch. Closest at 4.0 s."""
    flat = lambda x: x / np.sqrt(smooth((x ** 2).mean(1), .7))[:, None]
    base = join(flat(raw('f-tram3', 4.8, 11.9)), flat(raw('f-tram2', 5.6, 9.9)), .8); base = mono(hp(base, 34))
    grind = mono(hp(flat(raw('f-tram', 6.6, 9.9)), 120)); dur = 10.; t = np.arange(n(dur)) / SR
    x = np.zeros((n(dur) + SR, 2)); put(x, base[:len(x)], 0); g = np.hanning(len(grind))[:, None]; put(x, grind * g, 2.35, -3)
    d = lambda o: np.sqrt(3.2 ** 2 + (8 * (t - 4) + o) ** 2); a = np.mean([3.2 / d(o) for o in np.linspace(-4.5, 4.5, 9)], 0)
    near = d(0); warp = t - (near - near[0]) / 343; x = CubicSpline(np.arange(len(x)) / SR, x)(np.clip(warp, 0, len(x) / SR - .01))
    x = x + hp(x, 1800, 1) * .5; far, mid = lp(x, 600, 1), lp(x, 3200, 1); u = np.clip(np.log2(near / 3.2) / 3.4, 0, 1)[:, None]
    x = np.where(u < .5, x * (1 - 2 * u) + mid * 2 * u, mid * (2 - 2 * u) + far * (2 * u - 1))
    return fades(x * (a ** 1.15)[:, None], .5, 1.6)
def bell():
    """The two strikes brought closer and a tone lower: a foot gong, not a hand bell."""
    x = raw('f-bell2'); y = join(x[n(.042):n(.335)], x[n(.483):n(2.9)], .012); t = np.arange(0, len(y) - 1, .89)
    y = CubicSpline(np.arange(len(y)), y)(t); return fades(lp(hp(y, 120), 7000, 1), .0005, .9)


# name: (maker, kind, target LUFS, channels, kbit/s, cues)
SET = {
    'street': (m_street, 'score', -20, 2, 112), 'run': (m_run, 'score', -20, 2, 112), 'hush': (m_hush, 'score', -22, 2, 112),
    'out': (m_out, 'once', -23, 2, 112), 'on': (m_on, 'score', -18, 2, 112),
    'rain': (rain, 'bed', -27, 2, 112), 'city': (city, 'bed', -29, 2, 96), 'nylon': (nylon, 'bed', -26, 2, 96),
    'clocks': (clocks, 'bed', -25, 1, 64), 'mahjong': (mahjong, 'bed', -24, 1, 64), 'kitchen': (kitchen, 'bed', -25, 1, 64),
    'karaoke': (karaoke, 'bed', -24, 1, 56), 'sewing': (sewing, 'bed', -24, 1, 64), 'laundry': (laundry, 'bed', -25, 1, 64),
    'shriek': (shriek, 'bed', -20, 1, 80), 'pen': (pen, 'bed', -26, 1, 80), 'squeak': (squeak, 'bed', -25, 2, 96),
    # one-shots: loudest 400 ms
    'push': (push, 'shot', -15, 2, 112), 'pushsoft': (pushsoft, 'shot', -20, 1, 80), 'boxes': (boxes, 'shot', -18, 1, 80),
    'box1': (box1, 'shot', -20, 1, 80), 'stool': (stool, 'shot', -22, 1, 80), 'glass': (glass, 'shot', -17, 1, 96),
    'glassbig': (glassbig, 'shot', -16.5, 2, 112), 'pen1': (pen1, 'shot', -25, 1, 80), 'pen2': (pen2, 'shot', -25, 1, 80),
    'pen3': (pen3, 'shot', -25, 1, 80), 'paper': (paper, 'shot', -26, 2, 96), 'dooropen': (dooropen, 'shot', -19, 2, 112),
    'doorbell': (doorbell, 'shot', -21, 1, 96), 'umbrella': (umbrella, 'shot', -20, 2, 96), 'steam': (steam, 'shot', -20, 1, 80),
    'coins': (coins, 'shot', -20, 1, 80), 'neonon': (neonon, 'shot', -20, 1, 80), 'neonoff': (neonoff, 'shot', -19, 1, 80),
    'thought': (thought, 'shot', -22, 2, 96), 'crowd': (crowd, 'shot', -23, 1, 80), 'tram': (tram, 'shot', -18, 1, 80),
    'bell': (bell, 'shot', -18, 1, 96), 'cat': (cat, 'shot', -21, 1, 80),
}


# ---------------------------------------------------------------- write, decode, measure

def encode(y, name, ch, kbps):
    y = y.mean(1) if ch == 1 else y
    with tempfile.TemporaryDirectory() as d:
        sf.write(f'{d}/a.wav', y, SR, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{d}/a.wav', '-map_metadata', '-1', '-id3v2_version', '0', '-c:a', 'libmp3lame', '-b:a', f'{kbps}k',
                        '-compression_level', '0', str(OUT / f'{name}.mp3')], check=True)


def decode(name):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(OUT / f'{name}.mp3'), '-f', 'f32le', '-ar', str(SR), '-'], capture_output=True, check=True)
    x = np.frombuffer(p.stdout, '<f4').reshape(-1, SET[name][3]).astype(float)
    return np.repeat(x, 2, 1) if x.shape[1] == 1 else x                              # mono is heard in both ears


def ebur(name):  # ffmpeg's own meter, not the one that set the levels
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(OUT / f'{name}.mp3'), '-af', 'ebur128=peak=true:framelog=quiet:dualmono=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+|-inf) LUFS', e)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS', e)[-1])


BANDS = np.geomspace(60, 12000, 13)
def bands(x):
    m = x.mean(1); p = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR)
    return np.array([10 * np.log10(p[(f >= a) & (f < b)].sum() + 1e-6) for a, b in zip(BANDS, BANDS[1:])])


def seam(y, at, others, w=.1):
    """How the sound changes across the cut at sample `at` (100 ms before against 100 ms after), next to the same
    measure at comparable moments of the loop: bar lines for the score, anywhere for a bed."""
    k = n(w)
    diff = lambda i: (abs(float(db(y[i:i + k].std()) - db(y[i - k:i].std()))), float(np.abs(bands(y[i - k:i]) - bands(y[i:i + k])).mean()))
    here = diff(at); rest = np.array([diff(i) for i in others if k < i < len(y) - k])
    return {'level_step_db': round(here[0], 2), 'spectral_step_db': round(here[1], 2),
            'elsewhere_level_step_db': [round(float(v), 2) for v in np.percentile(rest[:, 0], (50, 95))],
            'elsewhere_spectral_step_db': [round(float(v), 2) for v in np.percentile(rest[:, 1], (50, 95))]}


def measure(name, kind, L, bars, edits, cue):
    x = decode(name); i, p = ebur(name); size = (OUT / f'{name}.mp3').stat().st_size
    r = {'bytes': size, 'file_s': round(len(x) / SR, 3), 'lufs_i': i, 'lufs_max_400ms': round(loud(x)[1], 1), 'true_peak_dbtp': p}
    if name in CUES: r['cue_s'] = cue or round(int(np.argmax(np.abs(x).max(1))) / SR, 3)
    if kind in ('score', 'bed'):
        o = 0
        if kind == 'score': o = int(np.argmax(np.abs(x[:n(.09)]).max(1))) - n(PIP); r['bars'] = bars; r['decoder_offset_samples'] = o
        s = o + n(HEAD + PRE); m = L; e = s + m
        w = np.abs(x[s - n(.3):s] - x[e - n(.3):e]).max(1); j = s - n(.3) + int(np.argmin(np.maximum(w[:-1], w[1:]))) + 1   # jump here
        a, b = x[s - n(.3):s + n(.15)], x[e - n(.3):e + n(.15)]                      # same music, one period apart
        r |= {'loop_s': round(m / SR, 6), 'bar1_s' if kind == 'score' else 'start_s': round(s / SR, 5), 'loop_start_s': round(j / SR, 5), 'loop_end_s': round((j + m) / SR, 5),
              'period_error_db': round(float(db((a - b).std()) - db(a.std())), 1)}
        y = np.concatenate([x[s:j + m], x[j:j + m], x[j:j + SR]]); q0 = j + m - s        # as played: the end meets the start
        step = BAR if kind == 'score' else m / SR / 40.7
        grid = [n(k * step) for k in range(1, int(m / SR / step)) if min(abs(k * step - q) for q in edits + [0]) > .05]
        # A click would be a jump the music itself does not make. The file also holds this instant uncut (PRE runs into
        # the loop), so compare the sharpest corner within 1 ms at the wrap with the same instant uncut. 1 = nothing added.
        g = n(.001); corner = lambda v, i: float(np.abs(np.diff(v[i - g:i + g], 2, axis=0)).max())
        r['wrap'] = {'click': round(corner(y, q0) / max(corner(x, j), corner(x, j + m), 1e-9), 2), 'corner_dbfs': round(float(db(corner(y, q0))), 1)} | seam(y, m, grid)
        if edits: r['edits'] = [{'at_s': round(q, 3), **seam(y, n(q) if q > .5 else m, grid)} for q in edits]
    return r


CUES = {'tram': 4.0, 'thought': None, 'neonon': .74}      # None: the loudest sample

if __name__ == '__main__':
    RAW = Path(sys.argv[1]); only = sys.argv[2:]; OUT.mkdir(parents=True, exist_ok=True)
    path = HERE / 'report.json'; rep = json.loads(path.read_text()) if path.exists() and only else {'files': {}}
    for name, (make, kind, target, ch, kbps) in SET.items():
        if only and name not in only: continue
        rng = np.random.default_rng(zlib.crc32(name.encode())); y = make(); L, bars, edits = None, None, []
        if kind == 'score': y, bars, edits = y
        if ch == 1: y = mono(y)
        if kind in ('score', 'bed'):
            L = len(y); y = level(np.concatenate([y[-SR:], y, y[:SR]]), target, 0)[SR:-SR]; y = periodic(y, kind == 'score')
        else: y = level(y, target, 1 if kind == 'shot' else 0)
        encode(y, name, ch, kbps); rep['files'][name] = r = {'kind': kind, 'channels': ch, 'kbps': kbps} | measure(name, kind, L, bars, edits, CUES.get(name))
        print(f"{name:9s} {r['bytes'] / 1000:7.0f} KB {r['file_s']:6.1f} s  I {r['lufs_i']:6.1f}  max {r['lufs_max_400ms']:6.1f}  TP {r['true_peak_dbtp']:5.1f}", end='')
        if L: w = r['wrap']; print(f"  loop {r['loop_s']:.3f} period {r['period_error_db']} dB click x{w['click']} ({w['corner_dbfs']} dBFS) level {w['level_step_db']} of {w['elsewhere_level_step_db']} spec {w['spectral_step_db']} of {w['elsewhere_spectral_step_db']}", end='')
        print(flush=True)
    rep['files'] = {k: rep['files'][k] for k in SET if k in rep['files']}
    rep['total_bytes'] = sum(r['bytes'] for r in rep['files'].values()); path.write_text(json.dumps(rep, indent=1))
    print('total', round(rep['total_bytes'] / 1e6, 2), 'MB')
    # The page keeps its own copy of the loop lengths; a wrong one is a hiccup every few seconds that no click test sees.
    js = (HERE.parents[1] / 'js' / 'sound.js').read_text(encoding='utf-8'); table = lambda name: dict(re.findall(r'(\w+): ([\d.]+)', re.search(rf'const {name} = {{(.*?)}}', js).group(1)))
    beds, bars = table('BEDS'), table('SCORE'); bad = [k for k, r in rep['files'].items() if 'loop_s' in r and (int(bars[k]) != r['bars'] if 'bars' in r else abs(float(beds[k]) - r['loop_s']) > 2e-5)]
    if bad: sys.exit(f'js/sound.js has another loop length for: {bad}')
