# Soundtrack for "The Great Molasses Flood": synthesized SFX + an original march-style score + the narration, mixed
# to -15 LUFS. Synthesis modules (dsp, instruments, sfx_gen) are from the MIT-licensed cartoon-3d-short skill.
# Usage: python3 -I build_audio.py <narration.wav> <words.json> <out_dir>
import sys, os, json, re
import numpy as np
from scipy import signal, ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dsp import SR, ns, tt, dbg, rng, lp, hp, bp, place, st, pan, fades, colored, read_wav, write_wav, integrated, true_peak, smooth_noise
import instruments as I
import sfx_gen as S

FPS = 30; DUR = 2190 / FPS
CEIL = -1.2; CEIL_DBTP = CEIL
exec(open(os.path.join(HERE, "_limiter.txt")).read())  # limiter(x) -> (y, gain curve)

voice_path, words_path, out_dir = sys.argv[1:4]
W = json.load(open(words_path))
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
def wt(line, w, nth=0):
    l = [x for x in W if x["line"] == line and norm(x["w"]) == norm(w)]
    return (l[nth] if nth < len(l) else next(x for x in W if x["line"] == line))["s"]
def line_t(i): return next(x for x in W if x["line"] == i)["s"]
N = ns(DUR)
R = rng(2019)

def mono_noise(n, slope=-1.0): return colored(n, R, slope)

# ------------------------------------------------------------------ voice
v, vsr = read_wav(voice_path)
v = st(v)
if vsr != SR: v = signal.resample_poly(v, SR, vsr, axis=-1)
if v.shape[1] < N: v = np.pad(v, ((0, 0), (0, N - v.shape[1])))
v = v[:, :N]
v_ref = integrated(v)

# speech spans for ducking
spans = []
for x in W:
    if spans and x["s"] - spans[-1][1] < 0.3: spans[-1][1] = x["e"]
    else: spans.append([x["s"], x["e"]])

# ------------------------------------------------------------------ music
M = np.zeros((2, N)); mr = rng(77)
BPM = 112; Q = 60.0 / BPM
m2f = I.m2f
# C major march: scale degrees -> midi
MAJ = [0, 2, 4, 5, 7, 9, 11]
def deg(d, base=60):
    o, k = divmod(d, 7); return base + 12 * o + MAJ[k]
TUNE = [4, 4, 5, 4, 7, 6, 4, 2,   2, 2, 3, 2, 5, 4, 2, 0,   4, 4, 5, 4, 7, 9, 7, 4,   5, 4, 2, 1, 0, 0, 0, None]  # 32 eighths (4 bars of 4/4 -> 8 per bar? 2 bars/8 notes) 
CH = [(0, 4, 7), (3, 5, 7), (4, 6, 8), (0, 2, 4)]  # I, IV, V, I (degrees)

