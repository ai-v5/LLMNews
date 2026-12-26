---
permalink: /en/2026/11/21/tensorrt-llm-130-rubin-moe-rollout/
title: "TensorRT-LLM 1.3.0: die-aware MoE on Rubin and policy boundaries for RL updates"
date: 2026-11-21T05:33:00+08:00
summary: "Rubin SM107 remains in preview. Three changes deserve separate acceptance tests: NVFP4 MoE die locality, request boundaries during weight updates, and the mandatory move off legacy TensorRT engines."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference and reinforcement learning systems"
tags: [NVIDIA, TensorRT-LLM, Rubin, MoE, low precision, reinforcement learning]
demo: false
sources:
  - title: "NVIDIA TensorRT-LLM v1.3.0 release"
    url: "https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0"
  - title: "NVIDIA migration guide for the legacy TensorRT backend (v1.3.0)"
    url: "https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/docs/source/legacy/tensorrt-backend-removal.md"
  - title: "NVIDIA AsyncLLM interface (v1.3.0)"
    url: "https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/_torch/async_llm.py"
  - title: "NVIDIA RL weight update implementation (v1.3.0)"
    url: "https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/llmapi/rlhf_utils.py"
  - title: "NVIDIA in-flight request weight update test (v1.3.0)"
    url: "https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tests/unittest/_torch/ray_orchestrator/multi_gpu/test_inflight_weight_update.py"
translated_on: "2026-12-22"
source_sha256: "7f03c2eb5c7d51f49201d7983a02dcb339b8c455f7213342cdf96b98d4f18011"
---

If you are upgrading to [TensorRT-LLM v1.3.0](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0), focus on three plumbing changes: MoE data placement now accounts for individual dies inside a Rubin GPU, RL rollout weight updates hook into request scheduling, and the legacy TensorRT engine path is gone. NVIDIA published the release on November 20, 2026 at 10:45 Beijing time, tagged at commit `c66df86`. Those three changes hit different parts of production, so verify them separately.

## 1. Rubin stays in SM107 Preview — start with the known issues

The release notes label Vera Rubin as SM107 Preview and explicitly list DeepSeek-V4 and Kimi K3. Preview comes with no production support commitment, and an MTP / NVFP4 recipe tuned on Blackwell needs revalidation on Rubin. Gate adoption in three steps: the model loads, the intended quantization format and kernel actually dispatch, and production traffic holds your existing SLO.

Two listed bugs belong directly in your acceptance suite, per the [release notes](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0):

- The Kimi-K3 NVFP4 tokenizer may fail to load with the bundled Transformers version, putting startup correctness at risk.
- When running DSpark under disaggregated P/D serving, draft KV is not transferred to the generation worker, which can lower acceptance rate and raise the effective generation cost of the same model. Colocated deployment is unaffected.

More GPU compute gets around neither issue; regression-test both before going live.

## 2. MoE is about which die holds the weights, not just bit width

### Separate which layer each change touches

| Change | What actually changes | Scope |
|:--|:--|:--|
| Locality domains (uGPU) for Rubin NVFP4 MoE | NVIDIA describes this as keeping memory accesses for the path inside the corresponding GPU die. On by default; toggle off with `DISABLE_LOCALITY_DOMAINS=1` for ablation. | Covers this path only; other operators can still hit remote HBM, EP dispatch and combine still communicate, and gains vary by shape. |
| MXFP8 W8A8 linear / MoE | Weight and activation formats used during compute. The release notes use a MiniMax-M3 checkpoint as the example. | Applies to linear and MoE compute formats; other layer types, KV cache, accumulation, and communication can stay at their existing precisions. |
| Marlin W4A16 NVFP4 | 4-bit weight storage paired with a 16-bit activation path for Hopper and Ada deployments. | Reads NVFP4 weights while running compute on the 16-bit activation path, so native W4A4 peak throughput stays out of reach. |
| NVFP4 cold-page compression | Low-precision storage for selected cold KV pages. Requires manual opt-in and leaves the active GPU KV dtype unchanged. | Compresses selected cold pages only; active token QK/PV stays at the active KV precision, and total KV savings depend on the cold-page share — assuming a flat 4× across the whole cache overstates the win. |

