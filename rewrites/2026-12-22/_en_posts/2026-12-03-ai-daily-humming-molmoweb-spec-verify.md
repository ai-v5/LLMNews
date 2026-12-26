---
title: "AI Daily: vLLM speeds up batch-invariant low-bit decode; Ai2 opens MolmoWeb 2"
date: 2026-12-03T05:39:00+08:00
summary: "vLLM avoids unpacking packed low-bit weights on every forward pass, Ai2 trains a visual browser agent on live websites, plus speculative sampling fixes, MI355X verification fusion, and verl’s move to Transformers v5."
last_modified_at: "2026-12-22"
section: daily
label: "AI systems daily"
tags: [vLLM, Humming, Ai2, MolmoWeb, SGLang, verl]
demo: false
permalink: /en/2026/12/03/ai-daily-humming-molmoweb-spec-verify/
translated_on: "2026-12-22"
source_sha256: "801d9d01cd5d0cfeec0afad9b8c44b4b84d9246081646f89595989c21ac317ce"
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
---

PR merge times below are in Beijing time; the Ai2 item uses its official announcement date.

## 1. vLLM #69020: Humming for batch-invariant low-bit linear layers

With batch invariance enabled, vLLM can now use Humming to multiply directly from packed WNA16 weights, skipping the full unpack on every forward pass. The patch merged on December 3 at 05:11 ([vLLM #69020](https://github.com/vllm-project/vllm/pull/69020)).

Running Qwen3-8B W4A16 on a single H100 (random inputs, prefix caching disabled, single run per case), the contributor reported:

- Concurrency 1, 2 input / 512 output tokens: output throughput rose from 43.33 to 145.35 tok/s (3.35×)
- Concurrency 32, mixed workload: output throughput rose from 1,329.82 to 3,241.41 tok/s
- Prefill-heavy workload: total token throughput rose by about 13%

Low-concurrency decode reads weights over and over, making full-tensor unpacking especially expensive, which explains why concurrency 1 sees the biggest jump. On prefill-heavy runs, the gain narrows to about 13%. The contributor checked batch invariance on the tested path and saw matching GSM8K scores. This fast path applies only to supported WNA16 linear layers with batch invariance turned on; with the mode off, both versions pick Machete.

## 2. Ai2 opens MolmoWeb 2: training a visual browser agent on live sites

On December 2, Ai2 released the weights, training data, and code for MolmoWeb 2 ([blog post](https://allenai.org/blog/molmoweb2) · [technical report](https://allenai.org/papers/molmoweb2)). After asynchronous RL on live websites, the 27B model improved from 64.8% to 75.3% task success on Online-Mind2Web, and from 37.8% to 46.0% full completion on the longer Odysseys tasks.

The roughly 3× speedup cited in the paper applies to a single RL training step (versus the authors’ slower setup), driven by asynchronous training and a single-call judge design. In live-site RL, page loads, tool waits, and judge latency all add directly to step time, which is what that setup targets. When comparing progress across models like this, fix the judge, browser configuration, and task timestamp so shifting live pages do not skew the comparison.

## 3. vLLM fixes a speculative decoding bias: a smaller draft vocabulary cannot clip the target

On December 3 at 02:28, vLLM merged #61152 to fix a distribution bug in rejection sampling for V2 probabilistic drafters ([vLLM #61152](https://github.com/vllm-project/vllm/pull/61152)). The old path clamped the target distribution to the draft vocabulary width, so tokens present only in the target vocabulary could never be sampled. Verification and resampling now keep the full target vocabulary. Tokens missing from the draft vocabulary are treated as zero probability in the draft distribution without physically padding the draft tensor.

Tracking acceptance length and throughput alone makes this kind of sampling bug easy to miss. In a controlled EAGLE test built to verify the distribution, a target-only token had an intended probability of 0.20; it was observed at 0 before the fix and at roughly 0.2009 after.

## 4. SGLang groups verification rows sharing a page table on MI355X

On December 2 at 19:31, SGLang merged #51127 to optimize GLM-5.3-Flash MTP verification ([SGLang #51127](https://github.com/sgl-project/sglang/pull/51127)). Because six candidate positions from the same request share an index-cache page table, the new path submits those query rows to AITER together. It also updates the relevant top-k path and fuses part of the RMSNorm and FP8 quantization work.

On MI355X with TP4 and AgentX at concurrency 32, holding acceptance length fixed, p90 interactivity improved by 6.9% and per-GPU throughput rose by 3.1%. Because acceptance length stayed fixed, the gains come from lower per-round verification cost across the three changes combined. Those numbers reflect the combined effect on eligible MI355X paths; rows or page tables that miss those conditions still fall back to row-by-row execution.

## 5. verl drops legacy model patches; check configs before moving to Transformers v5

On December 2 at 21:28, verl merged #8968 to replace several legacy forward patches with native Transformers v5 support, while sharing FSDP2-aware fused output-head logic between Hugging Face and VeOmni ([verl #8968](https://github.com/verl-project/verl/pull/8968)). The old `torch` fused backend, `TiledMLP`, and `PrefixGrouper` configs were removed. The Hugging Face fused forward is now bound to individual model instances, isolating other instances in the same process.

When actor and reference run in the same process, instance boundaries and the timing of output-head unsharding and resharding directly affect correctness. Audit old configs before upgrading, and re-run checks for log-probs, memory footprint, and gradient consistency under your own parallel layout. End-to-end speedups and Ascend regression results fall outside the PR’s tests, so verify those in your own environment when upgrading.
