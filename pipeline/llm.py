"""Tiny client for a local Ollama server (open-source models, no API key). Qwen2.5 by default (Apache-2.0)."""
import json, os, re, time
import requests
from common import log

HOST = os.environ.get('OLLAMA_HOST', 'http://127.0.0.1:11434')
MODEL = os.environ.get('OLLAMA_MODEL', 'qwen2.5:7b-instruct')


def up():
    try:
        return requests.get(HOST + '/api/tags', timeout=3).ok
    except Exception:
        return False


def chat(system, user, json_mode=True, temperature=0.3, num_ctx=8192, num_predict=1400, retries=2, model=None, schema=None, timeout=1500, parse=True):
    """one chat turn -> text (or parsed dict when json_mode)"""
    body = {'model': model or MODEL, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
            'options': {'temperature': temperature, 'num_ctx': num_ctx, 'num_predict': num_predict, 'top_p': 0.9}}
    if json_mode:
        body['format'] = schema or 'json'      # a JSON schema makes the model's answer valid by construction (enums, counts)
    err = None
    for k in range(retries + 1):
        t0 = time.time()
        try:
            r = requests.post(HOST + '/api/chat', json=body, timeout=timeout)
            r.raise_for_status()
            txt = r.json()['message']['content']
            log(f'llm: {len(txt)} chars in {time.time() - t0:.0f}s')
            if not json_mode or not parse:
                return txt
            m = re.search(r'\{.*\}', txt, re.S)
            return json.loads(m.group(0) if m else txt)
        except Exception as e:
            err = e
            log(f'llm attempt {k + 1} failed: {type(e).__name__}: {str(e)[:160]}')
            time.sleep(3)
    raise RuntimeError(f'LLM failed: {err}')


VISION = os.environ.get('OLLAMA_VISION_MODEL', 'qwen2.5vl:3b')


def unload(name=None):
    """free the memory of a model right away (the free runner has 16 GB: the 14B writer and the 7B director must never sit in memory together)"""
    try:
        requests.post(f'{HOST}/api/generate', json={'model': name or MODEL, 'keep_alive': 0}, timeout=60)
    except Exception as e:
        log('unload failed (harmless):', repr(e)[:100])


def has_model(name):
    try:
        return any(m.get('name', '').split(':')[0] == name.split(':')[0] and (':' not in name or m.get('name') == name) for m in requests.get(HOST + '/api/tags', timeout=5).json().get('models', []))
    except Exception:
        return False


def vision(prompt, path, model=None, num_predict=10, timeout=240):
    """ask a small open-source vision model about one picture file -> its short text answer (the picture is shrunk first so it stays fast)"""
    import base64, subprocess, tempfile, os as _os
    small = tempfile.mktemp(suffix='.jpg')
    try:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(path), '-vf', 'scale=640:640:force_original_aspect_ratio=decrease', '-frames:v', '1', small], check=True, timeout=60)
        data = open(small, 'rb').read()
    except Exception:
        data = open(path, 'rb').read()
    finally:
        if _os.path.exists(small):
            _os.remove(small)
    body = {'model': model or VISION, 'stream': False, 'messages': [{'role': 'user', 'content': prompt, 'images': [base64.b64encode(data).decode()]}],
            'options': {'temperature': 0, 'num_predict': num_predict, 'num_ctx': 4096}}
    r = requests.post(HOST + '/api/chat', json=body, timeout=timeout)
    r.raise_for_status()
    return r.json()['message']['content'].strip()