Track compute backends and communication implementations separately as well. v1.3.0 adds several MoE compute backends and an NCCL-EP backend, with `CUTEDSL_FC12` flagged as Rubin-only. A backend appearing in the roster still leaves default selection for your model and shape to be verified. In benchmark logs, record W/A/KV precision, the actual kernel name, scaling scheme, expert sharding, and transfer precision ([release notes](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)).

I would run an on/off ablation of the die-local path over a fixed set of real routes in both low-concurrency decode and high-throughput prefill. Aggregate GPU HBM throughput is too coarse; break out expert GEMM, dispatch / combine, cross-die traffic, active experts per rank, and tokens per rank. Traffic saved inside a die can still disappear into wait time on the slowest rank when hot experts skew load. Measure the multiplier directly, since the release notes leave that number open; judge the net win on one metric — qualified output throughput at fixed TTFT/ITL targets.

## 3. RL rollouts hinge on which policy version owns each batch of tokens

v1.3.0 announces in-flight weight updates and MoE Router Replay. Router Replay returns token-level expert routes; reproducing a full rollout still requires saving sampling settings, policy versions, tokens, and log probabilities separately.

Looking at the source in this tag, [`AsyncLLM`](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/_torch/async_llm.py) binds the RL interface to Ray orchestration. The default [`WorkerExtension`](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/llmapi/rlhf_utils.py) loads weights from interprocess shared handles (IPC) and updates over a control path that waits for requests to drain, alongside an explicit non-draining mode.

The bundled [unit test](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tests/unittest/_torch/ray_orchestrator/multi_gpu/test_inflight_weight_update.py) runs on a custom worker with a single-layer TinyLlama at TP=2 and checks two things: requests submitted before the update finish, and new requests afterward produce logits matching the Hugging Face reference. That test runs with KV block reuse disabled. Prefix-reuse cache isolation, keeping a pre-update request on a single policy version from start to finish, and the pause or recomputation cost of non-draining updates all belong on your own test checklist.

Split acceptance testing by policy mode. For strict version boundaries, drain old-policy requests before switching weights. If you allow in-flight updates, measure pause, recomputation, and discard rates, and verify weight versions on both KV caches and trajectories. Fix prompts, generation length distribution, and trainer/rollout topology, then time four segments:

1. Parameter export on the trainer until the rollout replica can fetch them.
2. Cross-process or cross-host transfer, resharding, quantization, and loading.
3. Pauses, cache invalidation, or recomputation inside the critical section.
4. New-version verification across all ranks until the first qualifying rollout returns.

Compare options on four metrics: qualified rollout tokens per full update cycle, p95 update pause, policy lag, and accelerator-hours to reach an equal-quality target. IPC copy time and steady-state decode TPS each cover only one slice of the cycle, and the built-in interface covers a single-host IPC path; test cross-host weight distribution separately.

## 4. Legacy engines are retired — treat this as a hard migration

The [migration guide](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/docs/source/legacy/tensorrt-backend-removal.md) puts it plainly: PyTorch is now the only execution backend in TensorRT-LLM. Legacy TensorRT engine build, conversion, and runtime workflows are retired, including `trtllm-build`, `TrtLlmArgs`, and `trtllm-bench --engine_dir`. The old C++ Executor and runtime APIs are gone too, and Triton integration retains only the `llmapi` model. What disappeared is the engine backend inside TensorRT-LLM; NVIDIA TensorRT remains a product, and the PyTorch path continues to invoke custom CUDA kernels. New deployments load directly from supported checkpoints.

Keep the old service rollback-ready and run shadow comparisons against the same checkpoint. Check model and tokenizer parity, outputs and log probabilities, and tool interface contracts first; then measure cold start, GPU memory, long-context behavior, and SLO goodput. Two subtle config changes can skew an A/B: explicit CLI options now override YAML, and the default P/D KV transfer timeout is now 60 seconds ([release notes](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)). Reusing old flags can change the effective configuration, so diff the resolved config before comparing runs.

For planning, the priority order is straightforward. Existing production services should clear legacy engine compatibility first. For new hardware buys and cross-platform tuning, test die locality as its own performance variable. RL teams should lock down policy version boundaries before chasing speed — faster generation after an update yields zero net gain if the resulting trajectories break training rules.
