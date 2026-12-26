---
layout: post
permalink: /en/2026/11/05/kimi-k31-inference-zero-mismatch/v1/
title: "Kimi K3.1 Pro and zero-mismatch: speeding up inference and aligning training with the engine that serves it"
date: 2026-11-05T10:00:00+08:00
summary: "From sparse attention, caching and parallelism to batch-invariant KDA, MoE reductions, LoRA synchronization and mismatch diagnosis, we examine K3.1 Pro inference and RL engineering. Pinned source and day-zero PRs distinguish the contributions, delivery status and validation scope of vLLM, verl, Megatron, SGLang and Miles."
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
translated_on: "2026-12-03"
source_sha256: e59fe59b831772f3dd36a512ef501520e0be32f455768060bcf34721d74eb369
lang: en
version_of: /en/2026/11/05/kimi-k31-inference-zero-mismatch/
alternate: /2026/11/05/kimi-k31-inference-zero-mismatch/v1/
---

Two questions run through the Kimi K3.1 Pro release. **How does an inference system read less data and avoid duplicate work? How does an RL system ensure the policy generating trajectories is the one whose probabilities are calculated during training?** The first affects serving cost and interactive speed. The second affects whether the training signal is trustworthy.

They meet in the kernels. How matrix multiplication, cache quantization, expert reductions and linear attention execute determines both speed and the probabilities actually produced in floating point. Identical model parameters are only the starting point for alignment.

