---
permalink: /en/2026/11/21/tensorrt-llm-130-rubin-moe-rollout/v1/
title: "TensorRT-LLM 1.3.0 brings die-aware MoE to Rubin and puts RL weight updates on the request path"
date: 2026-11-21T05:33:00+08:00
summary: "Rubin SM107 support remains in preview. NVFP4 MoE die locality, request boundaries during weight updates and the mandatory migration off legacy TensorRT engines each need a different acceptance test."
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
translated_on: "2026-12-03"
source_sha256: bde1c636ed084b721a8bf90891b49887f3adf38c481edfc6b76360dae799276e
layout: post
lang: en
version_of: /en/2026/11/21/tensorrt-llm-130-rubin-moe-rollout/
alternate: /2026/11/21/tensorrt-llm-130-rubin-moe-rollout/v1/
---

Sources checked through November 21, 2026 at 05:33 Beijing time.

NVIDIA publicly released [TensorRT-LLM v1.3.0](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0) at **10:45 Beijing time on November 20, 2026**. The tag points to commit `c66df86`. Beyond additional models, three changes matter for system selection and deserve separate acceptance tests. **MoE data placement now accounts for individual dies inside a Rubin GPU, RL rollout weight updates interact with request scheduling, and the legacy TensorRT engine execution path has been removed.**

## 1. Rubin preview support has a defined scope

The release notes designate Vera Rubin **SM107 Preview** and explicitly list DeepSeek-V4 and Kimi K3. Loading a model, dispatching to the intended quantization path and kernel, and meeting the same SLO in production are three distinct tests. An MTP / NVFP4 recipe for a particular model on Blackwell cannot be assumed to transfer to Rubin. Preview status carries no production support commitment.

The release identifies two acceptance issues. The Kimi-K3 NVFP4 tokenizer may fail to load with the bundled Transformers version. When DSpark runs with disaggregated prefill and decode, draft KV is not transferred to the generation worker, which may lower acceptance. Colocated deployment is unaffected by this issue. One concerns startup correctness, the other the effective cost of generation for the same model. More GPU compute resolves neither. [Release notes](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)

## 2. MoE depends on which die holds the weights as well as their bit width

### Distinguishing three levels

| Change | Part of the system affected | Limits of the inference |
|:--|:--|:--|
| Locality domains (uGPUs) for Rubin NVFP4 MoE | NVIDIA describes the path as keeping memory accesses within the corresponding GPU die. Enabled by default, it can be ablated with `DISABLE_LOCALITY_DOMAINS=1`. | Other operators may still access nonlocal HBM. EP dispatch and combine still communicate, and speedups can depend on shape. |
| MXFP8 W8A8 linear / MoE | The formats used for weights and activations in computation. The release gives a MiniMax-M3 checkpoint as an example. | Layer types, KV, accumulation and communication can retain other precisions. |
| Marlin W4A16 NVFP4 | Stores weights in 4 bits for deployment on Hopper/Ada and uses a 16-bit activation path. | Reading NVFP4 weights does not deliver native W4A4 peak performance. |
| NVFP4 compression of cold pages | Uses low precision to store selected cold KV pages. Requires manual enablement and leaves the active GPU KV dtype unchanged. | This does not run QK/PV at FP4 for every token or establish a 4× capacity gain across the model’s KV cache. |

Compute backends and communication implementations also need separate records. v1.3.0 adds multiple MoE compute backends and an NCCL-EP backend, with `CUTEDSL_FC12` marked Rubin-only. **Adding a candidate backend does not establish that a specific model or shape selects it by default.** Record weight, activation and KV formats, actual kernel name, scaling scheme, expert sharding and transfer precision when reporting measurements. [Release notes](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)

**Engineering judgment.** Hold real expert routes fixed and toggle the die-local path for both low-concurrency decode and high-throughput prefill. Alongside aggregate GPU HBM throughput, break out expert GEMM, dispatch / combine, cross-die traffic, active experts per rank and tokens per rank. Less traffic inside one die can still leave the slowest rank waiting longer because of popular experts. Measure net benefit using output throughput that meets fixed TTFT/ITL targets. The release notes alone cannot establish a speedup factor.

## 3. For RL rollouts, define which token was produced by which policy version

v1.3.0 announces in-flight weight updates and MoE Router Replay. Router Replay can return token-level expert routes. Reconstructing a full rollout still requires separately preserving sampling settings, policy versions, tokens and log probabilities.

The release’s [AsyncLLM source](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/_torch/async_llm.py) binds the RL interface to Ray orchestration. By default, [WorkerExtension](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/llmapi/rlhf_utils.py) loads weights from interprocess shared handles and updates through a control path that waits for requests to drain. An explicit non-draining option also exists. A [test in this version](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tests/unittest/_torch/ray_orchestrator/multi_gpu/test_inflight_weight_update.py) uses a custom worker with a single-layer TinyLlama at TP=2. Requests submitted before the update can finish, and new requests after the update produce logits matching a Hugging Face reference. The test **disables KV block reuse**. It establishes neither that prefix reuse securely isolates caches produced by old weights nor that requests submitted before the update use one policy version throughout. Even a non-draining update can incur pauses or recomputation.

Acceptance testing should distinguish the two approaches. A **strict version boundary** can drain requests from the old policy before switching. **Allowing in-flight updates** requires measuring pauses, recomputation and discard rates and verifying the weight versions attached to KV and trajectories. Fix prompts, the generation length distribution and trainer/rollout topology, then time four intervals.

1. Parameter export by the trainer through availability to the rollout replica.
2. Interprocess or interhost transfers, resharding, quantization and loading.
3. Pauses, cache invalidation or recomputation in the critical section.
4. New-version validation across all ranks through return of the first qualifying rollout.

Compare **qualifying rollout tokens per complete update cycle**, p95 update pause, policy lag and accelerator-hours to reach an equal-quality target. IPC copy time and steady-state decode TPS each omit part of the cycle. A single-host IPC interface does not verify interhost weight distribution.

## 4. Legacy engines require migration

The [migration guide](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/docs/source/legacy/tensorrt-backend-removal.md) states that **PyTorch is now TensorRT-LLM’s only execution backend**. The old build, conversion and execution flows for TensorRT engines, including `trtllm-build`, `TrtLlmArgs` and `trtllm-bench --engine_dir`, no longer apply. NVIDIA also removed the old C++ Executor and runtime APIs. The Triton integration retains only the `llmapi` model. This change removes the engine backend from TensorRT-LLM. NVIDIA TensorRT remains a product, and the PyTorch path can still use custom CUDA kernels. New deployments load supported checkpoints without relying on old engine artifacts.

Keep the previous service available for rollback and run a shadow comparison with the same checkpoint. First verify the model and tokenizer, outputs/log probabilities and tool interface contracts. Then measure cold starts, memory use, long-context behavior and SLO goodput. Explicit CLI options now take precedence over YAML, and the default timeout for P/D KV transfer is now 60 seconds. Identical arguments can yield different effective configurations and invalidate a version comparison. [Release notes](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)

**My assessment.** Existing deployments should address legacy engine compatibility first. For new purchases and cross-platform optimization, die locality deserves testing as an independent performance variable. RL teams should first verify policy version boundaries. Faster post-update generation produces no net benefit if the resulting trajectories are unusable under the training rules.
