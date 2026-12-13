import os, time, json, requests
tok = os.environ['GITHUB_TOKEN']
for url, model in [('https://models.github.ai/inference/chat/completions', 'openai/gpt-4.1-mini'), ('https://models.inference.ai.azure.com/chat/completions', 'gpt-4o-mini'), ('https://models.inference.ai.azure.com/chat/completions', 'Llama-3.3-70B-Instruct'), ('https://models.github.ai/catalog/models', None)]:
    t0 = time.time()
    try:
        r = (requests.get(url, headers={'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json'}, timeout=60) if model is None else requests.post(url, headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json', 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'},
                          json={'model': model, 'messages': [{'role': 'user', 'content': 'Return JSON {"lines":["a","b","c"]} with three short facts about oil.'}], 'response_format': {'type': 'json_object'}, 'max_tokens': 200, 'temperature': 0.3}, timeout=120))
        print('MODEL', url[:45], model, r.status_code, r.headers.get('content-type'), f'{time.time() - t0:.1f}s', {k: v for k, v in r.headers.items() if 'ratelimit' in k.lower() or 'retry' in k.lower()})
        print('  ', r.text[:500].replace('\n', ' '))
    except Exception as e:
        print('MODEL', model, 'ERR', repr(e)[:150])
