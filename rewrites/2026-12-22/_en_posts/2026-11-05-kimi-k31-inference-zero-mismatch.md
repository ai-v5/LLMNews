---
layout: post
permalink: /en/2026/11/05/kimi-k31-inference-zero-mismatch/
title: "Kimi K3.1 Pro and zero-mismatch: speeding up inference and aligning training to the inference engine"
date: 2026-11-05T10:00:00+08:00
summary: "A closer look at Kimi K3.1 Pro inference and RL alignment engineering: from DSA sparse attention, hybrid caching and parallel sharding to batch-invariant KDA, ordered reductions, LoRA sync and mismatch diagnosis, plus delivery status across vLLM, verl, Megatron, SGLang and Miles from pinned source and day-zero PRs."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference and reinforcement learning"
tags: [Kimi, vLLM, sparse attention, reinforcement learning, zero-mismatch, LoRA]
demo: false
sources:
  - title: "vLLM: Kimi K3.1 Pro day-zero support, 2026-11-04"
    url: "https://vllm.ai/blog/2026-11-04-kimi-k31-pro"
  - title: "zero-mismatch K3.1 case study and results, pinned revision"
    url: "https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md"
  - title: "verl K3.1 training recipe, pinned revision"
    url: "https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh"
  - title: "vLLM K3.1 numerical alignment implementation, pinned revision"
    url: "https://github.com/Inferact/zero-mismatch-rl/tree/5735778f43f7d94108d432706dc5b17765bf723a"
  - title: "Megatron K3.1 training implementation, pinned revision"
    url: "https://github.com/Inferact/zero-mismatch-rl/tree/8dd1d2bcb8561380c0341391ecd5d1bda9a55380"
  - title: "Public debugging-mismatch diagnostic guide, pinned revision"
    url: "https://github.com/Inferact/zero-mismatch-rl/tree/abdcc241b847fc97da03e5fc05bc7c897a795de2/skill/guides/debugging-mismatch"
  - title: "vLLM K3.1 Pro GPU model integration PR #65685"
    url: "https://github.com/vllm-project/vllm/pull/65685"
  - title: "SGLang K3.1 Pro cookbook, pinned revision"
    url: "https://github.com/sgl-project/sglang/blob/bf40ca98f4287347ec8d19662aa390eacc253a1e/docs/cookbook/autoregressive/Moonshotai/Kimi-K3.1-Pro.mdx"
  - title: "Miles model integration and LoRA RL recipe PR"
    url: "https://github.com/radixark/miles/pull/4667"
translated_on: "2026-12-22"
source_sha256: "23be7542c32fd32da717d9e30140071598381c738bad2ac380f131714df541f1"
---

The Kimi K3.1 Pro release comes down to two threads: read less data and cut duplicate compute on the inference side, and keep the rollout policy strictly aligned with the training policy on the RL side. The first sets serving cost and time-to-first-token/decode latency; the second determines whether you can trust the training signal.

Both threads collide in the same place: the kernels. How matrix multiplies, cache quantization, expert reductions and linear attention actually execute sets both runtime speed and the floating-point probabilities that come out. Matching weights is just the starting line.

