---
title: "AI Daily: Qwen4 opens its first weights, XPool reorganizes KV tiers, and HyperInfraRSI compares MFU at fixed work"
date: 2026-12-05T05:30:00+08:00
summary: "Qwen4's 4-bit download is much larger than its resident weights. Two new papers turn KV capacity into output throughput and compare training MFU under a fixed recipe."
last_modified_at: "2026-12-22"
section: daily
label: "AI Daily"
tags: ["Open models","Inference","Training systems"]
demo: false
permalink: /en/2026/12/05/ai-daily-qwen4-xpool-hyperinfrarsi/
translated_on: "2026-12-22"
source_sha256: "1333a58b8444db382d18874d0f3691899476cdef4bdd2095359b85ff0de21665"
sources:
  - title: "Qwen4 model card"
    url: "https://huggingface.co/Qwen/Qwen4-35B-A3B"
  - title: "Qwen4 release record"
    url: "https://github.com/QwenLM/Qwen4"
  - title: "ggml-org quantized files"
    url: "https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF"
  - title: "llama.cpp v1.1.1 release notes"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.1"
  - title: "vLLM Qwen4 day-zero support"
    url: "https://vllm.ai/blog/2026-12-04-qwen4-35b-a3b"
  - title: "XPool paper v1"
    url: "https://arxiv.org/html/2612.05921v1"
  - title: "HyperInfraRSI paper v1"
    url: "https://arxiv.org/html/2612.05885v1"
  - title: "arXiv December 4 listing"
    url: "https://arxiv.org/list/cs.DC/recent"
  - title: "Google Cloud: GKE and Managed Lustre"
    url: "https://cloud.google.com/blog/products/containers-kubernetes/ai-training-and-kv-cache-inference-on-gke-with-managed-lustre"
  - title: "Google Cloud's July KV offload benchmark"
    url: "https://cloud.google.com/blog/topics/developers-practitioners/scaling-llm-inference-multi-node-kv-cache-offloading-with-gke-managed-lustre"
  - title: "Multiverse Computing: Ash release and measurements"
    url: "https://huggingface.co/blog/MultiverseComputingCAI/ash-a-compact-robot-model"
---

Qwen4 now has its first downloadable weights, though the A3B label only tells you the active parameter count—hardware sizing requires checking several separate memory buckets. Two systems papers from the same cycle reinforce two practical rules: convert extra KV capacity into actual output throughput, and verify both training runs are doing the same work before comparing MFU.

This issue covers the 24 hours ending December 5 at 05:30 Beijing time. Both arXiv papers were submitted on December 3 and are included from the December 4 public listing.

## 1. Qwen4 opens its first weights: A3B and resident memory are different numbers

