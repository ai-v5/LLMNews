---
title: "River-1-Base’s Core Bet: 2.66T Capacity Driven by 52.8B Active"
date: 2027-01-02T07:30:00+08:00
summary: "River-1-Base splits capacity, per-token compute, and long-context state; the real systems test is expert residency, Engram access, routing traffic, and balance."
section: explainer
label: "Model Systems / MoE"
tags: [River-1-Base, MoE, Engram, MFU, Training Systems]
demo: false
sources:
  - title: "River-1-Base official technical release"
    url: "https://river.ai/river-1-base"
  - title: "River-1-Base on Hugging Face"
    url: "https://huggingface.co/riverai-org/River-1-Base"
editorial_version: v2
permalink: /en/2027/01/02/river-1-base-sparse-training/
translated_on: "2027-01-02"
source_sha256: "5d37f0553b610acb997b1b113d274be37dcc3ac2e4c907b104582d2d0c683ab3"
---

River-1-Base separates three scales: **2.66T** total parameters, **52.8B** active per token, and a 1M context. Add 1,536 routed experts and 234.7B of Engram conditional memory, and the hard problem moves from matrix size to finding, moving, caching, and balancing experts.

## 2.66T capacity runs on 52.8B active compute

River’s specification has 1,536 routed experts per layer, top-16 selection, and 2 shared experts. The total 2.66T-to-active ratio is about 50.4×. The compute path looks like a 52.8B-active workload; storage and routing still carry the full expert pool.

Training must therefore count Expert Parallel all-to-all, token dispatch, balance, and expert heat in MFU. Serving must watch residency, prefetch, cross-device access, and P99. FLOPs estimated from active parameters miss the movement that sets real throughput.

## Engram, hybrid attention, and KV own different state

The model has 62 Latent MoE layers with a 4-stream DS-mHC residual path, and a 3:1 mix of local sliding-window GQA and global projected MLA. The architecture diagram places 234.7B Engram memory at layers 1 and 30 and gives an FP8 KV-cache size of **576 B/token**.

River is therefore managing three states: experts perform conditional compute, Engram supplies large lookup memory, and attention maintains context. Long context can avoid making every history token equally expensive, while lookup, cache tiers, host memory, and consistency become first-class variables. Engram’s random access has a different bandwidth curve from expert heat.

## 57.3% MFU needs a deeper ledger

River says a four-person team trained the model in about 60 days on 2,304 NVIDIA GB300 GPUs and 15.42T tokens; the training record again points to 2,304 NVIDIA GB300 GPUs, reporting 57.3% MFU and 97.7% rolling 24-hour goodput. The release estimates about 1.38M GB300 GPU-hours and an example cost near $7.5M.

That alignment of model, cluster, data, and efficiency is valuable; the record is still River’s own. A public trace, communication breakdown, parallel configuration, and repeat run are needed before transferring 57.3% to another cluster. The same 57.3% figure still needs the MFU denominator, effective tokens, expert load, recompute, checkpoint/recovery, and cross-node traffic.

## Read quality and limits together

River-1-Base reports, in its base-to-base table, SWE-bench Verified Func **59.91%** versus **44.40%** for DeepSeek-V4-Pro-Base, MATH 4-shot **82.18%** versus **71.24%**, GPQA Diamond Base **57.07%** versus **51.52%**, and LongBench-v2 256K **50.50%** versus **47.71%**. The comparison uses River’s harness, and the model is still a pure base model without instruction tuning or RL.

The release gives two limits: it trails the 33T-token DeepSeek-V4-Pro-Base on closed-book recall such as SimpleQA and TriviaQA, and **25.5%** of SwiGLU units in the first twenty layers remain dormant. The evidence supports strength in code, math, science reasoning, and long documents; it does not support universal capability leadership.

## The expert pool becomes a cache problem

For this class of model, EP must spread more than expert GEMMs. Training and serving should put four data groups on one sheet:

1. **Routing traffic**: token dispatch/combine bytes, cross-node share, tail rank, and capacity-factor drops.
2. **Expert heat**: per-layer and per-expert token distributions, top-1/top-k volatility, hot-expert residency, and migration frequency.
3. **Engram access**: lookup hits, HBM/host-memory bandwidth, random-access tail latency, and overlap with A2A and GEMM.
4. **Effective MFU**: padding, recompute, communication wait, checkpointing, and recovery recorded separately.

On an Ascend supernode, HBM can hold hot experts and active KV, while DDR or remote memory carries cold experts and conditional memory; EP A2A should overlap with dispatch, GEMM, and prefetch. The acceptance contract should include active FLOPs, expert-migration bytes, A2A P95, imbalance, and HBM/DDR bytes per token.

## The decisive follow-up

River-1-Base bets on extreme sparsity to expand capacity, then asks systems engineering to absorb the cost. 2.66T is not a full compute budget, and 52.8B active is not a full memory budget. Experts, Engram, KV, and communication determine real-concurrency efficiency. Public parallel settings and traces, end-to-end serving data, and an independent MFU/quality reproduction are the evidence to watch next.
