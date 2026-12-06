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


def chat(system, user, json_mode=True, temperature=0.3, num_ctx=8192, num_predict=1400, retries=2):
    """one chat turn -> text (or parsed dict when json_mode)"""
    body = {'model': MODEL, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
            'options': {'temperature': temperature, 'num_ctx': num_ctx, 'num_predict': num_predict, 'top_p': 0.9}}
    if json_mode:
        body['format'] = 'json'
    err = None
    for k in range(retries + 1):
        t0 = time.time()
        try:
            r = requests.post(HOST + '/api/chat', json=body, timeout=1500)
            r.raise_for_status()
            txt = r.json()['message']['content']
            log(f'llm: {len(txt)} chars in {time.time() - t0:.0f}s')
            if not json_mode:
                return txt
            m = re.search(r'\{.*\}', txt, re.S)
            return json.loads(m.group(0) if m else txt)
        except Exception as e:
            err = e
            log(f'llm attempt {k + 1} failed: {type(e).__name__}: {str(e)[:160]}')
            time.sleep(3)
    raise RuntimeError(f'LLM failed: {err}')
