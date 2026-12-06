import json, sys, time, random, urllib.request
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8001/v1/chat/completions"
M = "qwen4-35b-a3b-balanced"; KW = {"chat_template_kwargs": {"enable_thinking": False}}
def post(body, timeout=3000):
    body = dict(body, model=M, **KW)
    t = time.time(); d = json.load(urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=timeout)); return d, time.time() - t
print("== decode (3 runs, 400 tok, thinking off)")
for i, q in enumerate(["Explain how a B-tree insert works in detail.", "Write a Rust function to reverse a linked list, with comments.", "Summarize the causes of the French Revolution in detail."]):
    d, dt = post({"messages": [{"role": "user", "content": q}], "max_tokens": 400, "temperature": 0.7, "top_p": 0.8})
    n = d["usage"]["completion_tokens"]; print(f"  run{i}: {n} tok in {dt:.1f}s = {n/dt:.1f} tok/s end-to-end (prompt {d['usage']['prompt_tokens']} tok)")
def haystack(n_sentences, seed, needle_at):
    rnd = random.Random(seed); words = "river stone lantern copper orbit velvet harbor quartz meadow ember falcon granite".split(); out = []
    for i in range(n_sentences):
        out.append(f"Record {i}: the {rnd.choice(words)} {rnd.choice(words)} measured {rnd.randint(100,999)} units near the {rnd.choice(words)} {rnd.choice(words)}.")
        if i == needle_at: out.append("SECRET NOTE: the vault passcode is 7413-KESTREL.")
    return "\n".join(out)
print("== prefill + needle retrieval (wall time = prefill + 1 short answer)")
for n, seed in ((600, 1), (1200, 2), (2300, 3)):
    txt = haystack(n, seed, n // 2)
    d, dt = post({"messages": [{"role": "user", "content": txt + "\n\nWhat is the vault passcode? Answer with just the passcode."}], "max_tokens": 30, "temperature": 0})
    pt = d["usage"]["prompt_tokens"]; ans = d["choices"][0]["message"]["content"].strip()
    print(f"  {pt:>6} tok: wall {dt:.1f}s = {pt/dt:.0f} tok/s prompt, correct={'7413-KESTREL' in ans} ({ans[:40]!r})")
