import json, base64, sys, time, urllib.request
img = sys.argv[1]; q = sys.argv[2]; extra = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
b64 = base64.b64encode(open(img, "rb").read()).decode()
body = {"model": "qwen4-35b-a3b-balanced", "max_tokens": 400, "temperature": 0.2, **extra,
        "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}}, {"type": "text", "text": q}]}]}
t = time.time()
d = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8001/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=600))
m = d["choices"][0]["message"]
print(f"{time.time()-t:.1f}s prompt_tokens={d['usage']['prompt_tokens']} completion={d['usage']['completion_tokens']} reasoning_chars={len(m.get('reasoning_content') or '')}")
print((m.get("content") or "").strip())
