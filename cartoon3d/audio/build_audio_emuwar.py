# Soundtrack for "The Great Emu War": narration + a simple march-style score + a handful of synthesized gunfire
# bursts, mixed to -15 LUFS. A smaller first pass than molasses's build_audio.py (no bespoke per-word SFX yet) —
# same DSP/instruments modules (MIT-licensed, from the cartoon-3d-short skill).
# Usage: python3 -I build_audio_emuwar.py <narration.wav> <words.json> <out_dir>
import sys, os, json
import numpy as np
from scipy import signal, ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dsp import SR, ns, tt, dbg, rng, lp, hp, bp, place, st, pan, fades, colored, read_wav, write_wav, integrated, true_peak
import instruments as I

CEIL = -1.2; CEIL_DBTP = CEIL
exec(open(os.path.join(HERE, "_limiter.txt")).read())  # limiter(x) -> (y, gain curve)

voice_path, words_path, out_dir = sys.argv[1:4]
W = json.load(open(words_path))
DUR = max(x["e"] for x in W) + 1.2
N = ns(DUR)
R = rng(2026)

# ------------------------------------------------------------------ voice
v, vsr = read_wav(voice_path)
v = st(v)
if vsr != SR: v = signal.resample_poly(v, SR, vsr, axis=-1)
if v.shape[1] < N: v = np.pad(v, ((0, 0), (0, N - v.shape[1])))
v = v[:, :N]
v_ref = integrated(v)

spans = []
for x in W:
    if spans and x["s"] - spans[-1][1] < 0.3: spans[-1][1] = x["e"]
    else: spans.append([x["s"], x["e"]])

# ------------------------------------------------------------------ music: a simple march, ducked under the voice
M = np.zeros((2, N)); mr = rng(42)
BPM = 108; Q = 60.0 / BPM
m2f = I.m2f
MAJ = [0, 2, 4, 5, 7, 9, 11]
def deg(d, base=57):
    o, k = divmod(d, 7); return base + 12 * o + MAJ[k]
TUNE = [0, 0, 2, 4, 2, 0, 4, 2, 0, 0, 2, 4, 5, 4, 2, 0]
t = 0.3
for i, d in enumerate(TUNE):
    if d is None: t += Q; continue
    note = I.brass(m2f(deg(d)), Q * 0.92, vel=0.55, r=mr, kind="tuba", rel=0.1)
    place(M, pan(note, -0.15), t, 0.5)
    t += Q
place(M, pan(I.timpani(m2f(45), vel=0.6, r=mr, dur=2.0), 0.1), 0.2, 0.35)

duck = np.ones(N)
for s0, s1 in spans:
    a, b = ns(s0), ns(s1)
    f = int(0.08 * SR)
    duck[max(0, a - f):a] *= np.linspace(1, 0.22, max(1, a - max(0, a - f)))
    duck[a:b] = 0.22
    duck[b:min(N, b + f)] *= np.linspace(0.22, 1, max(1, min(N, b + f) - b))
M *= duck

# ------------------------------------------------------------------ SFX: gunfire bursts during the firing window
FX = np.zeros((2, N))
def gunshot(r):
    """one Lewis-gun crack: a sharp noise transient + a short low thump, bandpassed and windowed"""
    dur = 0.18; n = ns(dur)
    crack = colored(n, r, slope=-0.3)
    env = np.exp(-np.arange(n) / (0.006 * SR))
    crack = bp(crack, 900, 4200) * env
    thump = colored(n, r, slope=-1.6) * np.exp(-np.arange(n) / (0.03 * SR))
    thump = lp(thump, 220)
    return (crack * 0.8 + thump * 1.1)

GUNS_AT, JAM_AT = 28.8, 44.5
tg = GUNS_AT
while tg < JAM_AT:
    place(FX, pan(gunshot(R), 0.1 * np.sin(tg)), tg, 0.6)
    tg += 0.14 + 0.1 * R.random()
# one dry "jam" click instead of a shot, right at the jam
place(FX, pan(bp(colored(ns(0.05), R, slope=-0.3), 1500, 5000) * np.exp(-np.arange(ns(0.05)) / (0.004 * SR)), 0.0), JAM_AT, 0.5)

mix = v + M + FX
mix, _ = limiter(mix)
peak_db = true_peak(mix)  # already dBTP
if peak_db > CEIL: mix *= 10 ** ((CEIL - peak_db) / 20)

os.makedirs(out_dir, exist_ok=True)
write_wav(os.path.join(out_dir, "mix.wav"), mix, bits=24)
print(f"mix.wav written: {DUR:.1f}s, voice LUFS {v_ref:.1f}, peak {true_peak(mix):.1f} dBTP")
