"""Narration for $0 on this computer: Kokoro-82M text-to-speech (Apache-2.0) via kokoro-onnx. No account, no API.

  scripts/py scripts/voice.py <project>          script.json -> data/narration.wav + data/lines.json (exact line times)
  scripts/py scripts/voice.py --list             voices that narrate well
  scripts/py scripts/voice.py --download         only fetch the model files (~340 MB, once)

script.json: { "voice": "am_michael", "speed": 1.05, "lead": 0.45, "outro": 0.9, "gap": 0.32,
               "lines": [ { "text": "What if you swallow gum?", "caps": "...", "gap": 0.3 }, ... ] }
One line = one CUT, not one sentence: a sentence can run across several lines ("It slides down your throat and lands
in your stomach," / "where acid gets to work on it."). Lines are grouped into whole sentences and each sentence is
spoken in ONE pass, so the intonation flows naturally; then every cut inside a sentence is found in the audio (snapped
to the nearest pause, else placed by length). "gap" (on a sentence's last line) = the pause after that sentence.
Write numbers the way they're SAID. Then run words.py for the word timings.
"""
import argparse, json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path
import numpy as np
from scipy.io import wavfile

HOME = Path(os.environ.get('FACELESS_HOME', Path.home() / '.faceless-shorts'))
KDIR = HOME / 'kokoro'
FILES = {
    'kokoro-v1.0.onnx': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx',
    'voices-v1.0.bin': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin',
}
GOOD = {
    'am_michael': 'US male, steady explainer (default)', 'am_puck': 'US male, lively, playful', 'am_fenrir': 'US male, deeper',
    'am_onyx': 'US male, low', 'af_heart': 'US female, warm (best overall)', 'af_bella': 'US female, bright',
    'af_nicole': 'US female, soft and close', 'bm_george': 'UK male, documentary', 'bm_fable': 'UK male, storyteller',
    'bf_emma': 'UK female, calm',
}
SR = 24000


def ensure_models():
    KDIR.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        p = KDIR / name
        if p.exists() and p.stat().st_size > 1_000_000: continue
        print(f'downloading {name} (once)...', flush=True)
        tmp = p.with_suffix('.part'); urllib.request.urlretrieve(url, tmp); tmp.rename(p)


def trim(x, thr=0.008):
    """cut leading/trailing silence so line start/end times are exact"""
    idx = np.where(np.abs(x) > thr)[0]
    if not len(idx): return x
    a = max(0, idx[0] - int(0.01 * SR)); b = min(len(x), idx[-1] + int(0.03 * SR)); return x[a:b]


def silences(x, thr=0.012, min_len=0.06):
    """pauses inside speech: [(start_s, end_s)] where the 10 ms RMS stays under thr for >= min_len"""
    hop = int(0.01 * SR); n = len(x) // hop
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1)); quiet = rms < thr * np.abs(x).max()
    out, st = [], None
    for f, q in enumerate(quiet):
        if q and st is None: st = f
        if (not q or f == n - 1) and st is not None:
            if (f - st) * 0.01 >= min_len: out.append((st * 0.01, f * 0.01))
            st = None
    return out


def _usage_file():
    return Path(__file__).resolve().parent.parent / 'state' / 'speechify_usage.json'


def _usage_get():
    """characters sent to Speechify this month (kept well under the free 500,000 so the plan never runs out unexpectedly)"""
    try:
        d = json.loads(_usage_file().read_text())
        return int(d['chars']) if d.get('month') == time.strftime('%Y-%m', time.gmtime()) else 0
    except Exception:
        return 0


def _usage_add(n):
    try:
        _usage_file().parent.mkdir(exist_ok=True)
        _usage_file().write_text(json.dumps({'month': time.strftime('%Y-%m', time.gmtime()), 'chars': _usage_get() + n}))
    except Exception:
        pass


class Refused(Exception):
    pass


