"""Voice envelope + emphasis hits with librosa (ISC) -> data/voice_env.json
  python3 pipeline/envelope.py <project>
The engine reads it for real lip-sync (mouth opens with the actual loudness of the voice) and a small
body bounce on every emphasised syllable. Never fails the video: without librosa a numpy envelope is used."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile

P = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
FPS = 60
sr, y = wavfile.read(P / 'data/narration.wav')
y = y.astype(np.float32)
if y.ndim > 1:
    y = y.mean(axis=1)
y /= 32768.0 if np.abs(y).max() > 2 else 1.0
hop = int(sr / FPS)
src = 'numpy'
try:
    import librosa
    rms = librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop, center=True)[0]
    oenv = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    peaks = librosa.util.peak_pick(oenv, pre_max=6, post_max=6, pre_avg=18, post_avg=18, delta=float(oenv.mean() * 0.9), wait=int(0.38 * FPS))
    onsets = [float(p) / FPS for p in peaks]
    src = 'librosa ' + librosa.__version__
except Exception as e:
    n = len(y) // hop
    rms = np.sqrt((y[: n * hop].reshape(n, hop) ** 2).mean(axis=1))
    d = np.maximum(0, np.diff(rms, prepend=rms[0]))
    onsets, last = [], -9
    for i, v in enumerate(d):
        if v > d.mean() * 3 and i / FPS - last > 0.38:
            onsets.append(i / FPS); last = i / FPS
env = np.clip(rms / max(np.percentile(rms, 95), 1e-6), 0, 1)
env = np.convolve(env, np.array([0.25, 0.5, 0.25]), mode='same')          # a light smooth: no flicker
(P / 'data/voice_env.json').write_text(json.dumps({'fps': FPS, 'src': src, 'rms': [round(float(v), 3) for v in env], 'onsets': [round(o, 3) for o in onsets]}))
print(f'data/voice_env.json ({src}): {len(env)} frames, {len(onsets)} emphasis hits')