This breakdown draws on the November 4, 2026 [vLLM launch post](https://vllm.ai/blog/2026-11-04-kimi-k31-pro) plus Inferact's open-source case study and pinned commits pulled on November 5. All experimental numbers come from the original project reports; simplified derivations and engineering judgments are called out inline. The focus here is K3.1 Pro inference and LoRA RL engineering.

## 1. First, draw a map of the system

Understanding this stack starts with separating three different kinds of sparsity. Lump them together and your mental math breaks immediately.

| Structure | Role in the system | Common trap |
|---|---|---|
| KDA linear attention | Stores history in recurrent state | Mathematical equivalence does not stop different kernels from returning different floats |
| MLA with a DSA index | Filters history positions before fetching latents | The indexer still scans the full history, so compute still grows with context length |
| MoE | Activates only a subset of experts per token | Active FLOPs drop, yet all expert weights still live in memory and need scheduling |

Per the specs in vLLM's post, the model has 93 layers: 69 KDA layers and 24 MLA layers, with a top-2048 DSA index on the MLA layers. It has 2.8T total parameters, 104B active parameters, 16 of 896 experts active per token, and a 1M context window. [Architecture and public figures](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#whats-new-in-kimi-k31-pro)

In engineering terms, the serving stack has to juggle three things at once: per-token history cache, per-request recurrent state, and distributed expert weights. Dropping in a faster attention kernel helps, yet the other two pieces and communication dilute the end-to-end gain.

## 2. Sparse attention cuts how much history each step reads

### 2.1 How much bandwidth does a small index actually save?

During long-context decode, every new query pulls from history. Reading full latents at every position each step saturates memory bandwidth quickly as context grows. DSA splits access into two stages: scan compact keys to filter candidates, then fetch full latents only for the winners.

The bandwidth win comes from the gap in byte width between the two. Under the post's FP8 layout, an index key with its scale takes 132 bytes, an MLA latent takes 576 bytes, and up to 2,048 positions are kept. Let N be history length. Ignoring output, metadata and cache reuse, a single attention layer's simplified read model looks like this:

```text
Dense MLA: 576 × N
DSA:       132 × N + 576 × min(N, 2048)

When N ≥ 2048:
DSA / dense MLA ≈ 132/576 + 2048/N
                ≈ 22.92% + 2048/N
```

At long context, the ratio approaches 23%. Taking the reciprocal of 22.92% gives 4.36×, though that is strictly a theoretical single-layer FP8 read-byte ratio. In a full forward pass, index scoring, top-k, sparse gathers, MoE, KDA, communication and scheduling all take wall time. [Byte accounting and mechanism](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#sparse-attention-in-k31-pro)

That formula yields two practical deployment takeaways. At short contexts, the fixed `top-2048` full-latent read dominates and leaves little room for sparsity to shine. At very long contexts, the `132 × N` index scan becomes a substantial linear cost on its own. Sparse attention alone rarely solves latency across every prompt length.

### 2.2 Exact compared to what?

When people say exact here, separate at least two meanings:

- Attention over the selected set: computes the exact attention defined by the sparse model.
- Distributed top-k merge: matches a global top-k over the exact same index scores.

Both statements describe internal consistency of the sparse path itself, distinct from full dense attention. DSA is the selection mechanism trained into the model, and quantizing index keys can shift scores and flip selected positions. After changing formats, I would test both output quality and routing stability alongside basic kernel checks.

## 3. Capacity and bandwidth are two separate ledgers

Adding an index creates a counterintuitive effect: bytes read per step go down while resident memory can go up. The full latents stay put, and now an entire history index sits next to them.

For long-context systems, I keep three ledgers:

1. Persistent state: model weights, KV for all active requests, and KDA recurrent state.
2. Workspace: temporary and reserved memory for prefill, communication, quantization and CUDA graphs.
3. Traffic: bytes read and written per step, plus bytes moved across GPUs and prefill/decode instances.

Saving on ledger three (bandwidth) often does nothing for ledger one (capacity). Carving out extra communication workspace can even trade away cacheable tokens for lower latency. Looking only at "model memory footprint" hides all of those trade-offs.

### 3.1 Why the hybrid cache needed a new layout

Per-token MLA latents, index keys and per-request KDA states all have different shapes and sizes. Cramming them into uniform large pages wastes space on padding; managing each pool separately fragments scheduling and cross-node transfers.

The launch design packs multiple state types per block, separating physical allocation units from the logical pages kernels expect. The allocator hands out contiguous chunks while compute entry points map straight to the addresses they need. Disaggregated prefill/decode setups benefit too, since transfers can be coalesced into one shot. [Cache layout](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#a-kv-cache-for-three-kinds-of-state)

In a hybrid model, the cache is no longer a private detail inside attention—it is the shared interface under scheduling, prefix reuse, preemption recovery and cross-instance transfer. Adding a new recurrent state or swapping quantization format means auditing that entire lifecycle again.

### 3.2 "How many 1M requests fit" measures budget, not concurrency speed

The post's [interactive capacity chart](https://vllm.ai/blog-assets/interactive_pages/kimi-k31-kv-capacity.html) uses 8×GB300, dummy weights, `max-model-len=1M` and `max-num-seqs=64`. "Contexts fit" simply divides engine-reported KV token capacity by context length; actual concurrency is separately capped by `max-num-seqs`.

That figure measures how much history the cache budget holds. Before going to production, run capacity checks with real weights loaded, workspace accounted for, realistic length distributions, KDA state, prefix sharing and fragmentation—and run separate latency and throughput load tests for concurrency speed.

## 4. Parallelism: keep compute savings from leaking into communication

### 4.1 Why prefill shards by token instead of by head

MLA shares latents across heads. Under head sharding, each GPU gets fewer heads yet still reads the full history, so adding GPUs barely splits that memory work. Running the lightweight indexer repeatedly on every card makes the duplication even starker.

Token sharding hands each GPU a slice of query positions with the full head set, then shuffles outputs back to the layout downstream modules expect. Two layout exchanges replace multiple duplicate reads and index scans. Because causal attention gives later positions longer histories, query work also needs load balancing across cards.

The broader lesson holds across architectures: a model's parallel layout does not have to stay fixed end to end. Whenever two submodules favor different layouts and saved compute beats conversion traffic, switching pays off—the label on the parallelism scheme matters less than the math.

On 8×GB300 with real weights, one request and a 340K prompt, the post reports token-sharded prefill cutting TTFT from 15.89 seconds to 9.42 seconds—over 40% saved. That is end-to-end first-token latency, on a different footing from the single-layer attention microbenchmarks below. [Test conditions](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#prefill-shard-the-attention-by-token-not-by-head)

### 4.2 Splitting history with DCP makes global top-k the new wrinkle

Once KV is sharded by token across GPUs, each card sees only its local slice of history. Sparse attention still needs global top-k, so local rankings have to be merged.

A standard traffic-saving trick exchanges a small candidate batch first, checks whether any qualifying entry was missed, and sends follow-up candidates when needed. The constraint is strict: lower average traffic has to keep the exact set intact even in the worst case, or communication approximations silently rewrite attention. vLLM keeps detection and supplemental sending in this path.

The trade-off is plain. Sharding history pools multi-GPU memory for long contexts, at the price of cross-card coordination every layer. At low concurrency when memory is already roomy, that traffic may hurt more than it helps. Compare TP and DCP side by side on capacity, TPOT and tail latency.

The post's 4.1–4.3× DCP prefill speedup measures a single attention layer. Its fused decode result reports TPOT dropping from 11.48 ms to 5.96 ms—nearly halved—at DCP8, 32K context and concurrency 1. Those two numbers cover different stages and setups, so read them independently. [DCP and decode results](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#long-context-decode-context-parallelism-with-a-sparse-indexer)

### 4.3 Read speculative decoding and AgentX curves separately

Speculative decoding uses a cheap draft model to propose tokens and verifies them in parallel on the big model, replacing serial forward passes. Net gains depend on accepted length, verification cost, batch size and request length—not just draft count.

On GSM8K with temperature 1.0, top-p 0.95 and 7 draft tokens, the DSpark preview reports a mean acceptance length of 4.597, delivering roughly 3× decode speedup on 8×GB300, TP8, batch 1.

The AgentX frontier chart uses synthetic acceptance length—fixing acceptance as an input knob to map out the serving system's envelope. It also separates per-user speed from per-GPU total throughput, putting the fastest interactive point and max-throughput point on different configs. Keep the chart's definition of `total tokens/s` intact: it measures aggregate workload throughput rather than pure output decode speed. [Original DSpark and AgentX notes](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#speculative-decoding-with-dspark)

I read measured sampling acceptance and scheduling frontier curves separately. When it is time to make capacity or cost calls, measure them jointly on the same production requests.

## 5. What zero-mismatch actually removes

### 5.1 Identical weights still drift into different policies

An RL rollout engine samples responses under the current policy and saves each generated token's log-prob. The trainer scores those same trajectories again to build the policy update.

On paper, the same weight version and token prefix should yield identical probabilities on both sides. In practice, inference decodes token by token, runs continuous batching and reads quantized KV, while training packs full sequences into large matrices through different attention and reduction kernels. Floating-point addition is non-associative, so shifting execution order shifts the mantissa.

With MoE and DSA, tiny rounding drift can push logits across a discrete top-k boundary. Two close scores swap places, and the model picks a different expert or history position. A last-bit rounding nudge forks the entire forward path.

Let `p_rollout` be the behavior probability logged during rollout and `p_train_old` be the trainer's recomputed probability under the exact same old weights on the same prefix. The cleanest diagnostic is:

```text
Numerical mismatch: Δ = log p_train_old − log p_rollout
Corresponding ratio: exp(Δ)

Ideal alignment: Δ = 0, so ratio = 1
```

Whenever Δ is nonzero, the trainer's update signal mixes execution-engine noise into genuine policy change. Zero-mismatch eliminates that execution gap. Policy staleness from asynchronous rollout using older weights is a separate problem—when policy versions actually differ, you still need version alignment or off-policy correction.

### 5.2 Keep the four meanings of "zero" straight

1. Zero numerical mismatch between rollout and trainer on the same trajectory and weights: this is the core claim here.
2. Zero difference between new and old policies: if that happens after a step, the policy never moved.
3. Zero KL between the policy and reference model: a different pair and a different constraint.
4. Strictly zero mathematical KL across the full vocabulary distribution: sampled-token logs only cover sampled positions and leave the rest of the vocabulary unobserved.

Read the blog summary's "zero PPO KL" alongside the body and code as the rollout/trainer alignment metric for that run. Optimizer updates still move the policy away from the old distribution, and step sizes still need algorithmic control. [Case and recipe](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)

## 6. Under the hood: reusing inference's numerical contract in training

This goes far deeper than pinning random seeds. It locks down per-token expressions, quantization points, reduction order, LoRA merge arithmetic and kernel behavior across execution shapes.

### 6.1 KDA is the hardest nut to crack

Linear attention usually has two fast modes: parallel chunks for prefill and token-wise recurrence for decode. They match over real numbers, yet rounding and accumulation order differ enough to break bitwise parity. Mixed batches make it worse: if the scheduler routes a decode token down another branch, other requests in the batch change its probabilities.

CF-BI fixes this by giving both paths the same row-level computation contract. Every position depends on chunk-entry state and prior rows; prefill batches those rows while decode computes the new row, both executing operations in the exact same order. In addition to final recurrent state, the system keeps the row cache and position for the open chunk.

Note one version drift in the repo: the case README and earlier design docs still cite 64-token chunks, whereas the pinned `k31_kda_cfbi.py` defaults to contract v6 with 16-token chunks and a per-head FP32 `[17][256]` row cache (v5 is selected via an env var). This walkthrough follows the pinned commit's default runtime. [Current KDA runtime](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/vllm/models/kimi_k3/nvidia/k31_kda_cfbi.py), [v6 CUDA implementation](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/csrc/k31/kda/kda_cfbi_v6.cu)

The engineering cost is concrete: more state to allocate, copy and restore. Whenever you touch prefix-cache boundaries or weight sync, all of that state has to move cleanly—determinism is wired directly into cache management.

### 6.2 Lock summation order even when TP/EP changes

Tensor parallelism splits a matmul across cards and sums the partial results. If changing TP changes the local tiles and reduction tree, low-precision rounding shifts too. Being repeatable inside one fixed topology is not enough when training and rollout run on different topologies.

`k31_tp_ordered.py` combines row-parallel outputs in global chunk order, accumulates intermediates in FP32 and rounds back to BF16 at a fixed boundary—cleanly separating where work runs from the order in which results are summed. [Ordered TP implementation](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/vllm/distributed/device_communicators/k31_tp_ordered.py)

MoE needs the same locked combination order for expert outputs. Placement is a deployment decision, and placement must not dictate summation order. Instead of loosening output tolerances, the alignment stack bakes these conventions into the shared forward code used by both inference and training.

### 6.3 LoRA sync is more than copying two matrices

This recipe freezes the base model, trains adapters only, and syncs updated adapters to persistent rollout engines. Matching A and B names and values is the easy part; bitwise parity also checks where `alpha/r` gets multiplied, when BF16 casts happen, whether base and delta are added before rounding, and how gradients reduce for adapter parameters shared across experts.

A concrete example: `round(base + delta)` generally differs from `round(base) + round(delta)`. Multiplying scaling into high-precision B before casting also differs from casting first and scaling afterward. On paper those look identical; under bitwise checks they are two different algorithms. [Training linear layers and LoRA](https://github.com/Inferact/zero-mismatch-rl/blob/8dd1d2bcb8561380c0341391ecd5d1bda9a55380/experimental/lite/megatron/lite/model/k31/vllm/primitive/linear.py)

"Whole-model LoRA" in the announcement refers to broad adapter coverage across attention projections and all experts. The 2.8T base stays frozen, along with boundaries such as discrete indexing paths. [LoRA targets in the recipe](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)

### 6.4 Pin the software environment, not just the model

The recipe checks `VLLM_BATCH_INVARIANT=1` alongside the required KV dtype, attention/top-k backends, workspace and runtime settings. The image installer records file manifests and hashes to confirm dependency installation did not overwrite critical files, and startup checks verify that every Ray GPU node imported the exact same packages.

The design wisely treats a single env flag as insufficient: if training and rollout accidentally import slightly different builds, the numerical contract breaks before step 1 starts. [Image definition](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/docker/Dockerfile.k31_true_on_policy_preview), [installation checks](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/docker/k31/install_k31.sh)

## 7. Do not miss backward: aligned forwards still use surrogate gradients

This detail from the source deserves more attention than the headline gives it.

Megatron's `primitive/kda.py` states plainly that CF-BI has no dedicated backward kernel. Forward executes the rollout path; backward recomputes the differentiable FLA `chunk_kda` graph and propagates gradients via its vector-Jacobian product. The file itself calls this a straight-through gradient of a neighboring function.

So two facts hold simultaneously:

- Forward: rollout and trainer produce bitwise-identical token log-probs.
- Backward: certain operators use approximate surrogate gradients instead of exact derivatives through actual rounding, quantization and discrete selection.

Surrogate gradients are standard fare in low-precision training; the discipline is testing forward probability parity and backward gradient quality separately. The source file includes error numbers for its own gradient checks, and longer runs across fresh data distributions and configs will still need separate validation. [KDA autograd implementation and scope](https://github.com/Inferact/zero-mismatch-rl/blob/8dd1d2bcb8561380c0341391ecd5d1bda9a55380/experimental/lite/megatron/lite/model/k31/vllm/primitive/kda.py)

One quick reminder: zero-mismatch removes execution mismatch, leaving classic RL issues—reward noise, data bias, advantage-estimation variance and oversized policy updates—to the training algorithm itself.

## 8. What the experiments show, and what is still missing

### 8.1 Numbers you can quote today

The [pinned case README](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md) reports a run on 4 nodes × 4 GB300s, rank-32 LoRA and 100 DAPO steps where rollout/trainer log-prob mismatch stayed zero on every step. Across AIME 2024/2025/2026, mean@8 climbed from 0.451 to 0.664 and pass@8 from 0.633 to 0.867. Training ran on Megatron/mLite plus verl, with vLLM handling rollout.

That proves the aligned path finishes real long runs and posts clear benchmark gains. Isolating how much of that gain came specifically from zero-mismatch takes controlled ablations holding data, seeds, compute budget, initial adapters and eval rules fixed, with variance reported.

Read the layout lines carefully: the README's general supported config lists TP8/EP8 for rollout, while the 100-step experiment hardware line lists DP16/EP16. Treat them as separate setups rather than splicing them with the cost table below.

### 8.2 Consistency still pays a speed tax

The README benchmarks BI on vs off using the same image and recipe, with LoRA active on every request. Rollout runs as two TP8/EP8 replicas across four GB300 nodes:

| Metric | BI off | BI on | Reported change |
|---|---:|---:|---:|
| RL step 1 rollout, memory utilization 0.87 | 353 s | 412 s | ~17% slower |
| Full RL step 1 | 1,330 s | 1,525 s | ~15% slower |
| Serving with LoRA, utilization 0.90, concurrency 128 | 1,708 token/s | 1,543 token/s | ~9.7% lower throughput |

Keep two points in mind when reading the table: the first two rows time step 1 (rather than a 100-step mean), and the third is a standalone serving run—exact overhead shifts with the workload. The case also notes that at another memory-utilization setting, CUDA graph memory under BI off ate into available KV and shifted the comparison; the README lists that root cause as still under measurement. [Cost table and notes](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)

For training teams, total GPU-hours to target quality matters far more than rollout token/s on a single step. Alignment may save debugging time, reruns and off-policy workarounds, though current public data stops short of proving a universal net win.

### 8.3 The public code is still a snapshot, not plug-and-play

The authors note that the three code branches are single-commit worktree snapshots rather than clean patch stacks you can cherry-pick onto arbitrary upstream releases. Docker builds require matching base images and vLLM, Megatron and verl sources; current KDA kernel build targets include `sm_100a/sm_103a`. Meanwhile, CP=2 currently has only a bitwise microbenchmark against CP=1, with no full RL run yet.

Breaking capability into four buckets keeps things honest: inference availability, fastest serving path, batch invariance, and training backward support. Verify each of those four independently on whichever hardware you plan to use.

## 9. What day-zero integration actually shipped

A launch-day "day-zero support" badge can mean very different milestones: a merged model registration, a ready-to-pull custom image, a fast path on a preview branch, a training script in a Draft PR, or a backend that needs compiling from source. Day zero is a schedule marker, not a maturity tier.

The repo and PR statuses below capture a public snapshot from 2026-11-05 02:05 UTC (10:05 Beijing time). This article covers Kimi K3.1 Pro; where other repos use the shorthand "Kimi-K3.1," we keep their naming and check scope from their checkpoint and architecture notes.

### 9.1 Step one: read the checkpoint correctly

In [vllm-torchtpu #2775](https://github.com/vllm-project/vllm-torchtpu/pull/2775), the older K3 code built dense attention for MLA layers and had no module for K3.1's indexer weights. Proper integration took far more than adding a model name:

- Parse the new config and `dsa_config` to construct sparse MLA at the designated layers.
- Register the model class and map checkpoint tensors like `indexer.wk` and `indexer.weights_proj`.
- Preserve K3 chat rendering and tool-call token semantics so accurate logits actually produce valid API outputs.
- Reject unsupported configs before kicking off a multi-terabyte weight load.

This is the unglamorous foundation of day-zero work: load weights right, build the right architecture, honor the I/O protocol. Miss any one of those and every throughput number downstream loses meaning.

### 9.2 vLLM: wiring the new structure into the full serving stack

vLLM's real contribution goes past writing a DSA kernel—it integrates the sparse layers with hybrid caching, prefix reuse, parallel layouts and speculative verification. Packed cache, token-sharded prefill, DCP and fused decode each tackle a concrete bottleneck: allocation, duplicate work, capacity scaling and low-latency decode.

The mainline GPU model PR, [vLLM #65685](https://github.com/vllm-project/vllm/pull/65685), opened November 4 at 15:35:36 UTC and was still Open at snapshot time. The [official recipe source](https://github.com/vllm-project/vllm/blob/7ecc83a9877552a5f4be31c133ab8502dd40f50e/recipes/models/moonshotai/Kimi-K3.1-Pro.yaml) marks `nightly_required`, disables pip install and notes support is absent from wheels; delivery runs through dedicated images—`vllm/vllm-openai:kimi-k31` for NVIDIA and `vllm/vllm-openai-rocm:kimi-k31` for AMD. The page lists a 0.34.0 minimum version field, while installation still goes through those dedicated images.

The recipe also pins the low-latency path to specific TP/DCP layouts, specifies NVFP4 KV with separate index precision, and emits hardware-specific launch commands. The optimizations in the blog follow explicit combination rules, making that runnable recipe a core part of the deliverable.

Cross-hardware support goes beyond recompiling CUDA kernels too. The TPU PR reconciles a unified cache pool with per-layer arrays, fixes copy-on-write on shared block IDs for prefix caching, and budgets dense MLA cache separately for the DSpark draft—finishing the full state lifecycle.

At snapshot time, both the TPU model PR and [vLLM recipe #65725](https://github.com/vllm-project/vllm/pull/65725) remained Open. The recipe notes no formal release or public image yet, requiring source builds with text-only support; DSpark and DCP are mutually exclusive, async speculative scheduling depends on another PR, and P/D disaggregation is unsupported. One minor discrepancy worth checking before doing per-chip comparisons: the blog and recipe quote slightly different TPU slice chip counts.

### 9.3 How verl, Megatron and vLLM split the work

Zero-mismatch divides alignment duties across three dedicated branches:

| Role | Work done | Key constraint |
|---|---|---|
| Dedicated vLLM branch | Batch-invariant KDA, fixed-order reductions, LoRA-aware kernels and a forward pass reusable by training | Swapping in the fastest standard serving path breaks the numerical contract |
| Dedicated Megatron/mLite branch | Wraps inference forward as training modules, supplies differentiable backward, handles PP/EP, checkpoints and adapter layout | Validate forward parity and surrogate gradient quality separately |
| Dedicated verl branch | Orchestrates rollout, scoring, updates and adapter sync; validates configs and per-node package provenance | Recipe, model, image and topology must match as a set |

All three live as dedicated worktree snapshots inside Inferact/zero-mismatch-rl, outside upstream releases of `vllm-project/vllm`, `verl-project/verl` or NVIDIA Megatron. Adopting them means owning upstream rebasing, private interface churn and build provenance yourself.

One solid touch: beyond theta0 alignment, the recipe includes `quick_alignment_test` and a full `aligned` mode, with the former cycling through multiple updates and sync checks. That exercises real RL failure modes far better than screenshotting zero error on an untrained adapter. [Recipe and startup checks](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)

### 9.4 Miles takes a different path

Docs in [Miles #4665](https://github.com/radixark/miles/pull/4665) merged into main on November 4 at 21:44:59 UTC, while the model implementation ([#4666](https://github.com/radixark/miles/pull/4666)) and W4A16 LoRA recipe ([#4667](https://github.com/radixark/miles/pull/4667)) were still Draft at snapshot time. The docs call for the `radixark/miles:kimi-k31` image and SGLang's dedicated `sglang-miles-kimi-k31` branch.

Three implementation choices stand out:

- Discrete-path alignment for sparse training and rollout. The model PR adds a DSA indexer to MLA layers with support for replaying rollout-selected indices; under zigzag CP, local queries, gathered KV and replay indices all map back into shared global packed coordinates. That locks down exactly which history positions training actually attends to.
- Keeping frozen experts in MXFP4 so LoRA training avoids expanding the 2.8T base into BF16. The recipe keeps `weight_packed/weight_scale`, dequantizing inside expert compute while training state stays mostly BF16 adapters; export streams adapters by module and PP stage to cap peak aggregation memory. Memory feasibility and sync cost drive this design.
- Tool-call token protocol hygiene. The TITO path reconciles engines stopping at tool-call delimiters against chat templates closing full messages. Even a single-token completion mismatch gives rollout and training different inputs, ending numerical alignment before kernels even run.

The recipe documents 32 H200 and 16 B300 paths, though its reported log-prob gap remains nonzero. Miles's replay plus quantized LoRA stack overlaps in spirit with Inferact's zero-mismatch work, with distinct kernel constraints and verification metrics.

### 9.5 SGLang: packaging long-session strategies as selectable recipes

The pinned [SGLang cookbook source](https://github.com/sgl-project/sglang/blob/bf40ca98f4287347ec8d19662aa390eacc253a1e/docs/cookbook/autoregressive/Moonshotai/Kimi-K3.1-Pro.mdx) targets the `kimi-k3.1-day-0` branch or dedicated images like `lmsysorg/sglang:dev-kimi-k31-pro`. Its engineering choices break cleanly by serving mode:

- Separate parallel layouts for prefill and decode. High-throughput prefill pairs PP4×PCP2 with MegaMoE; decode offers TP8, DCP8 and other targeted paths.
- DFlash2 integrated with state recovery. Speculative verification on hybrid KDA models tracks recurrent state alongside KV, requiring the ReplaySSM path; in P/D disaggregation, both prefill and decode run the draft because prefill builds the draft KV ring that decode reads.
- HiCache sizes more than MLA KV. Host slots for KDA state can cap prefix hit rates first, so the AMD recipe budgets host KV and KDA state separately and flags monokernel paths that conflict with HiCache.
- Per-command verification status. Docs label each command Verified, in verification or unverified; derived Playground configs on the same hardware require their own checks.

Check the provenance of the GB300 AgentX numbers too: those cookbook commands come from a November 3 tuning snapshot using fixed acceptance length and an image built from `9ab3c28176` plus unmerged edits. The docs explicitly mark them outside InferenceX submissions and unaligned with the public dev image. Worth studying for ideas—less useful for ranking vLLM against SGLang head to head given different snapshots, routers and verification states.

### 9.6 How I judge this wave of day-zero work

Instead of counting logos on a support matrix, I look at whether the new model structure actually made it all the way down the engineering stack:

```text
config / weight mapping
      ↓
actual attention and MoE compute
      ↓
KV / recurrent state / prefix-cache lifecycle
      ↓
parallelism, communication, speculative verification and scheduling
      ↓
training backward, adapter export and weight sync
      ↓
tiered acceptance for function, quality, numerics and speed
```

K3.1 is tricky precisely because all six layers couple together. What keeps a system healthy long term is unglamorous work: weight mapping, cache copies, rebuilding derived state after updates, locking reduction order and making sure tests hit the real branches. None of that reduces cleanly to a single speedup multiplier.

## 10. debugging-mismatch: turning "numbers look off" into a locatable bug

The repo's [debugging-mismatch](https://github.com/Inferact/zero-mismatch-rl/tree/abdcc241b847fc97da03e5fc05bc7c897a795de2/skill/guides/debugging-mismatch) guide lays out an evidence-driven triage process. It fixes comparison targets, observation boundaries and search order, curbing the reflex to crank up precision or flip random deterministic flags the moment KL spikes.

### 10.1 Isolate which side owns the drift

Start with four experiment groups:

| Group | Hold fixed / vary | Question answered |
|---|---|---|
| Within inference | Fix inputs and weights; vary reruns, single vs mixed batch, prefill vs decode | Does scheduling or execution shape shift rollout? |
| Within training | Same trajectory and weights; vary recomputation and packing | Does the training forward drift by itself? |
| Training vs inference | Fix tokens, policy version and scoring definition | Is there a cross-engine semantic or numerical gap? |
| Scorer | Feed identical logits; check dtype, temperature, logsumexp, vocab-shard reduction | Does post-model probability math introduce the gap? |

This order saves wasted effort. If logits match while log-probs differ, staring at attention precision gets you nowhere. If multiple responses to the same prompt already diverge on the shared prefix, inspect engine execution before touching the reward function.

### 10.2 Hunt for the earliest semantic divergence, not the biggest error

The guide sweeps block boundaries coarsely first, then drills into the first suspicious module with identical inputs for operator A/B tests. Comparison points must share exact semantics: pre- or post-norm, pre- or post-residual add, natural log or log2 LSE.

Treat "bisect" carefully rather than as a blind binary search on layer index. Rounding can wipe out a small gap downstream, so error does not grow monotonically with depth. Even after finding the first differing output, verify that its inputs matched before blaming that operator.

Follow this order: inputs and masks → weights and versions → discrete paths like top-k → kernel numerics → precision contract. For MoE or sparse indexing, check selected sets, ordering, tie-breaking and flip rate first; once routes diverge, floating-point tolerances just disguise a semantic bug as rounding noise.

### 10.3 Watch out for hidden coupling in ablations

When disabling CUDA graphs makes a mismatch vanish, hold off on blaming graphs. That flag can silently alter batching, scheduling, kernel selection or workspace layout. Clean attribution locks offline inputs and batch shape, then checks logs or counters to confirm the target code path actually ran.

Another classic trap is VACUOUS validation: a test prints `max_abs=0` while containing zero valid tokens or never entering the target branch. Likewise, successful cross-node initialization only confirms processes booted—real transfers and bandwidth need actual payloads.

For bitwise verification, keep the native dtype and compare raw bits directly. Ordinary float equality treats `+0.0` and `-0.0` as identical, and casting or parsing printed logs destroys raw bit patterns. Keep request IDs, valid-token masks, weight versions and packing maps so checks cover every sample rather than silently taking an intersection.

### 10.4 It is a playbook, not a turnkey script bundle

`06-artifacts.md` puts it plainly: the repo ships no generic log-prob, layer-trace or replay-comparison scripts. Files named `fixed_token_oracle.py` and `rl_source_snapshot.py` live in an external companion toolkit. What you get directly are procedures, experiment templates and short snippets; each framework still wires its own capture and diff tooling. [Tools and evidence scope](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/skill/guides/debugging-mismatch/06-artifacts.md)

The guide also mixes historical cases, source audits and open mechanistic hypotheses—great for framing experiments, while upstream merge status and general TIS claims need their own verification.

Paired with K3.1, the guide fits naturally: zero-mismatch shows one strict alignment build, and debugging-mismatch spells out how to prove or falsify such claims. Its lasting value is making drift reproducible, locatable and attributable; other teams can still weigh whether full bitwise parity earns its keep.

## 11. What I would check in my own acceptance suite

Working from the public implementation above, here is the checklist I would run:

### Inference acceptance

1. Pin versions and formats: log model, adapter, vLLM and kernel dependency versions, with weight, latent and index-key precisions recorded separately.
2. Split metrics into four buckets: long-prompt TTFT, short-append TTFT on a cached prefix, decode TPOT, and throughput under a tail-latency SLA.
3. Replay real session shapes: mix short and long contexts, shared prefixes, multi-turn sessions and high concurrency, tracking preemptions and recomputes.
4. Separate capacity from performance: measure usable KV with real weights loaded first, then test whether target concurrency holds latency SLAs.
5. Measure real speculative acceptance: record sampling settings, draft version and per-task acceptance length instead of treating synthetic acceptance as a production forecast.

### RL alignment acceptance

1. Start with identical weights and inputs: report nonzero sampled-token log-prob diff counts, max absolute diff and bitwise match rate so signed errors cannot cancel inside averages.
2. Perturb batch composition deliberately: run the same sample solo, inside mixed short/long batches, through chunked prefill and into continuing decode to confirm values stay put.
3. Exercise full state lifecycles: prefix hits, cache copies, preemption recovery, LoRA load/unload and multiple update rounds—one clean first adapter sync is only step one.
4. Test parallel layouts inside the deployment matrix: verify each TP/EP/PP/CP combination you actually run rather than extrapolating from one microbenchmark.
5. Test gradients independently: finite values, reference-gradient error, shared-expert parameter reductions, plus long-run reward and validation curves.
6. Price total cost last: compare BI on vs off at equal quality and compute budget rather than blaming a single env var for differences across backends or cache sizes.

## Conclusion: the inference engine is becoming part of the training algorithm

On the inference side, K3.1 reshapes data flow and compute around long context: narrower index filtering, a cache layout matched to hybrid state, per-module parallelism and leaner small-batch execution.

Zero-mismatch takes the next step by making the training forward pass obey the deployment engine's numerical contract directly. That turns the inference implementation from a post-training accelerator into part of the policy definition itself.

Three signals will show how far this approach matures: how wide forward parity stretches, how reliably surrogate gradients and long runs behave, and whether total cost to target quality comes out ahead. K3.1 gives the field a concrete engineering stake in the ground; moving to new models, precisions or hardware means gathering that same ledger of evidence again.

### Reading and reproduction entry points

- [Original vLLM launch post and interactive charts](https://vllm.ai/blog/2026-11-04-kimi-k31-pro)
- [K3.1 case results, main doc pinned at abdcc241](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)
- [Training recipe, verl pinned at 4a177e27](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)
- [Inference code, vLLM pinned at 5735778f](https://github.com/Inferact/zero-mismatch-rl/tree/5735778f43f7d94108d432706dc5b17765bf723a)
- [Training code, Megatron pinned at 8dd1d2bc](https://github.com/Inferact/zero-mismatch-rl/tree/8dd1d2bcb8561380c0341391ecd5d1bda9a55380)
