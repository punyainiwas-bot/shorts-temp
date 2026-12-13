import os, time, json, requests
tok = os.environ['GITHUB_TOKEN']
for model in ['openai/gpt-4.1-mini', 'openai/gpt-4o-mini', 'meta-llama/Llama-3.3-70B-Instruct']:
    t0 = time.time()
    try:
        r = requests.post('https://models.github.ai/inference/chat/completions', headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json', 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'},
                          json={'model': model, 'messages': [{'role': 'user', 'content': 'Return JSON {"lines":["a","b","c"]} with three short facts about oil.'}], 'response_format': {'type': 'json_object'}, 'max_tokens': 200, 'temperature': 0.3}, timeout=120)
        print('MODEL', model, r.status_code, f'{time.time() - t0:.1f}s', {k: v for k, v in r.headers.items() if 'ratelimit' in k.lower() or 'retry' in k.lower()})
        print('  ', r.text[:300].replace('\n', ' '))
    except Exception as e:
        print('MODEL', model, 'ERR', repr(e)[:150])
