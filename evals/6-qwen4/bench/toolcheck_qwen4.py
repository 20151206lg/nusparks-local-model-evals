import json,time,random,urllib.request,sys
URL="http://127.0.0.1:8001/v1/chat/completions"; N=int(sys.argv[1]) if len(sys.argv)>1 else 30
def post(b):
    return json.load(urllib.request.urlopen(urllib.request.Request(URL,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=900))
tools=[{"type":"function","function":{"name":"lookup","description":"Look up a record by integer id","parameters":{"type":"object","properties":{"id":{"type":"integer"}},"required":["id"]}}}]
msgs=[{"role":"system","content":"You are an agent. Use the lookup tool. Never write tool calls as plain text."},{"role":"user","content":f"Call lookup for ids 1 through {N}, one call at a time, in order, calling the next id after each result. Do not answer in prose until all {N} are done."}]
ok=prose=0; t0=time.time(); rt=[]; reas=[]
for i in range(1,N+1):
    t=time.time(); d=post({"model":"qwen4-35b-a3b-balanced","messages":msgs,"tools":tools,"max_tokens":800,"temperature":1.0,"top_p":0.95,"chat_template_kwargs":{"enable_thinking":False}})
    m=d["choices"][0]["message"]; tc=m.get("tool_calls"); rt.append(time.time()-t); reas.append(len(m.get("reasoning_content") or ""))
    if tc:
        a=json.loads(tc[0]["function"]["arguments"]); ok+=1
        msgs.append({"role":"assistant","content":m.get("content") or "","reasoning_content":m.get("reasoning_content") or "","tool_calls":tc})
        msgs.append({"role":"tool","tool_call_id":tc[0]["id"],"content":f"record {a['id']}: value={random.randint(1000,9999)}"})
    else:
        prose+=1; print(f"round {i}: no tool call, finish={d['choices'][0]['finish_reason']} content={(m.get('content') or '')[:100]!r}"); break
print(f"tool calls ok {ok}/{N}, prose-miss {prose}, avg {sum(rt)/len(rt):.1f}s/round, total {time.time()-t0:.0f}s, avg reasoning chars {sum(reas)/len(reas):.0f}")
