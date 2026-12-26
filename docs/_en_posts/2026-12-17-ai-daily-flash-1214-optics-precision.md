---
date: 2026-12-17T05:33:33+08:00
title: "AI Daily: Flash-1214 deployment recipes, AWS optical supply and MI355X accuracy"
summary: "Five updates on deploying Flash-1214, sourcing optical links and validating quantized inference."
section: "daily"
label: "AI News"
tags: ["Inference","Interconnect","Quantization"]
demo: false
sources:
  - title: "SGLang Flash-1214 A3/A5 launch recipes"
    url: "https://github.com/sgl-project/sglang/pull/58774"
  - title: "Artificial Analysis changelog"
    url: "https://artificialanalysis.ai/changelog"
  - title: "Artificial Analysis 1017 results"
    url: "https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017"
  - title: "Artificial Analysis 1214 results"
    url: "https://artificialanalysis.ai/models/deepseek-v4-1-flash"
  - title: "ST's distributed AWS announcement"
    url: "https://www.globenewswire.com/fr/news-release/2026/12/16/3422337/0/en/stmicroelectronics-further-expands-strategic-engagement-with-amazon-web-services-to-supply-lasers-at-scale-for-cloud-optical-interconnect-deployment-in-ai-data-centers.html"
  - title: "ST Lumiere platform announcement"
    url: "https://newsroom.st.com/media-center/press-item.html/stmicroelectronics-acquires-laser-capabilities-from-almae-and-unveils-st-lumiere-2026-c3430.html"
  - title: "SGLang MI355X accuracy comparison"
    url: "https://github.com/sgl-project/sglang/pull/58733"
  - title: "SGLang Ergo fusion benchmark"
    url: "https://github.com/sgl-project/sglang/pull/58696"
  - title: "Megatron-Bridge MLA export"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10580"
permalink: /en/2026/12/17/ai-daily-flash-1214-optics-precision/
translated_on: '2026-12-26'
source_sha256: a771e011b7f71a22483f4164a25b66fd667e494cdf10406371d91f1f593701cb
editorial_version: v2
last_modified_at: '2026-12-26'
---


Cutoff: December 17, 2026 at 05:33 Beijing time. The roundup covers the previous 24 hours; earlier results are labeled as context.

## 1. SGLang adds Flash-1214 recipes for A3 and A5, and independent scores are out

At 21:12 Beijing time on December 16, SGLang merged two single-node Balanced launch recipes: A3 uses a prepared ModelSlim W4A8 checkpoint (TP16), while A5 uses the official 1214 checkpoint (TP8). The contributor ran GPQA Diamond on an older SGLang commit, `933ebc8e5a1a`, with CANN 9.2.0 B067: A3 got 182/198 right and 950DT got 181/198. The merge changes only documentation and tests. It does not rerun the hardware tests on the newer PR base or independently validate 950PR. The A3 performance sample had a 70.3% prompt cache hit rate, so it is not a cold-request estimate.

**Why it matters:** [Our earlier 1214 article]({{ '/en/2026/12/14/deepseek-v4-1-flash-1214-capability/' | relative_url }}) did not yet have independent scores. For context, Artificial Analysis lists the evaluation on December 15 without a time of day. Its v5.0.2 Max results put 1017 → 1214 at **32 → 41** on the index, **32.3% → 53.0%** on Terminal-Bench 4.1, **12.9% → 30.5%** on Terminal-Bench Science 0.1, **25.3% → 33.1%** on HLE-Diamond, and **28.2% → 28.4%** on FrontierCode-AA 2.0. These independent scores are separate from the A3/A5 deployment tests and do not compare equal time or spend. Trial the newer checkpoint on your own terminal tasks with fixed tools, time limits and billing budgets. Compare verified success and completion-time tails.

## 2. ST expands its data-center laser deal with AWS

At 14:15 Beijing time on December 16, STMicroelectronics (ST) said in its distributed announcement that it had signed a second multi-year, multi-billion-dollar commercial agreement with AWS to supply indium phosphide (InP) continuous-wave lasers for cloud data-center optical interconnect. The same day, ST unveiled its Lumiere optical interconnect platform and announced it had acquired laser capabilities from Almae.

**Why it matters:** Optical source design and volume manufacturing are now part of a hyperscaler procurement contract. It does not give port speeds, unit costs, delivery volumes or a training-network topology. It cannot establish per-rack power, cluster bandwidth or the extent of optical deployment.

## 3. DeepSeek-V4 Pro on MI355X: a smaller prefill chunk brings both accuracy gates back

At 18:10 Beijing time on December 16, SGLang changed two DeepSeek-V4 Pro FP8 2P1D, EP16 recipes: the prefill chunk dropped from 131,072 to 32,768, with MoRI dispatch capacity adjusted to match. The contributor compared runs with the same base commit and container image. On all 1,319 GSM8K 8-shot questions, scores improved from **40.7% to 95.8%** without MTP and from **16.6% to 95.5%** with it, clearing the 91% gate in both cases. In a separate operator test with 16,384 valid rows, padding to 131,072 rows yielded 1,820 all-zero valid outputs.

**Why it matters:** Prefill chunking and intermediate size can affect correctness, not just throughput. The merged recipe is a workaround; the underlying cause is not established. The matched baseline stopped at the accuracy gate, so an older result from a different image cannot quantify the throughput cost of this change.

## 4. Ergo expert-output fusion: 8.40× faster kernel, up to about 7% more serving throughput

At 17:31 Beijing time on December 16, SGLang merged a gfx950 (MI355X) path for Amazon Ergo that fuses per-expert RMSNorm with the weighted sum, avoiding a write and read of intermediate data. In a single-GPU replay with synthetic expert tensors, median operator time at 8,192 tokens fell from **562.16 to 66.95 µs**. In the contributor's 8×MI355X comparison with random prompts at 8,192 input and 1,024 output tokens, concurrency 32 output throughput rose **4.05%** without DSpark and **7.04%** with it. Median time to first token fell **7.82% / 8.07%**, respectively.

**Why it matters:** The paired results show how a local memory-traffic improvement translates into a smaller end-to-end gain. The test also used repetitive prompts, which gave DSpark about nine accepted tokens on average. Neither that number nor the throughput gain should be assumed for real agent traffic.

## 5. Megatron-Bridge fills in export metadata for quantized MLA KV

At 18:42 Beijing time on December 16, Megatron-LM merged a ModelOpt export change that attaches MLA K/V cache scales to the corresponding projection and picks one of two names depending on what the downstream loader expects. On two SM89 GPUs, the contributor passed all 20 export parity cases, covering small configurations of GLM-5, GLM-5.3-Flash and DeepSeek-V4. Separate tests covered scale export for a small Kimi K3 model at TP1 and TP2.

**Why it matters:** Writing a checkpoint successfully does not prove the server used its intended scales. Check loader logs and effective scales, then verify outputs on fixed inputs. MLA latent-cache mapping for vLLM fake-quant is still unsupported. These tests do not establish full-model serving accuracy or performance.
