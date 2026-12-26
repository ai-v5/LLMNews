---
title: "AI Daily: Qwen4 opens its weights, XPool makes room for more requests, and HyperInfraRSI tests MFU at fixed work"
date: 2026-12-05T05:30:00+08:00
summary: "Qwen4’s 4-bit download and resident memory differ. New studies separate KV capacity from throughput and matched-work MFU from recipe changes."
section: daily
label: "AI Daily"
tags: ["Open models","Inference","Training systems"]
demo: false
permalink: /en/2026/12/05/ai-daily-qwen4-xpool-hyperinfrarsi/v1/
translated_on: "2026-12-05"
source_sha256: 4c38565e2f9b3dc6912c2adafa1e8a4252e9b629e50bf67eb7eb65a856a90830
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
layout: post
lang: en
version_of: /en/2026/12/05/ai-daily-qwen4-xpool-hyperinfrarsi/
alternate: /2026/12/05/ai-daily-qwen4-xpool-hyperinfrarsi/v1/
---

**Today’s lead:** Qwen4 has its first downloadable weights, but A3B is not a memory requirement. Two systems papers add useful checks: measure how much output throughput extra KV capacity actually buys, and only compare training MFU after checking that both runs perform the same work.

**Coverage cutoff:** December 5 at 05:30 Beijing time, covering the previous 24 hours. The two arXiv papers were submitted on December 3 and are included on the basis of the December 4 public listing.

## 1. Qwen4 releases its first weights: A3B is not the download size

**What happened (December 4):** Qwen released Qwen4-35B-A3B under Apache 2.0, with image and video input and a stated 1,048,576-token context. The model card separates about 35B main parameters (about 3B active), 20B in n-gram embeddings, and 2B for MTP. llama.cpp v1.1.1 adds support for the model and MXFP4 conversion for Amazon Ergo. See the [Qwen model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) and the [llama.cpp release notes](https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.1).

**Why it matters:** [ggml-org’s text Q4_K_M](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) is a 36.0 GB file with 21.9 GB listed as resident weight memory, primarily because the embedding table is read on demand. That is neither peak process memory nor a minimum discrete-GPU specification. Budget separately for the context cache, runtime buffers, optional MTP (a separate 1.29 GB quantized file), and vision. Supporting a million tokens is not the same as running that length at usable speed on the same small machine. [vLLM’s day-zero notes](https://vllm.ai/blog/2026-12-04-qwen4-35b-a3b) separately cover NVIDIA, AMD and Alibaba Zhenwu PPUs; do not use the GGUF memory figure as a measurement for those deployments.

## 2. XPool puts different portions of the main KV history in GPU and host memory

**What happened (December 4 public listing):** Tencent and HKUST’s [XPool v1](https://arxiv.org/html/2612.05921v1#S7) keeps each main KV entry in one tier at steady state, instead of keeping the entire history on the host and duplicating hot entries on the GPU. To make room, the GPU may have to write back an old entry before fetching a new one. With HY4, an earlier layer’s MoE computation can hide the next layer’s exchange. For DeepSeek-V3.2, which recomputes its index at every layer, local slot resolution is fused with attention.

**Why it matters:** In four long-input workloads with a fixed eight-GPU setup, the paper reports 2.40–3.44 times the maximum active batch and 42.0%–62.6% more saturated output throughput than its same-engine GPU-only baseline. For HY4 on Code.Debug, aggregate node throughput went from 15,853 to 25,776 tok/s. A separate 3P1D ablation improved throughput by 14% versus disabling a mechanism that briefly pauses bulk prefill KV ingestion to make way for decode writeback. This is GPU HBM plus host DRAM, not SSD, and saturated throughput is not throughput at a matched tail-latency target.

## 3. HyperInfraRSI fixes the training workload before comparing MFU

**What happened (December 4 public listing):** [HyperInfraRSI v1](https://arxiv.org/html/2612.05885v1) diagnoses bottlenecks using HyperParallel training traces, checks numerical behavior and the actual execution path, then times full optimizer updates without the profiler. For Qwen3.5-9B on eight dies at fixed 12K sequence length and global batch 16, a full update fell from 54.620 s to 9.603 s and MFU rose from 6.41% to 36.44%. Those endpoints include several cumulative changes, not a single kernel gain.

**Why it matters:** In the 256-die experiment with 763B DeepSeek V4.1 Flash, the initial 3.50% MFU with all auxiliary prediction anchors should not be compared directly with the final 26.36%. The recipe changed to 1,024 sampled anchors per sequence. With that recipe held fixed and both runs timed over updates 9–30, MFU went from 22.62% to 26.36% and effective supervised throughput per die rose by 16.55%. That comparison is useful for performance decisions; it is not a long-run convergence check and does not attribute the combined gain to one modification.

## 4. Google Cloud reports training cases for shared storage; the inference savings are from an earlier benchmark

**What happened (December 4 article):** [Google Cloud](https://cloud.google.com/blog/products/containers-kubernetes/ai-training-and-kv-cache-inference-on-gke-with-managed-lustre) describes how Atlassian uses GKE and Managed Lustre to remount the same filesystem after a training job is preempted. The customer reports restores in about five minutes. The article also describes Harmonic using shared hot checkpoints for subsequent training or offline inference.

**Why it matters:** Training and inference need different comparisons. Training benefits from parallel checkpointing, recovery and avoiding repeat staging; inference benefits when reloading a shared prefix is faster than running prefill again. The reported savings of more than 50% TCO and nearly 60% fewer GPU-hours come from a [July benchmark](https://cloud.google.com/blog/topics/developers-practitioners/scaling-llm-inference-multi-node-kv-cache-offloading-with-gke-managed-lustre) with 48 H100s, Llama-3.3-70B, 50K-token input and a 95% prefix hit rate. They are not new measurements and do not carry over to cold traffic or single-token decode.

## 5. Ash shrinks a robot model to about 1.5B parameters and fits an 8 GB Jetson

**What happened (December 4):** [Multiverse Computing](https://huggingface.co/blog/MultiverseComputingCAI/ash-a-compact-robot-model) released two downloadable vision-language-action models. Ash-Droid and Ash-Libero have 1.51B and 1.46B parameters, respectively, after compression and fine-tuning of 3.62B π0.5 variants. The team reports about 230 and 221 ms per decision, respectively, with TensorRT on an 8 GB Jetson Orin Nano Super; the original did not fit in its comparison setup. Commercial use is subject to the respective model licenses.

**Why it matters:** Fitting on the robot comes before cloud throughput. On MolmoSpaces, using public evaluation code, the authors report 30.8% for Ash-Droid and 20.5% for original π0.5 DROID. But the uncompressed teacher trained on added simulation data already reached 29.9%. The 10.3-point improvement cannot all be credited to compression, and simulation success does not establish real-robot safety.
