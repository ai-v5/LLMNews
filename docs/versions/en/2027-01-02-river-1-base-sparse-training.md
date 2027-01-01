---
title: "River-1-Base Deep Dive: Turning 2.66T Sparse Capacity into 52.8B Active Compute"
date: 2027-01-02T07:30:00+08:00
summary: "River-1-Base separates total capacity, per-token compute, and KV state: 2.66T parameters, 52.8B active, 1,536 experts, and 234.7B Engram form an extreme sparse-systems route."
section: explainer
label: "Model Systems / MoE"
tags: [River-1-Base, MoE, Engram, MFU, Training Systems]
demo: false
sources:
  - title: "River-1-Base official technical release"
    url: "https://river.ai/river-1-base"
  - title: "River-1-Base on Hugging Face"
    url: "https://huggingface.co/riverai-org/River-1-Base"
layout: post
lang: en
version_of: /en/2027/01/02/river-1-base-sparse-training/
permalink: /en/2027/01/02/river-1-base-sparse-training/v1/
alternate: /2027/01/02/river-1-base-sparse-training/v1/
translated_on: "2027-01-02"
source_sha256: "fca8250e962139532f127e1916d41c29c9063f3ef7160849f0344a2dfbc15ea2"
---

River-1-Base matters less for the 2.66T headline than for the way it separates model capacity, per-token compute, and long-context state. The public specification lists 2.66T total parameters, 52.8B active, a native 1M context, 1,536 routed experts, and 234.7B of Engram conditional memory. River also claims 57.3% training MFU on 2,304 NVIDIA GB300 GPUs. If those figures survive independent checks, sparse-model bottlenecks move from raw arithmetic to finding, moving, reusing, and balancing experts in time.

## Three scales come apart first

River’s table separates total from active parameters: each token activates 52.8B while the model retains 2.66T of capacity. Every layer has 1,536 routed experts, top-16 routing, and 2 shared experts. The capacity-to-compute ratio is about 50.4×. Most of the capability lives in low-frequency experts rather than a smaller dense model.

That choice changes parallelism. The compute path resembles a 52.8B-active matrix workload, while storage and routing still face the full expert pool. In training, Expert Parallel all-to-all, token dispatch, load balance, and expert heat shape real MFU; in serving, weight residency, prefetch, and cross-device access shape P99. Active parameters alone leave out that movement.

## Engram splits the state again

All 62 River-1-Base layers use Latent MoE over a 4-stream DS-mHC residual path. Attention mixes local sliding-window GQA and global projected MLA in a 3:1 ratio. The official architecture diagram places 234.7B Engram conditional memory at layers 1 and 30 and lists an FP8 KV-cache footprint of 576 B per token.

The design creates three state classes: experts handle parameterized conditional compute, Engram handles large lookup-style memory, and attention manages context. Long context can avoid making every historical token equally expensive in dense attention; lookup, cache tiers, host-memory capacity, and consistency become new system variables. Engram access has a different bandwidth curve from expert heat.

## The 57.3% MFU needs an accounting breakdown

River says a four-person team completed the run in about 60 days with 2,304 NVIDIA GB300 GPUs and 15.42T tokens, reporting 57.3% MFU and 97.7% rolling 24-hour goodput. The release estimates about 1.38M GB300 GPU-hours and roughly $7.5M at its example price.

The figures are useful because they align model, cluster, data, and efficiency; the evidence still comes from River’s own record. Without a public trace, communication split, parallel configuration, and repeat run, 57.3% cannot be transferred directly to another cluster. The next questions are the MFU denominator, effective-token definition, expert load distribution, recompute, checkpoint/recovery cost, and cross-node communication share.

## The published results show a clear trade

River’s base-to-base table reports SWE-bench Verified Func at 59.91% versus 44.40% for DeepSeek-V4-Pro-Base, MATH 4-shot at 82.18% versus 71.24%, GPQA Diamond Base at 57.07% versus 51.52%, and LongBench-v2 256K at 50.50% versus 47.71%. The tests use River’s harness, and the model is a pure base model without instruction tuning or RL.

The release also states the trade: River trails the 33T-token DeepSeek-V4-Pro-Base on closed-book recall tasks such as SimpleQA and TriviaQA, while 25.5% of SwiGLU units in the first twenty layers remain dormant. The public evidence points to strength in code, math, science reasoning, and long documents rather than across-the-board general dominance.

## What changes for training systems

A model like River moves EP from spreading expert GEMMs to making the expert pool behave like a cache. Training should track four groups:

1. **Routing traffic**: token dispatch and combine bytes, cross-node share, tail rank, and capacity-factor drops.
2. **Expert heat**: per-layer and per-expert token distributions, top-1/top-k changes, hot-expert residency, and migration frequency.
3. **Engram access**: lookup hits, HBM/host-memory bandwidth, random-access tail latency, and overlap with A2A and GEMM.
4. **Effective MFU**: record padding, recompute, communication wait, checkpointing, and recovery next to effective training tokens.

For an Ascend supernode, the mapping is clear even though NVIDIA results do not transfer directly: HBM can hold hot experts and active KV, DDR or remote memory can carry cold experts and conditional memory, and EP A2A must overlap with dispatch, GEMM, and prefetch. A real GoalContract should include active FLOPs, expert-migration bytes, A2A P95, imbalance, and HBM/DDR bytes per token.

## The next evidence to demand

River-1-Base is an extreme-sparsity bet: expand capacity, then use systems work to absorb the sparse cost. 2.66T is not a complete compute budget, and 52.8B active is not a complete memory budget; experts, Engram, KV, and communication decide whether the efficiency appears under real concurrency. The useful next evidence is public parallel configuration and traces, end-to-end serving data, and an independent reproduction of the MFU and quality curves.
