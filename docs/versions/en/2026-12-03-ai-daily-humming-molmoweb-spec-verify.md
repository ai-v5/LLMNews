---
title: "AI Daily: vLLM’s low-bit decode speeds up in batch-invariant mode; Ai2 opens MolmoWeb 2"
date: 2026-12-03T05:39:00+08:00
summary: "vLLM avoids unpacking packed weights on every forward, Ai2 trains a visual browser agent on live sites, and two speculative verification changes address different bottlenecks."
section: daily
label: "AI systems daily"
tags: [vLLM, Humming, Ai2, MolmoWeb, SGLang, verl]
demo: false
permalink: /en/2026/12/03/ai-daily-humming-molmoweb-spec-verify/v1/
translated_on: "2026-12-03"
source_sha256: ef7606908e944a4e5299722aa0281e93435ac98875fe56ce39833e627dad526d
sources:
  - title: "vLLM #69020: Humming for batch-invariant low-bit linear layers"
    url: "https://github.com/vllm-project/vllm/pull/69020"
  - title: "Ai2 releases MolmoWeb 2, a visual browser agent trained on live sites"
    url: "https://allenai.org/blog/molmoweb2"
  - title: "vLLM fixes speculative sampling when the draft vocabulary is smaller"
    url: "https://github.com/vllm-project/vllm/pull/61152"
  - title: "SGLang groups verification rows that share a page table on MI355X"
    url: "https://github.com/sgl-project/sglang/pull/51127"
  - title: "verl removes legacy model patches; check configurations before moving to Transformers v5"
    url: "https://github.com/verl-project/verl/pull/8968"
  - title: "Ai2 MolmoWeb 2 technical report"
    url: "https://allenai.org/papers/molmoweb2"
layout: post
lang: en
version_of: /en/2026/12/03/ai-daily-humming-molmoweb-spec-verify/
alternate: /2026/12/03/ai-daily-humming-molmoweb-spec-verify/v1/
---

**Information cutoff: December 3, 2026, 05:39 Beijing time.** Code merge times are shown in Beijing time; Ai2’s date is from its announcement.

## 1. vLLM #69020: Humming for batch-invariant low-bit linear layers

**What happened.** vLLM merged #69020 at 05:11 Beijing time on December 3. With batch invariance enabled, supported WNA16 linear layers can now use Humming to multiply from packed weights rather than unpacking the full weight tensor on each forward pass. The contributor tested Qwen3-8B W4A16 on one H100 with random inputs and prefix caching disabled. At concurrency one, with two input and 512 output tokens, output throughput rose from 43.33 to 145.35 tok/s (3.35×). A mixed workload at concurrency 32 rose from 1,329.82 to 3,241.41 output tok/s. The prefill-heavy case gained about 13% in total token throughput. Each figure comes from a single run.

**Why it matters.** Low-concurrency decode repeatedly reads weights, making full-tensor unpacking particularly costly. The contributor checked batch invariance on the tested path and reported identical GSM8K scores. With the mode off, both versions select Machete. Do not expect the same 3.35× or transfer it to other quantization paths. [Primary source](https://github.com/vllm-project/vllm/pull/69020)

## 2. Ai2 releases MolmoWeb 2, a visual browser agent trained on live sites

**What happened.** On December 2, Ai2 released MolmoWeb 2 weights, training data, and code. After asynchronous RL on live sites, the authors reported that the 27B model improved from 64.8% to 75.3% task success on Online-Mind2Web and from 37.8% to 46.0% perfect completion on longer Odysseys tasks. The paper’s roughly 3× figure is a training-step speedup against its slower setup, attributed to asynchronous training and a single-call judge design. It is not the agent’s response speed.

**Why it matters.** Page loads, tool waits, and judge latency all contribute to RL step time. Compare model gains using the same judge, browser settings, and task date. Live sites change, so scores from different windows should not be treated as a direct capability delta. [Primary source](https://allenai.org/blog/molmoweb2) · [Technical report](https://allenai.org/papers/molmoweb2)

## 3. vLLM fixes speculative sampling when the draft vocabulary is smaller

**What happened.** vLLM merged #61152 at 02:28 Beijing time on December 3. It fixes rejection sampling for V2 probabilistic drafters. The previous path limited target probability to the draft vocabulary width, so a token present only in the target vocabulary could never be emitted. Verification and resampling now keep the full target vocabulary and treat missing draft entries as zero probability in the draft distribution, without physically padding its tensor.

**Why it matters.** Acceptance length and throughput may miss a distribution error. In the contributor’s controlled EAGLE test, a target-only token had an intended probability of 0.20. It appeared with frequency zero before the fix and about 0.2009 after. This validates a constructed distribution; it is not a measured quality gain on a deployed model. [Primary source](https://github.com/vllm-project/vllm/pull/61152)

## 4. SGLang groups verification rows that share a page table on MI355X

**What happened.** SGLang merged #51127 at 19:31 Beijing time on December 2. During GLM-5.3-Flash MTP verification, six candidate positions from one request share an index-cache page table. The new path passes these query rows to AITER as a group. The patch also changes the relevant top-k path and fuses some RMSNorm and FP8 quantization operations. On MI355X with TP4 and AgentX concurrency 32, the contributor reported 6.9% higher p90 interactivity and 3.1% more throughput per GPU at fixed acceptance length.

**Why it matters.** Together the three changes lower the cost of a verification round; they do not make drafts more likely to pass. The result cannot be attributed to any single sub-change. Ineligible rows or page tables fall back to one query per row, so the same gain does not apply to all models. [Primary source](https://github.com/sgl-project/sglang/pull/51127)

## 5. verl removes legacy model patches; check configurations before moving to Transformers v5

**What happened.** verl merged #8968 at 21:28 Beijing time on December 2. Native Transformers v5 support replaces several legacy forward patches, while Hugging Face and VeOmni now share fused output-head logic that accounts for the FSDP2 sharding lifecycle. The old `torch` fused backend and TiledMLP and PrefixGrouper configurations were removed. The Hugging Face fused forward is bound to individual model instances rather than affecting other instances in the same process.

**Why it matters.** When the actor and reference run in one process, instance boundaries and the timing of output-head unsharding and resharding matter for correctness. Check old configurations before upgrading, then retest log-probabilities, memory, and gradients under your own parallel layout. The PR tests do not establish an end-to-end speedup or an Ascend regression outcome. [Primary source](https://github.com/verl-project/verl/pull/8968)
