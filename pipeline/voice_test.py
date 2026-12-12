"""One-off: make a free sample of the open-source Indic Parler-TTS voice (Indian English) on a GitHub computer (CPU only).

  python voice_test.py   -> state/voice-samples/parler_male.mp3, parler_female.mp3, voice-test.json (license, timings)
"""
import json, subprocess, time
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'state' / 'voice-samples'
OUT.mkdir(parents=True, exist_ok=True)
TEXT = ("Four billion dollars vanished from one account in a single night. Nobody can explain how. "
        "And here's the strange part: according to the investigators, the money never actually left.")
VOICES = {
    'male': 'A male speaker with a clear Indian English accent delivers a gripping, expressive documentary narration at a fairly fast pace, with a very clear, close recording and no background noise.',
    'female': 'A female speaker with a clear Indian English accent delivers a gripping, expressive documentary narration at a fairly fast pace, with a very clear, close recording and no background noise.',
}
report = {}
try:
    from huggingface_hub import model_info
    info = model_info('ai4bharat/indic-parler-tts')
    report['license'] = (info.card_data.license if info.card_data else None) or 'not stated'
except Exception as e:
    report['license'] = f'could not read: {type(e).__name__}'
print('license:', report['license'], flush=True)

import torch, soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

t0 = time.time()
model = ParlerTTSForConditionalGeneration.from_pretrained('ai4bharat/indic-parler-tts').to('cpu')
tok = AutoTokenizer.from_pretrained('ai4bharat/indic-parler-tts')
dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
report['load_seconds'] = round(time.time() - t0, 1)
print('loaded in', report['load_seconds'], 's', flush=True)

for name, desc in VOICES.items():
    t1 = time.time()
    d = dtok(desc, return_tensors='pt')
    p = tok(TEXT, return_tensors='pt')
    with torch.no_grad():
        gen = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                             prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
    audio = gen.cpu().numpy().squeeze()
    wav = OUT / f'parler_{name}.wav'
    sf.write(str(wav), audio, model.config.sampling_rate)
    secs = len(audio) / model.config.sampling_rate
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-b:a', '128k', str(wav.with_suffix('.mp3'))], check=True)
    wav.unlink()
    report[name] = {'audio_seconds': round(secs, 1), 'made_in_seconds': round(time.time() - t1, 1)}
    print(name, report[name], flush=True)

(OUT / 'voice-test.json').write_text(json.dumps(report, indent=1))
