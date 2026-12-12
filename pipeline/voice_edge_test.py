"""One-off: samples of Microsoft's neural voices through the free edge-tts library (no key, no account).

  python voice_edge_test.py   -> state/voice-samples/edge_<voice>.mp3 + edge-test.json
"""
import asyncio, json, time
from pathlib import Path
import edge_tts

OUT = Path(__file__).resolve().parent.parent / 'state' / 'voice-samples'
OUT.mkdir(parents=True, exist_ok=True)
TEXT = ("Four billion dollars vanished from one account in a single night. Nobody can explain how. "
        "And here's the strange part: according to the investigators, the money never actually left.")
WANT = ['en-IN-PrabhatNeural', 'en-IN-NeerjaNeural', 'en-IN-NeerjaExpressiveNeural', 'en-US-AndrewMultilingualNeural',
        'en-US-BrianMultilingualNeural', 'en-US-AvaMultilingualNeural', 'en-GB-RyanNeural']


async def main():
    report = {}
    voices = await edge_tts.list_voices()
    have = {v['ShortName']: v for v in voices}
    report['en_IN_voices'] = sorted(n for n in have if n.startswith('en-IN'))
    for name in WANT:
        if name not in have:
            report[name] = 'not offered'
            continue
        t = time.time()
        try:
            await edge_tts.Communicate(TEXT, name, rate='+8%').save(str(OUT / f'edge_{name}.mp3'))
            report[name] = f'ok {time.time() - t:.1f}s'
        except Exception as e:
            report[name] = f'failed {type(e).__name__}: {str(e)[:100]}'
        print(name, report[name], flush=True)
    (OUT / 'edge-test.json').write_text(json.dumps(report, indent=1))

asyncio.run(main())
