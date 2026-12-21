# Models, servers and agents used

Hardware: Apple M3 Max (30-core GPU), 36 GB unified memory, macOS. Two large models do not fit at once (about 21 GB + 24 GB), so tests that use both **swap** the server (`evals/2-rtb-coder-reviewer-pipeline/bin/swap.sh`, about 12 s per swap).

| Role | Model | Quantization / file | Server | Agent |
|---|---|---|---|---|
| Coder | Clover-35B-A3B Preview (DiffuSpace; run as an ordinary autoregressive model) | IQ4_XS GGUF, 18.9 GB, from [`maternion/Clover-35B-A3B-Preview-GGUF`](https://huggingface.co/maternion/Clover-35B-A3B-Preview-GGUF); chat template: the GGUF has none embedded, so we used the `chat_template.jinja` published by DiffuSpace for this model (exact source URL was not recorded: take it from the DiffuSpace model page) | `llama.cpp` b12063 | Kilo CLI 7.8.32 |
| Coder or reviewer | K2-Horizon-MoVA-36B-A4B (IFM) | IQ4_XS GGUF, 20.4 GB, by [`bartowski`](https://huggingface.co/bartowski/K2-Horizon-MoVA-36B-A4B-GGUF) | `llama.cpp` b12387 in the rocket game and in the second RTB pipeline run; b12063 in the first solo RTB run (with `--reasoning-format none`) | Pi 1.5.2 |
| Coder (test 1 only) | K2-Horizon-7B (IFM) | Q8_0 GGUF, 9.6 GB (official [`IFM/K2-Horizon-7B-GGUF`](https://huggingface.co/IFM/K2-Horizon-7B-GGUF)) | `llama.cpp` b12063 | Pi 1.5.2 |
| Coder (eval 4) | Ternary Bonsai 2.5 27B (PrismML; Qwen3.8-27B base, ternary weights) | `Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf`, 7.91 GB, from [`prism-ml/Ternary-Bonsai-2.5-27B-GGUF`](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF), Apache 2.0 | stock `llama.cpp` b12387 (needs b11556 or newer for `Q2_0`) | Pi 1.5.2 |
| Coder (eval 5) | Inkling 2 Mini (Thinking Machines Lab; 26.4B parameters, 3.4B used per token; looped transformer; Apache 2.0 with a Model Acceptable Use Policy), Strata pack SQ-20 | `Inkling-2-Mini-SQ-20.strata`, 19.35 GB, from [`strata-engine/Inkling-2-Mini-Strata`](https://huggingface.co/strata-engine/Inkling-2-Mini-Strata) | Strata 0.2.22 (engine `strata-inkling` 0.1.67, Metal; MIT licence), not llama.cpp | Pi 1.5.2 (OpenCode 2.4.1 only for a smoke test) |
| Coder (eval 6) | Qwen4-35B-A3B (Alibaba Qwen team; 35B parameters, about 3B used per token; Apache 2.0 per the Strata page, revision not recorded), Strata pack Balanced | `Qwen4-35B-A3B-Balanced.strata` (22.64 GB) + PLE table (11.52 GB) + MTP draft (0.38 GB) + picture reader (0.89 GB), about 39 GB on disk | Strata 0.2.28 (Control 0.1.75.2, Qwen4 engine 0.1.75.1, Metal), local, port 8001 | Pi 1.5.2 |
| Orchestrator and acceptance checker | a hosted assistant (Claude Code) | n/a | hosted | n/a |

Server flags used for Clover and for MoVA in the rocket-game and pipeline runs (MoVA's first solo RTB run used b12063; its rerun used b12387 with default reasoning parsing before `--reasoning-format none` was added), with paths shortened (paths shortened, `$MODELS` is where you keep the GGUF files):

```bash
# Clover (port 8000): 126,976-token context = 108K input + 16K output; thinking off
llama-server -m $MODELS/Diffuspace-Clover-35B-A3B-Preview-IQ4_XS.gguf \
  -ngl 99 -c 126976 -fa on -np 1 --repeat-penalty 1.0 --cache-ram 0 \
  --jinja --chat-template-file $MODELS/chat_template.jinja \
  --chat-template-kwargs '{"enable_thinking":false}' --host 127.0.0.1 --port 8000

# MoVA (port 8001): 49,152 context, q8 KV cache, thinking kept inside the reply
llama-server -m $MODELS/K2-Horizon-MoVA-36B-A4B-IQ4_XS.gguf \
  -c 49152 -fa on -ctk q8_0 -ctv q8_0 --cache-ram 0 -np 1 --jinja \
  --reasoning-format none --host 127.0.0.1 --port 8001
```

Notes that matter for reproduction:

- Clover needs a `llama.cpp` build from after its architecture support merged (b12063 or newer); Homebrew's older build cannot load it.
- MoVA's chat template has no switch to turn thinking off. Medium reasoning effort fits an agent loop; high effort spent a whole 16K-token output budget thinking. `--reasoning-format none` avoids turns lost when the model never closes its thinking block.
- MoVA's weights plus a 48K window leave almost no GPU headroom on 36 GB: do not start anything else that uses the GPU while it runs.
- Run Pi with `-nc` (no context files) so a large `AGENTS.md` in a parent folder does not eat the window; give it `</dev/null` in headless mode or it waits on stdin forever.
- Sampling for MoVA via Pi: temperature 1.0, top_p 0.95 (the vendor's recommendation).

Server flags for Bonsai (eval 4), thinking off and MTP off (see `evals/4-bonsai-solo/server/com.bonsai.server.plist.example`):

```bash
# Bonsai (port 8001): 131,072-token context, thinking off, no MTP
llama-server -m $MODELS/Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf -ngl 99 -c 131072 -fa on -np 1 --jinja \
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0 --chat-template-kwargs '{"enable_thinking":false}' \
  --host 127.0.0.1 --port 8001
```

`--min-p 0` overrides llama.cpp's default of 0.05 (the model card asks for it). MoVA is no longer run on the Mac that produced these results (its file was deleted on 2026-11-25); the MoVA rows above are history.

Server command for Inkling (eval 5; see `evals/5-inkling/server/strata-launch.sh.example`). Strata runs as a detached daemon, not as llama.cpp, so there are no llama-server flags:

```bash
# Inkling (port 8001): 128K context, one request at a time, vision off, localhost only; draft decoding left off by Strata's own test (measured 1.07x in the recorded trials, below its 1.10x bar)
strata launch --family inkling-2-mini --model sq-20 --context 128k --parallel 1 --vision off --tune skip \
  --access local --port 8001 --yes --no-tui
```

Thinking is on by default; effort levels `none`, `minimal`, `low`, `medium`, `high` (default), `xhigh`. Measured on this Mac with thinking off: about 33 tokens per second to write, 526-623 to read a prompt, and about 24.8 of 28.1 GiB of GPU memory in use with an 88K-token prompt, so nothing else may use the GPU. Clover (about 21 GB) and Inkling (about 24 GB) cannot be loaded together on this Mac.

Server command for Qwen4 (eval 6; see `evals/6-qwen4/server/strata-launch.sh.example`): `strata launch --model balanced --family qwen4-35b-a3b --context 128k --vision on --parallel 1 --effort high --tune skip --access local --port 8001 --yes --no-tui` (run 1 used `--vision off --effort off`). Measured on this Mac with thinking off: about 58-65 tokens per second to write (53-55 with `--mtp off`), 169-220 to read a prompt, needle retrieval correct at 13K, 26K and 51K tokens, 30 of 30 tool calls parsed (0.6 s per round); about 25 of the 28.1 GiB of graphics memory in use at 128K, with macOS swap reaching 5.4 GB at about 110K tokens of context with pictures on. `--effort` takes off, low, high and xhigh; a request can send `reasoning_effort` none, low, medium, high or xhigh.

Server command for Muse Glimmer 1.5 (eval 7; see `evals/7-glimmer/server/llama-server.sh.example`): llama.cpp **b13526**, `llama-server -m Muse-Glimmer-1.5-30B-NVFP4.gguf -ngl 99 -c 131072 -fa on -np 1 --cache-ram 0 --jinja --no-mmproj --temp 1.0 --top-p 0.95 --top-k 64 --reasoning-effort high --alias muse-glimmer-1.5-30b --host 127.0.0.1 --port 8000`. Marketed as a dense 30B model (llama.cpp reports 27.85 billion parameters for the text-only file); 52 layers, of which 13 attend to the whole context, so the cache is small. The server process was about 17 GB resident in the text-only runs and 20.5 GB with the picture reader (observed, not measured minimums). Measured on this Mac: decode about 16.8 tokens per second (NVFP4) and 13.9 (UD-Q4_K_XL) in llama-bench, a median of 14.3 in real requests; prefill 153 to 163 in llama-bench and 135 to 146 on the three fresh 20,000-token starts of the scored runs. The first pass ran text only (`--no-mmproj`) because we believed image input needed a llama.cpp patch; it did not: support was merged as PR #35153 (first tag b13489) and b13526 has it. The second pass replaced `--no-mmproj` with `--mmproj mmproj-Muse-Glimmer-1.5-30B-BF16.gguf` (3.85 GB, same Unsloth repository); the server caps image tokens at 1,024 by default (`--image-max-tokens`; the model supports up to 4,096), and we kept that default.

Server command for the Qwen4 Fable-5 coding distill (eval 8; see `evals/8-qwen4-fable/server/llama-server.sh.example`): llama.cpp **b13526**, `llama-server -m Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF-Q4_K_M.gguf --ple Qwen4-35B-A3B-PLE-Q4.gguf -ot per_layer_token_embd=CPU -ngl 999 -c 131072 -fa on -np 1 --cache-ram 0 --jinja --alias qwen4-fable --host 127.0.0.1 --port 8001`. A third-party fine-tune (per its model card, a 1-epoch LoRA on 400 coding traces) of Qwen4-35B-A3B; the 22.0 GB Q4_K_M file leaves out Qwen4's per-layer embedding table, which `--ple` loads from a separate 11.5 GB file kept in system RAM. Text only. Measured on this Mac in single requests: decode about 55 tokens per second, prefill about 210, the server process about 23.1 GB resident. The chat template rejects reasoning effort `medium` (HTTP 500).
