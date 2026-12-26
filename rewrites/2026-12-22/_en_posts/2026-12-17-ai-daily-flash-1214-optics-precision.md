---
date: 2026-12-17T05:33:33+08:00
title: "AI Daily: Flash-1214 deployment recipes, AWS optical-interconnect lasers and an MI355X accuracy issue"
summary: "Five updates: how to deploy Flash-1214, what light source AWS is buying from ST, and which settings low-precision inference needs to get the right answers."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "8a37e2d3ab0cd69021c83ce74341b7979fee7a25e2fc5b224ec31f7af15e3aea"
---

This issue covers the 24 hours before 05:33 Beijing time on December 17, 2026. Earlier comparison data is cited as background.

## 1. SGLang adds Flash-1214 recipes for A3 and A5, and independent scores are out

At 21:12 Beijing time on December 16, SGLang merged two single-node Balanced launch recipes. A3 uses a pre-processed ModelSlim W4A8 checkpoint at TP16; A5 uses the official 1214 checkpoint directly at TP8. The contributor ran GPQA Diamond on an older SGLang commit, `933ebc8e5a1a`, with CANN 9.2.0 B067: A3 got 182/198 right and 950DT got 181/198.

The merge touches only documentation and tests. Those scores come from the older base; the NPU runs were not repeated on the newer PR base, and 950PR was not tested on its own. The A3 performance sample had a 70.3% prompt cache hit rate, so it reflects a warm-cache workload. Cold requests need their own measurement.

**Why it matters:** When [our earlier 1214 article]({{ '/en/2026/12/14/deepseek-v4-1-flash-1214-capability/' | relative_url }}) went out, there were no third-party scores yet. Artificial Analysis has now filled that gap; its changelog dates the update December 15, with no time of day. Under its v5.0.2 Max setting, 1017 → 1214 moves as follows:

- Overall index: **32 → 41**
- Terminal-Bench 4.1: **32.3% → 53.0%**
- Terminal-Bench Science 0.1: **12.9% → 30.5%**
- HLE-Diamond: **25.3% → 33.1%**
- FrontierCode-AA 2.0: **28.2% → 28.4%**, essentially flat

Terminal tasks gain the most; the coding benchmark barely moves. These are independent evaluation scores, separate from the A3/A5 deployment tests above, and they compare scores, not results normalized to equal time or spend. My advice: try the new checkpoint on your own terminal tasks first. Give it the same tools, time limits and billing budget as 1017, and compare verified pass rates and completion-time tails.

## 2. ST expands its data-center laser deal with AWS

At 14:15 Beijing time on December 16, STMicroelectronics (ST) said in its distributed announcement that it had signed a second multi-year, multi-billion-dollar commercial agreement with AWS to supply indium phosphide (InP) continuous-wave lasers for cloud data-center optical interconnect. The same day, ST unveiled its Lumiere optical interconnect platform and announced it had acquired laser capabilities from Almae.

**Why it matters:** Optical source design and volume manufacturing are now part of a hyperscaler procurement contract. The announcement stays at the contract level: it gives no port speeds, unit costs, delivery volumes or the training-network topology the lasers will go into. Per-rack power, cluster bandwidth and optical reach can't be worked out from it yet.

## 3. DeepSeek-V4 Pro on MI355X: a smaller prefill chunk brings both accuracy gates back

At 18:10 Beijing time on December 16, SGLang changed two DeepSeek-V4 Pro FP8 2P1D, EP16 recipes: the prefill chunk dropped from 131,072 to 32,768, with MoRI dispatch capacity adjusted to match. The contributor compared runs on the same base commit and the same container image, using all 1,319 GSM8K 8-shot questions:

- Without MTP: **40.7% → 95.8%**
- With MTP: **16.6% → 95.5%**

Both are back above the 91% gate. In a separate operator test with 16,384 valid rows fixed, padding to 131,072 rows produced 1,820 valid rows of all-zero output.

**Why it matters:** For some long prefills, software chunking and intermediate tensor size now affect the answer itself, not just throughput. What got merged is a recipe-level workaround; the root cause is still unknown. The matched baseline stopped at the accuracy gate, so there is no same-image performance data and the throughput cost of this change can't be quantified yet. Subtracting historical runs from a different image wouldn't give a reliable number either.

## 4. Ergo expert-output fusion: 8.40× faster kernel, up to about 7% more serving throughput

At 17:31 Beijing time on December 16, SGLang merged an Amazon Ergo path for gfx950 (MI355X) that fuses each expert's output RMSNorm with the weighted sum into one kernel, saving a round trip that writes intermediate values to memory and reads them back.

Two levels of data:

- Kernel: a single-GPU replay of synthetic expert tensors at 8,192 tokens cut median time from **562.16 µs to 66.95 µs**.
- Serving: 8×MI355X, random prompts, 8,192 input and 1,024 output tokens, concurrency 32. Output throughput rose **+4.05%** without DSpark and **+7.04%** with it; median time to first token fell **−7.82%** and **−8.07%**, respectively.

**Why it matters:** The paired results put the local memory-traffic gain and the end-to-end gain side by side: a kernel that is more than 8× faster turns into a few percent at the system level. The test also used repetitive prompts, which gave DSpark about nine accepted tokens on average. For real agent traffic, measure both the acceptance length and the throughput gain on your own workload.

## 5. Megatron-Bridge fills in export metadata for quantized MLA KV

At 18:42 Beijing time on December 16, Megatron-LM merged a ModelOpt export change that attaches MLA K/V cache scales to the corresponding projection and picks one of two names depending on what the downstream loader expects. On two SM89 GPUs, the contributor passed all 20 export parity cases, covering small configurations of GLM-5, GLM-5.3-Flash and DeepSeek-V4. Separate tests covered scale export for a small Kimi K3 model at TP1 and TP2.

**Why it matters:** A checkpoint that writes out cleanly may still not have its scales picked up by the inference server. Before going live, check the loader logs and the scales actually in effect, then verify outputs on fixed inputs. MLA latent-cache mapping for vLLM fake-quant is still unsupported. These tests cover export correctness; full-size model accuracy and speed in serving still need separate validation.