On December 4, Qwen released Qwen4-35B-A3B under Apache 2.0 with image and video inputs and a stated 1,048,576-token context. The model card splits the weights into roughly 35B main parameters (about 3B active), 20B in n-gram embeddings, and 2B for MTP. [llama.cpp v1.1.1](https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.1) ships day-one support plus MXFP4 conversion for Amazon Ergo; full specs live on the [Qwen model card](https://huggingface.co/Qwen/Qwen4-35B-A3B).

Before sizing a box, separate file size from resident memory. [ggml-org's text Q4_K_M](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) is a 36.0 GB download with 21.9 GB listed as resident weights; the gap comes mainly from embedding tables read on demand. That 21.9 GB covers resident weights alone, so budget extra room for the context cache, runtime buffers, optional MTP (a separate 1.29 GB quantized file), and vision modules. One million tokens is the stated ceiling; actual speed on a compact machine comes down to available memory headroom and bandwidth. If you are targeting NVIDIA, AMD, or Alibaba Zhenwu PPUs via [vLLM's day-zero support](https://vllm.ai/blog/2026-12-04-qwen4-35b-a3b), check that engine's own deployment measurements rather than carrying over the GGUF numbers.

## 2. XPool keeps each main KV block in either GPU memory or host RAM

From the December 4 public listing, Tencent and HKUST's [XPool v1](https://arxiv.org/html/2612.05921v1#S7) changes how KV tiers share memory: at steady state, each main KV block lives in one tier, cutting out the duplicate copy caused by keeping full history on the host and hot blocks on the GPU. Freeing GPU slots carries a cost—some older KV blocks must be written back to the host before new ones load. To hide that transfer, HY4 overlaps the next layer's swap with the previous layer's MoE compute. For DeepSeek-V3.2, which recomputes its index each layer, XPool fuses local slot resolution with attention.

This design manages movement between GPU HBM and host DRAM. On a fixed eight-GPU setup against a same-engine GPU-only baseline across four long-input workloads, maximum active batch size reaches 2.40–3.44x and saturated output throughput climbs 42.0%–62.6%. Pushing active batch up two to three times buys a 40%–60% gain in output throughput—still a meaningful node-level win. On HY4 Code.Debug, aggregate node throughput jumps from 15,853 to 25,776 tok/s. In a separate 3P1D ablation, briefly pausing bulk prefill KV ingestion to make room for decode writeback boosts throughput by 14% over leaving that pause off. These figures report saturated throughput with the system maxed out; if you run against a strict tail-latency budget, measure user throughput at that same target separately.

## 3. HyperInfraRSI locks the training work before scoring MFU

Also in the December 4 public listing, [HyperInfraRSI v1](https://arxiv.org/html/2612.05885v1) uses HyperParallel training traces to spot bottlenecks, checks numerics and execution paths, then turns off the profiler to time full optimizer updates. On eight dies running Qwen3.5-9B at fixed 12K sequence length and global batch 16, a full step drops from 54.620 s to 9.603 s and MFU rises from 6.41% to 36.44%. That end-to-end jump reflects several stacked optimizations, so read it as the payoff of the combined set.

The sharper lesson comes from the 256-die, 763B DeepSeek V4.1 Flash run. It started at 3.50% MFU with all auxiliary prediction anchors enabled, then switched mid-way to sampling 1,024 anchors per sequence and finished at 26.36%—the two endpoints execute different amounts of work. With the new recipe locked in and both runs timed across updates 9–30, MFU moves from 22.62% to 26.36%, raising effective supervised throughput per die by 16.55%. For performance decisions, I would anchor on that matched pair; pinning down each individual optimization's share and verifying long-run convergence require separate ablations and extended training.

## 4. Google Cloud highlights shared-storage training wins, while inference savings reuse a July benchmark

On December 4, [Google Cloud](https://cloud.google.com/blog/products/containers-kubernetes/ai-training-and-kv-cache-inference-on-gke-with-managed-lustre) profiled two customers pairing GKE with Managed Lustre. Atlassian remounts the same filesystem when preempted training jobs restart, with the customer reporting recovery in about five minutes. Harmonic lets follow-on training and offline inference jobs read shared hot checkpoints directly.

Split training and inference when doing the math. Training pays for parallel saves, fast recovery, and skipping repeat data staging; inference wins when reloading a shared prefix beats recomputing prefill across nodes. The headline savings cited in the post—over 50% lower TCO and nearly 60% fewer GPU-hours—trace back to a [July benchmark](https://cloud.google.com/blog/topics/developers-practitioners/scaling-llm-inference-multi-node-kv-cache-offloading-with-gke-managed-lustre) running 48 H100s, Llama-3.3-70B, 50K-token inputs, and a 95% prefix hit rate. Those gains lean heavily on long inputs and high hit rates; for cold traffic or single-token-decode-heavy workloads, re-run the math against your own traffic mix.

## 5. Ash shrinks a robot model to roughly 1.5B parameters for an 8 GB Jetson

On December 4, [Multiverse Computing](https://huggingface.co/blog/MultiverseComputingCAI/ash-a-compact-robot-model) released two downloadable vision-language-action models: Ash-Droid (1.51B parameters) and Ash-Libero (1.46B parameters), both compressed and fine-tuned from 3.62B π0.5 variants. With TensorRT on an 8 GB Jetson Orin Nano Super, they run at about 230 ms and 221 ms per decision, respectively, whereas the original model failed to fit in the comparison setup. Commercial use follows each model's own license.

For edge robotics, fitting on the device comes before cloud throughput. When crediting accuracy gains, split out the data change: using public evaluation code on MolmoSpaces, the authors report 30.8% for Ash-Droid versus 20.5% for original π0.5 DROID, yet the uncompressed teacher already hit 29.9% once given added simulation data. Most of that 10.3-point jump belongs to the extra simulation data rather than compression. Those numbers measure simulation success as well, so real-robot safety still needs dedicated hardware testing before deployment.