We use the November 4, 2026 [vLLM release article](https://vllm.ai/blog/2026-11-04-kimi-k31-pro), together with the Inferact open-source case and pinned source checked November 5. **We did not rerun tests on a GB300 cluster.** Experimental numbers are project reports. We identify our own derivations and engineering judgments separately. The subject is K3.1 Pro inference and LoRA RL, without attempting a model capability ranking across tasks.

## 1. A map of the system

Start by separating three different forms of sparsity.

| Structure | Role in the system | Common misunderstanding |
|---|---|---|
| KDA linear attention | Carries historical information in recurrent state | Mathematically equivalent recurrences need not give identical floating-point results in different kernels |
| MLA with a DSA index | Filters historical positions before accessing selected latents | The filter still scans history. Total work depends on context length |
| MoE | Activates only some experts per token | Less active compute does not remove the need to store or schedule the expert weights |

The release describes **93 layers, of which 69 use KDA and 24 use MLA. The MLA layers add a top-2048 DSA index. The model has 2.8T total parameters, 104B active parameters, 16 of 896 experts activated per token and a 1M context window.** These are publisher specifications without independent measurement here. [Architecture and public figures](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#whats-new-in-kimi-k31-pro)

This combination requires managing **per-token history, per-request recurrent state and distributed expert weights** together. A faster attention kernel need not speed up the whole system by the same factor.

## 2. Sparse attention reduces the history read at each step

### 2.1 Why build a small index first?

In long-context generation, each new query needs information from history. Reading full latents for all positions every time increases memory bandwidth pressure as context grows. DSA uses two levels of access. It filters with small keys and reads larger latents only for selected positions.

The difference in widths creates the potential saving even though history is still present. In the release's FP8 accounting, an index key with its scale occupies **132 bytes**, an MLA latent **576 bytes**, and at most **2,048** positions are selected. Let N be history length. Ignoring output, metadata and cache reuse, we derive this simplified read-traffic model:

```text
Dense MLA: 576 × N
DSA: 132 × N + 576 × min(N, 2048)

When N ≥ 2048:
DSA / dense MLA ≈ 132/576 + 2048/N
               ≈ 22.92% + 2048/N
```

At sufficiently long context this approaches 23%. **It estimates the fraction of bytes read for a specific attention layer and format. Taking its reciprocal cannot establish a 4.36× model speedup.** Index scoring, top-k, sparse gathers, MoE, KDA, communication and scheduling all take time. [Byte accounting and mechanism](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#sparse-attention-in-k31-pro)

The formula suggests two deployment considerations. At shorter contexts, reading full latents for the fixed top-k accounts for a larger share. At very long contexts the index scan itself becomes a material linear cost. Sparse attention alone cannot solve latency at every length.

### 2.2 Exact relative to what?

There are at least two distinct meanings of exactness:

- **Attention on the selected set.** The implementation can exactly evaluate the attention defined by this sparse model.
- **Merging distributed top-k.** It can return the same result as global top-k on the same index scores.

Neither implies equality with the output of original full dense attention. DSA is the model's intended selection mechanism, and quantized keys may change scores and selected positions. A format migration needs quality and routing-stability tests beyond verifying that the kernel runs.

## 3. Capacity and bandwidth are different optimization targets

Adding an index has a seemingly counterintuitive effect. **Bytes read per step can fall while stored state increases.** The latent remains and now has a history index alongside it.

For a long-context system, keep three accounts:

1. **Persistent state.** Model weights, KV for all active requests and KDA state.
2. **Workspace.** Temporary or reserved memory for prefill, communication, quantization, CUDA graphs and other paths.
3. **Traffic.** Bytes read and written per generation step and bytes transferred between GPUs or prefill/decode instances.

Reducing traffic need not reduce persistent state. Additional communication workspace may even trade some cacheable tokens for lower latency. A single model-memory figure obscures these trade-offs.

### 3.1 Why the hybrid cache needs a different layout

Per-token MLA latents, index keys and per-request KDA state differ in size. Uniform large pages can waste space by padding smaller objects. Managing each class independently can fragment scheduling and transfers.

The release packs multiple kinds of state into blocks. This separates the **physical allocation unit** from **logical pages required by kernels**. The allocator manages contiguous blocks while compute entry points map to the addresses they need. This can also coalesce transfers between disaggregated prefill and decode. [Cache layout](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#a-kv-cache-for-three-kinds-of-state)

In our analysis, a hybrid model's cache is a shared interface for scheduling, prefix reuse, recovery from preemption and inter-instance transfer. Adding recurrent state or changing quantization can require rechecking all those lifecycles.

### 3.2 How many 1M contexts fit does not measure concurrent performance

The source's [interactive capacity chart](https://vllm.ai/blog-assets/interactive_pages/kimi-k31-kv-capacity.html) describes 8×GB300, dummy weights, `max-model-len=1M` and `max-num-seqs=64`. “Contexts fit” divides engine-reported KV token capacity by context length. The separate `max-num-seqs` limit still caps concurrency.

These values measure **how much history the cache budget can hold**. They cannot establish that each such real session will meet a target speed concurrently. Capacity acceptance must include weight loading, workspace, request length distribution, KDA state, prefix sharing and fragmentation. Performance acceptance separately needs latency and throughput tests. Both should use the final production configuration.

## 4. Parallelism: keeping the compute savings after communication

### 4.1 Why prefill cannot rely solely on head partitioning

MLA shares latents across heads. With head partitioning, each card may hold a few heads yet still read the entire history. Adding devices then does not evenly divide that work. Repeating the lightweight indexer makes the duplication more apparent.

Token sharding assigns each card a subset of query positions and the full head set, then moves results back into the layout other modules need. Two layout exchanges replace multiple copies of work. Causal attention exposes different history lengths at different positions, so query work must also be balanced across devices.

A general conclusion follows: **the parallel layout can change within the model**. When submodules favor different layouts, a conversion pays if saved compute covers communication. The name of a parallel strategy does not decide that trade-off.

With **8×GB300, real weights, one request and a 340K prompt**, the source reports token-sharded prefill cutting TTFT from **15.89 to 9.42 seconds**. This is an end-to-end first-token comparison, distinct from its other single-layer attention microbenchmarks. [Test conditions](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#prefill-shard-the-attention-by-token-not-by-head)

### 4.2 DCP partitions history and creates a global selection problem

When KV is split by token, each card sees only its history slice. Sparse attention needs globally selected positions beyond local rankings.

A common optimization exchanges a small number of candidates, detects any omitted elements that should qualify and sends additional candidates if necessary. **Lower average traffic must coexist with worst-case correctness.** Otherwise a traffic reduction can change the attention set. The vLLM release retains detection and supplemental transmission.

History sharding makes better use of aggregate memory for long contexts while adding cross-card coordination at each layer. At low concurrency with enough cache already, that communication may not pay. Compare TP and DCP on capacity, TPOT and tail latency as well as capacity multiples.

The source's **4.1–4.3× DCP prefill improvement measures one attention layer**. For fused decode at **DCP8, 32K context and concurrency one**, it reports TPOT of **11.48→5.96 ms**. The figures cannot be multiplied or generalized to every request. [DCP and decode results](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#long-context-decode-context-parallelism-with-a-sparse-indexer)

### 4.3 Speculative decoding and AgentX need different kinds of evidence

Speculative decoding replaces serial generation by an expensive model with proposals from a cheaper model and batched verification by the expensive one. Net gains depend on accepted length, verification cost, batch size and request lengths, beyond the draft token count.

The DSpark preview reported mean acceptance length **4.597** on **GSM8K, temperature 1.0, top-p 0.95 and seven draft tokens**, and roughly **3× decode speedup** on **8×GB300, TP8, batch 1**.

The AgentX chart uses **synthetic acceptance length**. It controls acceptance to explore the serving system's performance frontier. It does not show that real agent tasks naturally achieve the same acceptance and end-to-end results. Per-user speed and total throughput per GPU are different metrics. The fastest interactive point and the maximum-throughput point use different configurations. In particular, preserve the original definition of total tokens/s. Aggregate workload throughput is not simply output generation speed. [Original DSpark and AgentX notes](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#speculative-decoding-with-dspark)

At minimum, we would read measured sampling acceptance separately from the scheduling curve. A business decision needs their joint measurement on the same real requests.

## 5. What does zero-mismatch eliminate?

### 5.1 Matching weights can still yield different effective policies

An RL rollout engine generates responses under the current policy and stores the generated tokens' log-probabilities. A trainer recomputes probabilities for the same trajectories to construct the policy update.

Ideally, identical weight versions and token prefixes should yield identical probabilities in both engines. In practice inference may decode token by token, use continuous batching and read quantized KV. Training may pack full sequences into large matrices and use different attention and reduction kernels. Floating-point addition is non-associative, so changing execution order can change results.

In MoE and DSA, errors can also cross discrete top-k boundaries. Two close scores swapping order can select a different expert or historical position. A difference in the final decimal place can then change the subsequent computation path.

For the same prefix, let the rollout behavior probability be `p_rollout` and the trainer's probability recomputed at the same old weights be `p_train_old`. A simple diagnostic is:

```text
Numerical mismatch: Δ = log p_train_old − log p_rollout
Corresponding ratio: exp(Δ)

Ideal alignment: Δ = 0, so the ratio = 1
```

Whenever Δ is nonzero, the training system sees a contribution from engine execution alongside changes due to policy learning. Zero-mismatch seeks to remove that execution difference. Stale policies in asynchronous rollout using old weights are a separate problem. If generation and training use different policy versions, numerical consistency cannot replace version alignment or off-policy correction.

### 5.2 Four distinct meanings of zero

1. **Zero rollout/trainer numerical mismatch on the same trajectory and weights.** This is the work's central claim.
2. **Zero difference between new and old policies.** After a training update that would usually mean the policy had not changed.
3. **Zero KL between policy and reference model.** This compares a different pair under a different constraint.
4. **Strictly zero mathematical KL over the entire vocabulary distribution.** Sampled-token logs alone cannot prove this for every token on every input.

Read the blog summary's “zero PPO KL” alongside its body and code as **the reported rollout/trainer alignment metric for that run**. It does not imply every policy difference vanishes after an optimizer update or that update size no longer needs control. [Case and recipe](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)

## 6. The implementation: reusing inference's numerical definition in the training forward pass

The approach goes beyond setting the same random seed. It constrains per-token expressions, where quantization occurs, reduction order, LoRA merging and kernel behavior across execution shapes.

### 6.1 KDA illustrates the difficulty

Linear attention typically offers two efficient forms: parallel chunks for prefill and token-wise recurrence for decode. They can be equivalent over real numbers yet differ bitwise due to rounding and accumulation order. Mixed batches add another problem. If scheduling sends a given decode token down a different path, its probability can depend on other requests.

CF-BI defines a common **row-level computation contract**. Each position depends on state at chunk entry and on earlier rows. Prefill computes the rows in batches, while decode computes the new row in the same operation order. The system therefore retains required rows and positions for the open chunk as well as final recurrent state.

There is a version discrepancy. The case README and early design notes still describe **64-token chunks**, but in the pinned vLLM revision we examined, `k31_kda_cfbi.py` defaults to **contract v6 with 16-token chunks** and an FP32 `[17][256]` row cache per head. An environment variable explicitly selects v5. **Our description follows the pinned runtime's defaults.** [Current KDA runtime](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/vllm/models/kimi_k3/nvidia/k31_kda_cfbi.py), [v6 CUDA implementation](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/csrc/k31/kda/kda_cfbi_v6.cu)

This has a concrete cost. More state must be allocated, copied and restored. Changes to prefix-cache boundaries or weight synchronization must handle all state correctly. Determinism depends on cache management.

### 6.2 Keep reduction order fixed across TP/EP changes

Tensor parallelism splits a matrix multiplication across cards and combines local sums. If changing TP also changes local multiplication chunks and the addition tree, final low-precision rounding can change. Reproducibility within one fixed topology does not guarantee consistency when training and inference use different topologies.

The current `k31_tp_ordered.py` combines row-parallel results in **global chunk order**, accumulates intermediates in FP32 and rounds to BF16 at the specified point. This separates where work runs from the order in which its outputs are summed. [Ordered TP implementation](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/vllm/distributed/device_communicators/k31_tp_ordered.py)

MoE similarly needs a fixed order for combining expert outputs. Expert placement is a deployment decision, but probabilities depend on placement if it changes summation order. The alignment path encodes these conventions in the shared inference and training forward implementation, beyond applying a tolerance to outputs.

### 6.3 LoRA synchronization involves more than two matrices

The current recipe trains only adapters, freezing the base model. After updates, adapters are synchronized to persistent rollout engines. Alongside matching A/B names and values, check where `alpha/r` is applied, when BF16 conversion occurs, whether the base and delta are added before rounding and how gradients are reduced for adapter parameters shared across experts.

For example, `round(base + delta)` generally differs from `round(base) + round(delta)`. Multiplying scaling into high-precision B before conversion can differ from converting first and scaling afterward. These may look like one formula on paper but are distinct algorithms for bitwise alignment. [Training linear layers and LoRA](https://github.com/Inferact/zero-mismatch-rl/blob/8dd1d2bcb8561380c0341391ecd5d1bda9a55380/experimental/lite/megatron/lite/model/k31/vllm/primitive/linear.py)

“Whole-model LoRA” in the release means broad coverage of attention projections and all experts. **The 2.8T base parameters remain frozen, and adapters are not attached to every internal tensor.** The current implementation freezes paths such as discrete indexing and defines specific boundaries. [LoRA targets in the recipe](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)

### 6.4 Aligning software environments as well as the model

The recipe checks `VLLM_BATCH_INVARIANT=1` together with prescribed KV dtype, attention/top-k backends, workspace and runtime environment. The image installer records file manifests and hashes and verifies that dependency installation did not replace key files. Startup also checks consistency of the packages actually imported on each Ray GPU node.

These checks treat one environment variable as insufficient. If training and rollout processes import different versions by mistake, the numerical contract may already be broken before training begins. [Image definition](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/docker/Dockerfile.k31_true_on_policy_preview), [installation checks](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/docker/k31/install_k31.sh)

## 7. Identical forward passes do not guarantee exact gradients

This distinction in the source deserves more attention than the blog headline suggests.

The current Megatron `primitive/kda.py` states that **CF-BI has no dedicated backward kernel**. Forward uses the rollout computation path. Backward recomputes the differentiable function graph for FLA `chunk_kda` and propagates gradients with its vector–Jacobian product. The code describes this as a straight-through gradient of a neighboring function.

These two properties can therefore hold simultaneously:

- Rollout and trainer forward passes give bitwise-identical token log-probabilities.
- For some operators, training backward uses approximate or surrogate gradients rather than taking exact derivatives through every actual rounding, quantization and discrete selection step.

There is no contradiction. Low-precision training often needs useful gradient estimates, but **forward probability consistency** and **backward gradient quality** require separate acceptance tests. The source gives errors for its specific gradient tests. They cannot replace long-run stability tests or checks across data distributions and configurations. [KDA autograd implementation and scope](https://github.com/Inferact/zero-mismatch-rl/blob/8dd1d2bcb8561380c0341391ecd5d1bda9a55380/experimental/lite/megatron/lite/model/k31/vllm/primitive/kda.py)

Likewise, zero-mismatch cannot eliminate reward noise, data bias, advantage-estimation variance or excessively large policy updates. It removes one important source of systematic error from a broader set of RL instabilities.

## 8. What do the experiments establish, and what remains open?

### 8.1 Results currently available to cite

The [pinned case README](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md) reports that with **four nodes × four GB300s, rank-32 LoRA and 100 DAPO training steps**, rollout/trainer log-probability mismatch was zero at every step. Across AIME 2024/2025/2026, **mean@8 rose from 0.451 to 0.664 and pass@8 from 0.633 to 0.867**. Training used Megatron/mLite and verl, with vLLM for rollout.

This shows that the aligned path can complete real training with improved evaluation metrics. Attributing all improvement to zero-mismatch would require full controls with the same data, seeds, compute budget, initial adapters and evaluation rules, including variation.

The README also gives different rollout layouts for the general supported configuration and the 100-step experiment: TP8/EP8 in the former and DP16/EP16 in the latter. Read them in their respective experiments. Combining general settings and later cost tests would not yield a full reproduction configuration for the 100-step run. The table below is a separate cost comparison.

### 8.2 Consistency still costs speed

The case README compares BI on/off with the same image and recipe, with LoRA on each request. Rollout used two TP8/EP8 replicas on four GB300 nodes:

| Comparison | BI off | BI on | Project-reported change |
|---|---:|---:|---:|
| RL step 1 rollout, memory utilization 0.87 | 353 seconds | 412 seconds | About 17% longer |
| Full RL step 1 | 1,330 seconds | 1,525 seconds | About 15% longer |
| Serving with LoRA, utilization 0.90, concurrency 128 | 1,708 tokens/s | 1,543 tokens/s | Throughput about 9.7% lower |

Three qualifications matter. **The first two rows measure step 1, rather than an average over 100 steps. The third is a separate serving condition. The percentages are workload-specific.** The case also notes that under a different memory-utilization setting, CUDA graph memory use with BI off affected available KV and the relative speeds could change. Its README says the root cause was still being measured. [Cost table and notes](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)

A more informative training metric is total GPU time to target quality, beyond tokens/s during one rollout. Alignment could save diagnostic effort, reruns or compensation, but the public material does not establish a general net cost benefit.

### 8.3 The public code still requires a specific integration

The project says its three code branches are single-commit worktree snapshots. They have yet to become cleanly layered patches that can be cherry-picked onto arbitrary upstream revisions. Docker builds need matching base image, vLLM, Megatron and verl sources. Current KDA kernel targets include `sm_100a/sm_103a`. In the case study, **CP=2 has only a bitwise microbenchmark comparison against CP=1, with no verified RL run**.

Day-zero inference support across hardware does not establish that the zero-mismatch RL stack has been validated across all those devices. Inference availability, fastest serving, batch invariance and training backward support are four separate capabilities to check.

## 9. What day-zero integration delivered, from loading to training

A day-zero announcement can cover very different milestones: a merged model registration, an available dedicated image, a fast path on a preview branch, a training script in a draft PR or a backend requiring a source build. **Day zero commits to timing. It does not specify a uniform maturity level.**

We checked the status below through **2026-11-05 02:05 UTC (10:05 Beijing time)**. It describes the public artifacts at that point. PRs may subsequently change. The main subject is **Kimi K3.1 Pro**. When other repositories use the shorthand “Kimi-K3.1,” we retain their names and take scope from their checkpoint and architecture descriptions.

### 9.1 First, interpret the checkpoint correctly

In [vllm-torchtpu #2775](https://github.com/vllm-project/vllm-torchtpu/pull/2775), the original K3 path constructed dense attention for MLA layers and had no module for K3.1 indexer weights. Integration therefore needed more than a model name:

- Recognize the new config and `dsa_config`, and construct sparse MLA at the specified layers.
- Register the model class and map checkpoint tensors such as `indexer.wk` and `indexer.weights_proj`.
- Preserve K3 chat rendering and tool-call token semantics so that a model producing logits also works through the application interface.
- Reject unsupported configurations before starting a long, large-scale weight load.

Day-zero fundamentals are easy to overlook beneath performance claims: **load parameters correctly, define the right architecture and honor the input/output protocol**. If any of these fail, downstream throughput figures lose their comparability.

### 9.2 Inference integration: bringing a new structure into an existing service

vLLM's contribution extends beyond its DSA kernel to making it work with hybrid cache, prefix reuse, parallel layouts and speculative verification. The packed cache, token-sharded prefill, DCP and fused decode discussed above respectively address allocation, duplicated work, capacity scaling and a low-latency path.

The mainline GPU integration [vLLM #65685](https://github.com/vllm-project/vllm/pull/65685) was opened **November 4 at 15:35:36 UTC** and remained **Open** when checked. The [official recipe source](https://github.com/vllm-project/vllm/blob/7ecc83a9877552a5f4be31c133ab8502dd40f50e/recipes/models/moonshotai/Kimi-K3.1-Pro.yaml) sets `nightly_required`, disables pip installation and says the support was not yet in a wheel. Dedicated images were available as `vllm/vllm-openai:kimi-k31` for NVIDIA and `vllm/vllm-openai-rocm:kimi-k31` for AMD. A minimum-version field of 0.34.0 on the page does not establish that a directly installable stable 0.34.0 had shipped.

The recipe limits its low-latency path to specific TP/DCP layouts, lists NVFP4 KV and independent index precision, and generates different commands by hardware. These executable recipes are part of day-zero delivery. The optimizations in the blog cannot be combined arbitrarily.

Cross-hardware integration goes beyond compiling the same CUDA kernel differently. The TPU PR must reconcile a unified cache pool with per-layer arrays, copy shared block IDs correctly during prefix-cache copy-on-write and explicitly budget dense MLA cache for the DSpark draft. The contribution is **handling the full state lifecycle** as well as completing a forward pass.

The TPU model PR **was still Open**. [vLLM recipe #65725](https://github.com/vllm-project/vllm/pull/65725) also remained Open and said no formal release or public image yet carried support. Source installation was required and support was **text-only**. The PR lists further limits: DSpark and DCP cannot be combined, asynchronous speculative scheduling depends on another PR and P/D disaggregation is unsupported.

The blog's day-zero TPU claim thus has implementation and test evidence, without implying turnkey support in every release or parity with all GPU features. We also found slightly different TPU slice chip counts in the blog and recipe, precluding a per-chip cross-platform performance conclusion here.

### 9.3 How verl, Megatron and vLLM cooperate beyond a rollout training loop

The zero-mismatch approach divides work among three roles:

| Role | Work performed | Scope |
|---|---|---|
| Dedicated vLLM branch | Batch-invariant KDA, fixed-order reductions, LoRA-aware kernels and a forward pass reusable by training | Substituting the fastest ordinary serving path invalidates the original numerical contract unless verified |
| Dedicated Megatron/mLite branch | Wraps inference forward as training modules, provides differentiable backward and handles PP/EP, checkpoints and adapter layouts | Forward agreement and surrogate gradient quality need separate verification |
| Dedicated verl branch | Orchestrates rollout, scoring, updates and adapter synchronization, and checks runtime configurations and software provenance across nodes | Recipe, model, image and topology must match. One environment variable cannot reproduce the run |

The sources are **three specialized worktree snapshots in Inferact/zero-mismatch-rl**. They do not establish that all changes reached official upstream releases of `vllm-project/vllm`, `verl-project/verl` or NVIDIA Megatron. This affects upgrades and maintenance. The branches show the full integration, but users must still manage upstream alignment, changes to private interfaces and build provenance.

The recipe includes theta0 alignment as well as `quick_alignment_test` and a full `aligned` mode. The quick test schedules multiple updates and synchronization checks. This exercises real RL risks more directly than a single zero-error screenshot from an untrained adapter. [Recipe and startup checks](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)

### 9.4 Miles demonstrates another training integration

Documentation in [Miles #4665](https://github.com/radixark/miles/pull/4665) merged on **November 4 at 21:44:59 UTC**, but its model implementation [#4666](https://github.com/radixark/miles/pull/4666) and W4A16 LoRA recipe [#4667](https://github.com/radixark/miles/pull/4667) remained **Draft** when checked. The docs require the `radixark/miles:kimi-k31` image and SGLang's dedicated `sglang-miles-kimi-k31` branch. Documentation merging did not put the dependent training code into main.

Three details stand out:

**First, aligning discrete paths in sparse training and rollout.** The model PR adds a DSA indexer to MLA layers and can replay rollout-selected indices. In zigzag CP, local queries, gathered KV and replay indices must be translated into the same global packed coordinates. This determines which history positions training actually sees, beyond matching tensor shapes.

**Second, frozen experts stay in MXFP4, avoiding full BF16 base expansion for LoRA training.** The recipe retains `weight_packed/weight_scale` and dequantizes during expert computation. Training state is primarily BF16 adapters. Exports stream adapters by module and PP stage to reduce peak memory from aggregating everything at once. The focus is **memory feasibility and synchronization cost**. This does not imply low-precision full-parameter training of every expert.

**Third, tool-call token protocols.** The TITO path must reconcile stopping at a tool-call delimiter with the chat template's rules for closing a complete message. Inconsistent template completion can give rollout and training different tokens for the same conversation. Numerical alignment first requires both sides to see the same tokens.

The recipe publishes paths for 32 H200s and 16 B300s, but its reported log-probability gap remains nonzero. **Miles replay and quantized LoRA integration are separate results from Inferact zero-mismatch.** Their problems overlap, while evidence, kernel constraints and verification metrics differ.

### 9.5 SGLang: selectable serving policies for long sessions

We inspected the pinned [SGLang cookbook source](https://github.com/sgl-project/sglang/blob/bf40ca98f4287347ec8d19662aa390eacc253a1e/docs/cookbook/autoregressive/Moonshotai/Kimi-K3.1-Pro.mdx). It calls for the `kimi-k3.1-day-0` branch or a dedicated image such as `lmsysorg/sglang:dev-kimi-k31-pro`. This does not establish matching functionality in arbitrary stock releases.

Its integration can be read by serving scenario:

- **Independent prefill and decode layouts.** High-throughput prefill offers PP4×PCP2 and MegaMoE. Decode offers TP8, DCP8 and other paths for different objectives. Pipeline, context and expert parallelism serve distinct roles.
- **DFlash2 works with state recovery.** Speculative verification for hybrid KDA needs recurrent state along with ordinary KV. The recipe requires the corresponding ReplaySSM path. With P/D disaggregation, both prefill and decode run the draft, because prefill produces the draft KV ring read by decode.
- **HiCache moves more than MLA KV.** Host slots for KDA state may limit prefix hit rates first. The AMD recipe therefore budgets host KV and KDA state separately, noting that some monokernel paths cannot combine with HiCache.
- **Verification status is command-specific.** The documentation distinguishes Verified, verification in progress and unverified. Playground configurations derived for the same hardware do not automatically inherit measured results.

The GB300 AgentX configuration in the cookbook is a **snapshot of the November 3 tuning event**. It fixes acceptance length and uses an image built from `9ab3c28176` plus unmerged changes. The docs explicitly say these commands **were not an InferenceX submission**. They did not verify exact correspondence with the public development image. The engineering direction is worth studying, but numbers from different snapshots, routers and validation states cannot form a fair vLLM–SGLang ranking.

### 9.6 Evaluating day-zero work

In our view, the important question is whether a new model structure passes through the full engineering chain:

```text
config / weight mapping
      ↓
actual attention and MoE computation
      ↓
KV / recurrent state / prefix-cache lifecycle
      ↓
parallelism, communication, speculative verification and scheduling
      ↓
training backward, adapter export and weight updates
      ↓
separate functional, quality, numerical and performance acceptance
```

K3.1 is difficult because these layers are coupled. Some of the most consequential details are mappings, cache copies, rebuilding derived state after updates, fixing reduction order and making tests actually reach their intended paths. A single speedup multiplier says little about the work that determines long-term usability.

## 10. The debugging-mismatch guide: locating a numerical discrepancy

The repository's [debugging-mismatch](https://github.com/Inferact/zero-mismatch-rl/tree/abdcc241b847fc97da03e5fc05bc7c897a795de2/skill/guides/debugging-mismatch) is an **evidence-driven diagnostic procedure**. It defines comparison targets, observation boundaries and attribution order, avoiding an immediate switch to higher precision or additional deterministic flags whenever KL looks unusual.

### 10.1 Isolate which side exhibits the problem

Organize diagnosis into four experiment groups:

| Group | What to hold fixed and change | Question answered |
|---|---|---|
| Within inference | Fix inputs and weights. Compare reruns, single versus mixed batches, prefill versus decode | Does scheduling or execution shape affect rollout? |
| Within training | Use the same trajectory and weights. Compare recomputation and packing schemes | Does training forward produce its own discrepancies? |
| Across training and inference | Fix tokens, policy version and scoring definition | Are there semantic or numerical differences across engines? |
| Scorer | Feed identical logits and check dtype, temperature, logsumexp and vocabulary-shard reduction | Does the probability calculation after the model introduce the difference? |

This order avoids prematurely blaming the largest model operator. If logits match but log-probabilities differ, changing attention precision will not address the cause. If several responses to the same prompt already disagree on their shared prefix, investigate engine execution before the reward function.

### 10.2 Find the earliest semantic divergence rather than the largest error

The guide recommends a broad scan at block boundaries, then drilling into the first suspicious module and comparing operators on identical inputs. Comparison points must carry the same meaning: before or after normalization, before or after the residual addition, and LSE in natural logarithms or log2.

“Bisect” should not mean a mechanical binary search over arbitrary layer numbers. Rounding can erase differences, so error need not grow monotonically through the stack. Even the first different output does not prove that operator is at fault without verifying its inputs matched.

The diagnostic order is **inputs and mask → weights and versions → discrete paths such as top-k → kernel numerics → precision contract**. For MoE or sparse indexing, compare selected sets, order, tie-breaking and flip rate. If routes already differ, tolerances on later floating-point outputs can disguise a semantic error as numerical noise.

### 10.3 Watch for hidden coupling in ablations

An error disappearing when CUDA graphs are disabled does not by itself prove a graph bug. The flag may also change batching, scheduling, kernel selection or workspace allocation. Fix offline inputs and batches, then use logs or counters to confirm the intended path ran.

A test can print `max_abs=0` while containing no valid tokens or never reaching the path under test. The guide calls this **VACUOUS** validation. Successful cross-node initialization also fails to establish working cross-node transfers or reasonable bandwidth.

Bitwise checks should preserve the original dtype and compare bits directly. Floating-point equality treats `+0.0` and `-0.0` as equal. Casting first or reconstructing values from printed logs cannot establish identity of the original bytes. Retain request IDs, valid-token masks, weight versions and packing maps so comparisons do not silently cover only the intersection of samples.

### 10.4 The guide does not bundle a complete automated troubleshooting toolkit

`06-artifacts.md` says the repository **does not supply generic log-probability, layer-trace or replay-comparison scripts**. Examples such as `fixed_token_oracle.py` and `rl_source_snapshot.py` belong to a companion toolkit outside the repository. Procedures, experiment templates and short examples are directly available. Each framework must still implement its collection and comparison tools. [Tools and evidence scope](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/skill/guides/debugging-mismatch/06-artifacts.md)

The guide also includes historical cases, source audits and proposed mechanisms awaiting verification. They can generate hypotheses, without establishing that every fix merged upstream or that one TIS strategy is universally superior.

The link with K3.1 is direct. Zero-mismatch provides a strict alignment example. Debugging-mismatch describes how to build or refute evidence for such a claim. Its broader value is **making discrepancies reproducible, locatable and attributable**. Other projects need not pursue bitwise identity unconditionally.

## 11. Designing acceptance tests beyond reproducing a headline number

These engineering suggestions follow from the public implementation. The project has not claimed to have run all of them.

### Inference acceptance

1. **Pin versions and formats.** Record model, adapter, vLLM and kernel dependency versions. Record weight, latent and index-key precision separately.
2. **Measure four classes of metrics.** Long-prompt TTFT, TTFT for a short append on a cached prefix, generation TPOT and throughput under a tail-latency constraint.
3. **Use real session distributions.** Cover mixed context lengths, shared prefixes, continuing sessions and high concurrency. Record preemption and recomputation.
4. **Separate capacity and performance tests.** Confirm available KV with actual weight settings, then test whether that concurrency meets serving goals.
5. **Measure real speculative acceptance.** Retain sampling parameters, draft version and acceptance length for each task type. Synthetic acceptance is a controlled input.

### RL alignment acceptance

1. **Start with identical weights and inputs.** Count nonzero sampled-token log-probability differences, maximum absolute error and proportion of bitwise matches. Signed errors can cancel in averages.
2. **Vary batch composition deliberately.** Run a sample alone, with mixed short and long sequences, through chunked prefill and in continuing decode. Check whether its values change.
3. **Cover state lifecycles.** Check prefix hits, cache copies, recovery from preemption, LoRA load/unload and repeated updates. The first successful adapter synchronization covers only one case.
4. **Test parallel layouts within the claimed scope.** Enumerate the TP/EP/PP/CP support matrix. A passing microbenchmark does not establish all combinations.
5. **Verify gradients separately.** Check finite values, reference-gradient errors, reductions of expert-shared parameters, long-run reward and validation curves.
6. **Then compare total cost.** Compare BI on/off at the same task quality and resource budget. Different backend and cache settings cannot isolate the effect of one environment variable.

## Conclusion: the inference engine is becoming part of the training method

K3.1 redistributes data and work for long contexts. It filters with a narrower index, uses a better-fitting cache layout, chooses parallelism by module and reduces execution overhead on small-batch paths.

Zero-mismatch goes further: **the training forward pass follows the deployment engine's numerical conventions directly**. The inference implementation thus becomes part of the concrete definition of the policy being optimized, beyond accelerating a finished model.

This direction deserves attention. Its maturity depends on the scope of forward consistency, reliability of surrogate gradients and long runs, and total cost to target quality. The published result supplies an engineering example. Extending it to other models, precisions and hardware requires evidence for each.

### Reading and reproduction entry points

- [Original vLLM announcement and interactive charts](https://vllm.ai/blog/2026-11-04-kimi-k31-pro)
- [K3.1 case results, main documentation at abdcc241](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)
- [Training recipe, verl pinned at 4a177e27](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)
- [Inference code, vLLM pinned at 5735778f](https://github.com/Inferact/zero-mismatch-rl/tree/5735778f43f7d94108d432706dc5b17765bf723a)
- [Training code, Megatron pinned at 8dd1d2bc](https://github.com/Inferact/zero-mismatch-rl/tree/8dd1d2bcb8561380c0341391ecd5d1bda9a55380)

*Checked November 5, 2026. This article interprets public materials and source code. Except for calculations explicitly identified here, experimental results are the original projects' reports and were not independently reproduced in our environment.*