def speechify_say(text, voice, speed, tmp):
    """one piece of narration from the Speechify API (free plan, 500,000 characters a month), as float samples at SR"""
    import base64, requests
    key = os.environ.get('SPEECHIFY_API_KEY', '').strip()
    if not key: raise Refused('no SPEECHIFY_API_KEY')
    if _usage_get() + len(text) > 400000: raise Refused('Speechify budget for this month is used (kept under the free limit)')
    last = None
    for _ in range(2):
        try:
            r = requests.post('https://api.speechify.ai/v1/audio/speech', timeout=90, json={'input': text, 'voice_id': voice, 'audio_format': 'mp3'},
                              headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
            if r.status_code in (401, 402, 403, 429): raise Refused(f'Speechify said HTTP {r.status_code}')
            r.raise_for_status()
            mp3, wav = Path(tmp) / 'speechify.mp3', Path(tmp) / 'speechify.wav'
            mp3.write_bytes(base64.b64decode(r.json()['audio_data']))
            cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', str(mp3)] + (['-filter:a', f'atempo={speed:.3f}'] if abs(speed - 1) > 0.01 else []) + ['-ar', str(SR), '-ac', '1', str(wav)]
            subprocess.run(cmd, check=True)
            x = wavfile.read(wav)[1].astype(np.float64) / 32768.0
            if len(x) < SR * 0.3: raise RuntimeError('empty audio')
            _usage_add(len(text))
            return trim(x)
        except Refused:
            raise
        except Exception as e:
            last = e; time.sleep(2)
    raise RuntimeError(f'speechify failed: {last}')


def edge_say(text, voice, speed, tmp):
    """one piece of narration through the free edge-tts library (Microsoft neural voice), as float samples at SR"""
    import asyncio, edge_tts
    rate = f'{round((speed - 1) * 100):+d}%'
    last = None
    for _ in range(3):
        try:
            mp3, wav = Path(tmp) / 'edge.mp3', Path(tmp) / 'edge.wav'
            asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(mp3)))
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(mp3), '-ar', str(SR), '-ac', '1', str(wav)], check=True)
            x = wavfile.read(wav)[1].astype(np.float64) / 32768.0
            if len(x) < SR * 0.3: raise RuntimeError('empty audio')
            return trim(x)
        except Exception as e:
            last = e; time.sleep(2)
    raise RuntimeError(f'edge-tts failed: {last}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?'); ap.add_argument('--list', action='store_true'); ap.add_argument('--download', action='store_true')
    ap.add_argument('--voice'); ap.add_argument('--speed', type=float)
    a = ap.parse_args()
    if a.list:
        for k, v in GOOD.items(): print(f'{k:12s} {v}')
        return
    ensure_models()
    if a.download: return
    if not a.project: ap.error('project folder missing')
    P = Path(a.project); S = json.loads((P / 'script.json').read_text())
    voice = a.voice or S.get('voice', 'am_michael'); speed = a.speed or S.get('speed', 1.0)
    (P / 'data').mkdir(exist_ok=True)
    # group the lines into whole sentences (a line ending in . ? ! closes one; "break": true forces a close)
    groups, cur = [], []
    for i, ln in enumerate(S['lines']):
        cur.append(i)
        if re.search(r'[.?!]["\')]*$', ln['text'].strip()) or ln.get('break') or i == len(S['lines']) - 1: groups.append(cur); cur = []

    def build(say, by_chars):
        out = [np.zeros(int(S.get('lead', 0.4) * SR))]; t = len(out[0]) / SR; lines = [None] * len(S['lines'])
        for g in groups:
            x = say(' '.join(S['lines'][i]['text'] for i in g))
            cuts = [0.0]
            if len(g) > 1:                                    # find each cut inside the sentence
                lens = np.array([len(S['lines'][i]['text']) if by_chars else len(say(S['lines'][i]['text'])) for i in g], dtype=float)
                pauses = silences(x)
                for c in np.cumsum(lens)[:-1] / lens.sum() * len(x) / SR:
                    near = [p for p in pauses if abs((p[0] + p[1]) / 2 - c) < 0.4]
                    if near: p = min(near, key=lambda p: abs((p[0] + p[1]) / 2 - c)); cuts.append((p[0], p[1]))
                    else: cuts.append((c, c))
            n = len(x) / SR
            for j, i in enumerate(g):
                st = 0.0 if j == 0 else cuts[j][1]; en = n if j == len(g) - 1 else cuts[j + 1][0]
                lines[i] = {'i': i, 'text': S['lines'][i]['text'], 'start': round(t + st, 3), 'end': round(t + en, 3)}
                print(f'{i:2d} {lines[i]["start"]:6.2f}-{lines[i]["end"]:6.2f}  {S["lines"][i]["text"]}', flush=True)
            gap = np.zeros(int(float(S['lines'][g[-1]].get('gap', S.get('gap', 0.3))) * SR))
            out += [x, gap]; t += (len(x) + len(gap)) / SR
        out.append(np.zeros(int(float(S.get('outro', 0.9)) * SR)))
        return out, lines

    res = None
    chain = [voice] + list(S.get('fallbacks', [S.get('fallback_voice', 'am_michael')]))
    for cand in chain:                                        # first voice that works for the WHOLE video is used (one voice per video)
        try:
            if cand.startswith('speechify:'):
                res = build(lambda text: speechify_say(text, cand[10:], speed, P / 'data'), True)
            elif cand.startswith('edge:'):
                res = build(lambda text: edge_say(text, cand[5:], speed, P / 'data'), True)
            else:
                from kokoro_onnx import Kokoro
                k = Kokoro(str(KDIR / 'kokoro-v1.0.onnx'), str(KDIR / 'voices-v1.0.bin'))
                lang = 'hi' if cand[:2] in ('hf', 'hm') else ('en-gb' if cand.startswith('b') else 'en-us')
                res = build(lambda text: trim(np.asarray(k.create(text, voice=cand, speed=speed, lang=lang)[0], dtype=np.float64)), False)
            voice = cand
            break
        except Exception as e:
            print(f'voice {cand} failed ({type(e).__name__}: {str(e)[:160]}), trying the next one', flush=True)
    if res is None: raise SystemExit('no voice worked')
    out, lines = res
    y = np.concatenate(out); y = y / (np.abs(y).max() + 1e-9) * 0.9
    wavfile.write(P / 'data/narration.wav', SR, (y * 32767).astype(np.int16))
    dur = len(y) / SR
    (P / 'data/lines.json').write_text(json.dumps({'duration': round(dur, 3), 'voice': voice, 'speed': speed, 'lines': lines}, indent=1))
    print(f'data/narration.wav ({dur:.2f} s, {voice} x{speed}) + data/lines.json. Next: words.py')


if __name__ == '__main__':
    main()