def bar_march(t0, bars, melody=("glock", "fife"), tuba=True, snare_v=0.35, after=True, vel=0.7, key=0, base=60):
    """one march bar = 4 quarter notes; tuba on 1&3 (root/fifth), brass after-beats on 2&4, snare on every beat"""
    for b in range(bars):
        tb = t0 + b * 4 * Q
        chord = CH[(b // 2) % 4]
        root = deg(chord[0] - 7, base - 12) + key
        fifth = root + 7
        for k in range(4):
            tk = tb + k * Q
            if tuba and tk < DUR - 0.5:
                place(M, I.brass(m2f(root if k % 2 == 0 else fifth), 0.28, 0.55 * vel, mr, "tuba"), tk, 0.8)
            if after and k % 2 == 1:
                for d in chord:
                    place(M, I.brass(m2f(deg(d, base) + key), 0.16, 0.35 * vel, mr, "horn"), tk, 0.22)
            if snare_v > 0:
                place(M, I.snare(snare_v * vel, mr), tk, 0.5)
                place(M, I.snare(snare_v * 0.6 * vel, mr), tk + Q / 2, 0.35)
        # melody: 8 eighths per bar from TUNE
        for k in range(8):
            d = TUNE[((b % 4) * 8 + k) % len(TUNE)]
            if d is None: continue
            tk = tb + k * Q / 2
            f = m2f(deg(d, base + 12) + key)
            if "glock" in melody: place(M, I.glock(f, 0.45 * vel, mr, 1.0), tk, 0.7)
            if "fife" in melody: place(M, I.fife(f, Q / 2 * 0.9, 0.5 * vel, mr), tk, 0.5)

def sec(t0, t1, **kw):
    bars = max(1, int((t1 - t0) // (4 * Q)))
    bar_march(t0, bars, **kw)

L = line_t
BURST = wt(7, "bursts") - 0.15
FLASH = 4.5
# hook: timpani heartbeat + rising snare roll to the flash
for k in range(5): place(M, I.timpani(m2f(43), 0.75, mr), 0.45 + k * 0.85, 0.9)
for tr, vr in I.snare_roll(2.6, FLASH - 0.05, 0.2, 0.7, mr): place(M, I.snare(vr, mr), tr, 0.5)
place(M, I.cymbal(0.6, mr), FLASH, 0.55)
# calm ironic march: lines 1-4 (4.6-21.3)
sec(L(1) + 0.1, L(4) + 4.2, melody=("glock", "fife"), snare_v=0.22, vel=0.7)
# the company fix: sparse + trombone slide on "brown"
tb_t = wt(5, "brown")
for k, d in enumerate([4, 2, 0]): place(M, I.pluck(m2f(deg(d, 48)), 0.7, mr), L(5) + k * Q, 0.8)
place(M, I.brass(m2f(55), 0.8, 0.8, mr, "tuba", fall=7.0), tb_t - 0.1, 0.7)
# tension: line 6 -> burst : pedal + timpani + snare roll
place(M, I.pad([m2f(36), m2f(43), m2f(48)], BURST - L(6) + 0.4, 0.7, mr, att=2.0, rel=0.2), L(6) - 0.1, 0.9)
for tr in np.arange(L(6) + 1.0, BURST - 0.1, Q * 2): place(M, I.timpani(m2f(40), 0.8, mr), tr, 0.9)
for tr, vr in I.snare_roll(wt(6, "rivets") - 0.1, BURST - 0.05, 0.15, 0.85, mr): place(M, I.snare(vr, mr), tr, 0.5)
# dead beat at the burst, then a fast march for the flood (minor feel: key shift down 3 semitones with low brass)
place(M, I.timpani(m2f(36), 1.0, mr), BURST, 1.3); place(M, I.cymbal(0.9, mr), BURST, 0.8)
sec(BURST + 0.5, L(9) - 0.1, melody=("fife",), snare_v=0.5, vel=0.8, key=-3, after=True)
# somber: 21 dead / 150 hurt
place(M, I.pad([m2f(48), m2f(55), m2f(60), m2f(64)], L(10) - L(9) + 0.2, 0.55, mr, att=1.2, rel=0.8), L(9) - 0.1, 0.8)
for k, d in enumerate([2, 0, 1, 0]): place(M, I.vibes(m2f(deg(d, 72) - 3), 0.5, mr, 1.8), L(9) + 0.3 + k * 0.8, 0.7)
# elephants / pressure: playful pizzicato march
for b in range(int((L(12) - L(10)) // (2 * Q)) - 0):
    tk = L(10) + b * 2 * Q
    place(M, I.pluck(m2f(deg(0 if b % 2 == 0 else 4, 36)), 0.8, mr, 0.5), tk, 0.9)
    place(M, I.pluck(m2f(deg(7 if b % 2 == 0 else 9, 60)), 0.6, mr, 0.5), tk + Q, 0.5)
    place(M, I.pluck(m2f(deg(4, 60)), 0.5, mr, 0.4), tk + 1.5 * Q, 0.4)
# court: serious, slower march, low brass + timpani on the verdict words
sec(L(12), L(13) - 0.05, melody=("fife",), snare_v=0.3, vel=0.55, key=-5, tuba=True)
place(M, I.timpani(m2f(41), 0.9, mr), wt(12, "badly") - 0.05, 1.0)
# engineers sign: hopeful brighter march
sec(L(13) - 0.05, L(14) - 0.05, melody=("glock", "fife"), snare_v=0.25, vel=0.7, key=2)
for tt_ in (wt(13, "sign"), wt(13, "off"), wt(13, "plans")): place(M, I.timpani(m2f(45), 0.75, mr), tt_, 0.8)
# harbour brown: wistful pad + slow vibes
place(M, I.pad([m2f(45), m2f(52), m2f(57), m2f(60)], L(15) - L(14) + 0.3, 0.55, mr, att=1.0, rel=0.8), L(14) - 0.1, 0.8)
for k, d in enumerate([4, 2, 1, 0, 2]): place(M, I.vibes(m2f(deg(d, 72)), 0.45, mr, 1.6), L(14) + 0.5 + k * 0.85, 0.6)
# question: light march, last chord on the last word
tq = L(15)
place(M, I.pad([m2f(48), m2f(55), m2f(60), m2f(64)], DUR - tq - 0.4, 0.5, mr, att=0.5, rel=1.4), tq, 0.8)
for k, d in enumerate([4, 5, 4, 2]): place(M, I.pluck(m2f(deg(d, 72)), 0.55, mr, 0.6), tq + 0.1 + k * Q, 0.5)
place(M, I.cymbal(0.45, mr), wt(15, "no") if any(norm(x["w"]) == "no" for x in W if x["line"] == 15) else tq + 2.5, 0.35)

# duck the music under speech (-3 dB) and shape section levels (+3 dB vs the old standard): bed ~10 LU under the voice
duck = np.zeros(N)
for a, b in spans:
    i0, i1 = ns(max(0, a - 0.08)), ns(min(DUR, b + 0.12)); duck[i0:i1] = -3.0
duck = ndimage.uniform_filter1d(duck, ns(0.15))
M = M * dbg(duck)[None, :]
# music is silent exactly at the burst flash window and rides low over the hook words
def gain_win(x, t0, t1, db, f=0.05):
    g = np.zeros(N); g[ns(t0):ns(t1)] = db; g = ndimage.uniform_filter1d(g, ns(f)); return x * dbg(g)[None, :]
M = gain_win(M, FLASH + 0.05, FLASH + 0.35, -30.0)   # the flash is a hard cut
# static level: music 10 LU under voice
M *= dbg((v_ref - 10.0) - integrated(M)) if integrated(M) > -70 else 1.0

# ------------------------------------------------------------------ SFX
Sx = np.zeros((2, N)); sr = rng(555)
def at(x, t, g=-6.0, p=0.0): place(Sx, pan(x, p) if np.ndim(x) == 1 else x, t, dbg(g))
SHOT_START = [0, 63, 96, 135, 222, 312, 372, 427, 499, 582, 641, 682, 757, 803, 879, 936, 990, 1046, 1082, 1159, 1207, 1254, 1314, 1376, 1479, 1523, 1602, 1651, 1737, 1806, 1902, 1944, 2040, 2108]
ST = lambda i: SHOT_START[i - 1] / FPS
# hook: wave roar + shouts + flash whoosh
def roar(dur, level=1.0):
    n = ns(dur); x = hp(lp(mono_noise(n, -1.4), 700), 40) * level
    env = np.minimum(1, np.arange(n) / ns(0.6)) * np.minimum(1, (n - np.arange(n)) / ns(0.8))
    return x * env
at(roar(4.6, 0.9), 0.0, -9)
for t_ in (1.2, 2.0, 3.1): at(S.oof(sr, "oof"), t_, -12, sr.uniform(-0.7, 0.7)); at(S.whoa(sr), t_ + 0.4, -13, sr.uniform(-0.7, 0.7))
for k in range(5): at(S.wood_crack(sr), 1.6 + 0.55 * k, -14, sr.uniform(-0.6, 0.6))
at(S.whoosh(0.9, sr, 0.5), FLASH - 0.5, -8)
# calm lunchtime: gulls/harbour, kids, scooping, distant street
at(S.water_bed(ST(6) - ST(5), sr, close=0.3), ST(6) - 0.0, -20) if ST(6) > ST(5) else None
at(S.bird_chirps(ST(5) - 4.6, sr, 0.5), 4.6, -18)
at(S.breeze(8.0, sr, 0.6), 4.6, -22)
for k in range(6): at(S.stroll_step(sr, 0.6), ST(5) + 0.8 + 0.5 * k, -20, -0.5 + 0.2 * k)
for k in range(4): at(S.clink(sr), wt(4, "scoop") + 0.15 * k, -16, 0.4)
for k in range(3): at(S.babble(0.9, sr, 330, 1.2), ST(10) + 0.3 + 0.9 * k, -22, 0.5)   # kids with lollipops
# leak drips
for k in range(10): at(S.bubbles(0.12, sr, 30), ST(9) + 0.5 + 0.35 * k, -20, -0.3)
# painting: brush strokes
for k in range(6): at(S.whoosh(0.35, sr, 0.12, 700, 3000), wt(5, "paint") + 0.12 + 0.35 * k, -22)
# groan, rivets (machine-gun), burst
n_gr = wt(6, "groans") if any(norm(x["w"]) == "groans" for x in W if x["line"] == 6) else L(6)
at(S.creak(2.4, sr, 80, 160), L(6) - 0.2, 4)   # creak() output is very quiet, boost
at(S.bolt_strain(sr, 1.0), L(6) + 1.4, -8)
rv = wt(6, "rivets")
for k in range(36):
    tk = rv - 0.15 + k * 0.075 * (1 - 0.003 * k)
    at(S.clink(sr, f0=sr.uniform(900, 2600)) * 0.9, tk, -9, sr.uniform(-0.8, 0.8))
    if k % 3 == 0: at(S.wood_crack(sr) * 0.2, tk + 0.02, -14, sr.uniform(-0.8, 0.8))
at(S.bolt_snap(sr), BURST - 0.12, -6)
at(S.splash_big(sr) * 0.6, BURST, -5)
at(roar(5.5, 1.1), BURST, -8)
at(S.timber_tear(sr, 1.4), BURST + 0.2, -7)
# runners panic
for k in range(7): at(S.oof(sr, "oof"), BURST + 1.0 + 0.6 * k, -14, sr.uniform(-0.8, 0.8))
for k in range(4): at(S.whoa(sr), BURST + 1.4 + 0.9 * k, -14, sr.uniform(-0.8, 0.8))
for k in range(8): at(S.boot(sr, 1.2) * 0.8, ST(16) + 0.15 + 0.17 * k, -15, 0.2)
# crush / El / firehouse
at(S.timber_tear(sr, 1.2), ST(18) + 0.2, -6); at(S.wood_crack(sr), ST(18) + 0.4, -8); at(S.rattle(1.3, sr, heavy=True), ST(18) + 0.3, -9)
at(S.timber_tear(sr, 1.5), ST(19) + 0.3, -6); at(S.rattle(1.6, sr, heavy=True), ST(19) + 0.2, -7)
for k in range(3): at(S.clink(sr, f0=sr.uniform(400, 900), dur=0.6) * 1.2, ST(19) + 0.5 + 0.35 * k, -11)
at(S.wood_crack(sr), ST(20) + 0.3, -6); at(S.timber_tear(sr, 1.3), ST(20) + 0.4, -7)
# aftermath: quiet, harbour, 21 lanterns
at(S.water_bed(L(10) - ST(21), sr, close=0.4), ST(21), -24)
at(S.breeze(5.0, sr, 0.5), ST(21), -22)
# elephants: trumpet-ish brass blats + stomps
for k in range(5):
    at(I.brass(m2f(52 + (k % 3)), 0.9, 0.9, sr, "horn", scoop=-4.0), ST(24) + 0.6 + 0.9 * k, -17, sr.uniform(-0.6, 0.6))
for k in range(18): at(S.boot(sr, 0.9) * 0.7, ST(24) + 0.3 + 0.27 * k, -18, 0.1)
# water balloon: stretch squeak + pop
bs = wt(11, "balloon")
for k in range(5): at(S.swing_squeak(sr, 0.9, True), bs + 0.05 + 0.18 * k, -20)
pop = bp(R.standard_normal(ns(0.25)), 300, 6000, 1) * np.exp(-tt(0.25) / 0.02)
at(pop * 1.2, wt(11, "bursts") if any(norm(x["w"]) == "bursts" for x in W if x["line"] == 11) else ST(26) + 1.5, -9)
at(S.splash_big(sr) * 0.35, (wt(11, "bursts") if any(norm(x["w"]) == "bursts" for x in W if x["line"] == 11) else ST(26) + 1.5) + 0.05, -10)
# court: gavel, bomb fuse hiss, witnesses murmur, stamps
at(S.hammer_hit(sr, 0.6), ST(27) + 0.2, -10)
at(hp(R.standard_normal(ns(1.4)), 2500) * 0.12 * np.linspace(1, 0.4, ns(1.4)), wt(12, "bomb") - 0.2, -16)
at(S.hammer_hit(sr, 1.0), wt(12, "badly") - 0.02, -7)
at(S.babble(3.5, sr, 190, 1.0), ST(29), -23, -0.3)
for tt_ in (wt(13, "sign"), wt(13, "off"), wt(13, "plans")): at(S.hammer_hit(sr, 0.9), tt_ - 0.02, -8)
# harbour turns brown, smell
at(S.water_bed(L(15) - L(14) + 0.4, sr, close=0.3), L(14) - 0.2, -22); at(S.bird_chirps(3.0, sr, 0.3, "sparrow"), L(14) + 0.5, -24)
at(S.breeze(3.5, sr, 0.5), L(14) + 0.0, -22)
# closing question: light street ambience
at(S.breeze(3.4, sr, 0.4), L(15) - 0.1, -26)
# crowd "hurrah" none. page-turn whoosh on hard cuts into the court
for sh_ in (27, 31): at(S.whoosh(0.5, sr, 0.25), ST(sh_) - 0.25, -16)

Sx = fades(Sx, 0.0, 0.03)
# SFX bed level target: about 14 LU under the voice overall (peaks at crashes still stand out)
cur = integrated(Sx); Sx *= dbg((v_ref - 14.0) - cur) if cur > -70 else 1.0

# ------------------------------------------------------------------ master
mix0 = v + M + Sx
G = -15.0 - integrated(mix0)
for it in range(5):
    y, g3 = limiter(mix0 * dbg(G)); Lm = integrated(y)
    if abs(Lm + 15) < 0.03: break
    G += -15 - Lm
y = fades(y, 0.0, 0.05)
gr = -20 * np.log10(g3)
print('GR max %.2f dB, >0.5dB %.2f%%, >1.5dB %.2f%%' % (gr.max(), (gr > 0.5).mean() * 100, (gr > 1.5).mean() * 100))
os.makedirs(out_dir, exist_ok=True)
write_wav(os.path.join(out_dir, "mix.wav"), y)
print(json.dumps(dict(I=round(integrated(y), 2), TP=round(true_peak(y), 2), voice=round(integrated(v * dbg(G)), 2), music=round(integrated(M * dbg(G)), 2), sfx=round(integrated(Sx * dbg(G)), 2), dur=y.shape[1] / SR, G=round(G, 2))))
