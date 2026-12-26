---
layout: post
permalink: /en/2026/11/29/moe-rl-r3-kv-route-replay/
title: "Why Can MoE Reinforcement Learning Repeat Prefill After a KV Cache Hit?"
date: 2026-11-29T05:35:00+08:00
last_modified_at: '2026-12-26'
summary: "verl added R3 to two Ascend Qwen CI paths. Following KV, expert IDs and token positions explains why disaggregated prefill and decode can repeat prompt computation on the decode side, and how to measure it."
section: explainer
label: "RL systems"
tags: [MoE, RL, R3, vLLM, verl, KV Cache, P/D Disaggregation]
demo: false
sources:
  - title: "verl #8779: Enable R3 in Ascend Qwen E2E launchers"
    url: "https://github.com/verl-project/verl/pull/8779"
  - title: "vLLM Routed Experts Return: Layout, compatibility and cache lifecycle"
    url: "https://docs.vllm.ai/en/latest/training/rollout_artifacts/routed_experts/"
  - title: "vLLM #55584: Proposed NIXL transfer of KV and expert routing records together"
    url: "https://github.com/vllm-project/vllm/issues/55584"
  - title: "vLLM #56402: Preliminary experiment omitting prefix routes already held"
    url: "https://github.com/vllm-project/vllm/issues/56402"
translated_on: '2026-12-26'
source_sha256: 33ba0a781df9c579f7dcbb50265bbe8698a5dc049f5f16f66c0574533971bf16
editorial_version: v2
---


With disaggregated prefill and decode, KV and expert routing records are two separate artifacts. Standard inference skips prefix compute as soon as it gets KV. MoE RL with R3 enabled also has to hand the learner the exact expert IDs each token position took. Under vLLM's current upstream docs, if the decode side holds remote KV without the matching route rows—and the client didn't cache those rows either—decode runs that prompt segment over again.

[verl #8779](https://github.com/verl-project/verl/pull/8779), merged on November 28, turns R3 on by default in two Ascend Qwen end-to-end CI launcher scripts and passes the Model Runner V2 config into Ray workers. The change updates two launchers and adds no P/D routing-record transfer. A prior comparison version ran end to end with the full pretrained 35B model. The 30B comparison used a randomly initialized two-layer fixture with zero rewards and gradients. The result of a separate full pretrained 30B run was not checked. This milestone puts replay into CI. It does not demonstrate useful gradients, element-wise agreement of routes or training gains. Materials were checked through 05:35 Beijing time on November 29, 2026. Upstream documentation and Ascend CI are distinct evidence.

## 1. What the learner actually needs

One token forward leaves two outputs behind. Attention writes that position's K/V into the cache for later tokens to read. The MoE router records the top-k logical expert IDs picked at each MoE layer so the learner can replay those choices. Logical IDs number experts in the model independently of where a deployment places them. Replaying IDs does not imply that training and rollout weights match or automatically resolve off-policy or numerical error. It fixes the expert choices. Weight versions and old logprobs still need separate tracking.

The [vLLM documentation](https://docs.vllm.ai/en/latest/training/rollout_artifacts/routed_experts/) gives the return shape as `[prompt_len + output_len − 1 − offset, number of MoE layers, Top-k]`. The final output token has been sampled but has not yet passed through the model as input, so it has no route row. For example, with prompt A, B, C, output X, Y and a client already holding records for A and B, this call returns route rows for C and X. Y only gets a row once a later forward consumes it. Align by position: the row that produced Y is not the routing record for Y.

## 2. How one request travels from P to the learner

![Prefill produces KV and expert IDs on separate paths. Decode reuses only the 48 Ki prefix covered by existing route records and recomputes the next 16 Ki. The returned and client-held records are aligned by position for training.]({{ '/assets/en/r3-pd-kv-route-flow.svg' | relative_url }})

[Open the diagram]({{ '/assets/en/r3-pd-kv-route-flow.svg' | relative_url }})

Suppose the prompt contains 64 Ki tokens. D has no route rows for it, while the client holds valid records for the first 48 Ki and passes that boundary in the decode request. P has already computed the full KV, but its route rows sit in the P engine's host memory. Provided cache state and block boundaries line up, D can reuse at most those 48 Ki. The remaining 16 Ki have to go through forward again to rebuild both KV and route rows. This 16 Ki is prefill work and still counts toward TTFT.

Using the documented DeepSeek-V4.1-Flash numbers (40 MoE layers × Top-6 × 2 bytes per ID), each position takes 480 B:

- Full prompt routes: 64 × 1024 × 480 = **30 MiB**.
- Missing 16 Ki suffix only: 16 × 1024 × 480 = **7.5 MiB**.

These are raw logical sizes of the return tensor, excluding output routes, serialization and network framing. They do not represent an actual P→D route transfer. The client must still join its prefix rows to the returned suffix. On a cold start where neither the client nor D holds the prefix, shipping KV from P alone cannot bypass the prompt route capture required for training.

Versions form another boundary. By default the documented behavior clears the cache when weights change. When retention is enabled explicitly, old KV and old routes stay together, each tied to the weights that originally computed that position. A cache block's token hash tracks only token identity, not weight version or route provenance. Systems allowing cross-version reuse should define eligible versions and ranges. A shared session ID cannot establish one version for an entire trajectory.

## 3. Faster speculative decoding won't necessarily speed up RL

Current upstream documentation allows R3 with conventional fixed-width speculative verification. It rejects startup on this path with adaptive verification, PP > 1 or DCP/PCP > 1. Under fixed speculative verification, the learner gets the route rows emitted by the target model forward and aligned to finally committed tokens. Discarded draft suffixes never become training trajectories. A freshly sampled replacement token cannot be counted early either. For how draft length relates to accepted length, see the [illustrated guide to speculative decoding]({{ '/en/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }}).

A longer accepted span per round may shorten only D's generation phase. Repeated prefill, route return and assembly, reward validation, and learner batch waits all stay on the critical path. The public [NIXL companion-transfer proposal](https://github.com/vllm-project/vllm/issues/55584) is not yet available for deployment. A separate [prefix-omission experiment](https://github.com/vllm-project/vllm/issues/56402) with Step 3.5 FP8 on 8 H200s reports mean request latencies of 5.695 / 6.642 / 5.793 seconds with routing disabled, full routing returned and the already-held prefix omitted. The return path itself can cost time. This experiment measures neither P/D recomputation here nor Ascend performance.

## 4. How to measure it

I would start with three matched arms on the same version, model, hardware, and prompt/output distributions: P/D with R3 off as the systems-overhead baseline; R3 on without client prefix routes; and R3 on with a usable client prefix. Sweep fixed speculative widths across the last two arms, leaving unsupported adaptive modes out of the matrix.

- **Verify correctness first.** Treat the execution that actually produced the KV as the oracle and compare logical IDs position by position. Target five edge cases—first rejection, final output token, block crossings, cache eviction, and midstream weight updates—to catch truncation, offset, and version bugs separately.
- **Account for system work.** Record prompt tokens actually forwarded on P and D for each rollout, beyond KV hit rate. Break out P→D KV bytes, returned route bytes, encoding time, and transfer time, alongside P95 TTFT and rollout completion latency.
- **Check what reaches the learner.** Hold reward rules, policy-lag limits, and hardware budget fixed, then compare valid trajectories or complete groups admitted per second, learner wait time, and total step time. The R3-off arm estimates systems overhead without establishing equivalence between training protocols.

Pick your first optimization by the biggest line item: how much prompt D recomputes, how long route return takes, or how long the learner waits for the last valid trajectory. Speculative decoding moves only one of those pieces.
