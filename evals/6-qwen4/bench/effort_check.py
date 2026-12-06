import json, sys, time, urllib.request
Q = "Write a Python function that merges overlapping intervals, then list two edge cases it must handle."
def ask(extra):
    body = {"model": "qwen4-35b-a3b-balanced", "max_tokens": 3000, "temperature": 1.0, "top_p": 0.95, "messages": [{"role": "user", "content": Q}], **extra}
    t = time.time()
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8001/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900))
    except Exception as e:
        return f"ERROR {e}"
    m = d["choices"][0]["message"]
    return f"{time.time()-t:5.1f}s completion_tokens={d['usage']['completion_tokens']:5d} reasoning_chars={len(m.get('reasoning_content') or ''):6d} finish={d['choices'][0]['finish_reason']}"
cases = [("no params (server default)", {}),
 ("enable_thinking false", {"chat_template_kwargs": {"enable_thinking": False}}),
 ("reasoning_effort none", {"reasoning_effort": "none"}),
 ("reasoning_effort low", {"reasoning_effort": "low"}),
 ("reasoning_effort medium", {"reasoning_effort": "medium"}),
 ("reasoning_effort high", {"reasoning_effort": "high"}),
 ("reasoning_effort xhigh", {"reasoning_effort": "xhigh"}),
 ("kwargs enable_thinking true + reasoning_effort medium", {"chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "medium"}}),
 ("kwargs reasoning_effort medium only", {"chat_template_kwargs": {"reasoning_effort": "medium"}})]
for name, ex in cases: print(f"{name:55s} {ask(ex)}", flush=True)
