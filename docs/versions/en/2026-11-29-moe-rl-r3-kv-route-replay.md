---
layout: post
permalink: /en/2026/11/29/moe-rl-r3-kv-route-replay/v1/
title: "Why Can MoE Reinforcement Learning Repeat Prefill After a KV Cache Hit?"
date: 2026-11-29T05:35:00+08:00
last_modified_at: "2026-11-29"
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
translated_on: "2026-12-03"
source_sha256: b900cb46fa033a9c51250aad2ad180472ad93e2d9dfff8a255107a4587d97e91
lang: en
version_of: /en/2026/11/29/moe-rl-r3-kv-route-replay/
alternate: /2026/11/29/moe-rl-r3-kv-route-replay/v1/
---

**With disaggregated prefill and decode, KV and expert routing records are separate data.** Ordinary inference can skip prefix computation when it reuses KV. MoE reinforcement learning with R3 enabled also has to give the learner the expert IDs actually used at those positions. According to vLLM's current upstream documentation, if the decode side receives remote KV without the corresponding route rows and the client does not retain those rows either, the decode side recomputes that prompt segment.

On November 28, [verl #8779](https://github.com/verl-project/verl/pull/8779) merged, enabling R3 by default in two Ascend Qwen end-to-end CI launcher scripts and passing the Model Runner V2 configuration to Ray workers. The change updates two launchers and adds no P/D routing-record transfer. A prior comparison version ran end to end with the full pretrained 35B model. The 30B comparison used a randomly initialized two-layer fixture with zero rewards and gradients. The result of a separate full pretrained 30B run was not checked. This milestone puts replay into CI. It does not demonstrate useful gradients, element-wise agreement of routes or training gains. Materials were checked through 05:35 Beijing time on November 29, 2026. Upstream documentation and Ascend CI are distinct evidence.

## 1. What exactly does the learner need?

One token forward leaves two things. Attention writes K/V for the position to cache for future tokens. The MoE router records the top-k **logical expert IDs** actually chosen at each MoE layer for that position, allowing the learner to replay those choices. Logical IDs number experts in the model independently of where a deployment places them. Replaying IDs does not imply that training and rollout weights match or automatically resolve off-policy or numerical error. It fixes the expert choices. Weight versions and old logprobs still need separate tracking.

The [vLLM documentation](https://docs.vllm.ai/en/latest/training/rollout_artifacts/routed_experts/) gives the return shape as `[prompt_len + output_len − 1 − offset, number of MoE layers, Top-k]`. The final output token has been sampled but has not yet passed through the model as input, so it has no route row. For example, with prompt A, B, C, output X, Y and a client already holding records for A and B, this call returns route rows for C and X. Y gets a row only when a later forward consumes it. Align by position: the row that produced Y is not the routing record for Y.

## 2. Following one request from prefill to the learner

![Prefill produces KV and expert IDs on separate paths. Decode reuses only the 48 Ki prefix covered by existing route records and recomputes the next 16 Ki. The returned and client-held records are aligned by position for training.]({{ '/assets/en/r3-pd-kv-route-flow.svg' | relative_url }})

[Open the diagram]({{ '/assets/en/r3-pd-kv-route-flow.svg' | relative_url }})

Suppose the prompt contains 64 Ki tokens. D has no route rows for it, but the client holds valid records for the first 48 Ki and passes this boundary in the decode request. P has computed the full KV, yet the route rows reside in the P engine's host memory. Subject to cache availability and block boundaries, D can reuse up to 48 Ki. It still runs forward on the remaining 16 Ki prompt tokens, regenerating both KV and route rows. This 16 Ki is prefill work and still counts toward TTFT.

Under the documented DeepSeek-V4.1-Flash accounting, 40 MoE layers × Top-6 × 2 bytes per ID gives 480 B per position. Therefore:

- All prompt routes: 64 × 1024 × 480 = **30 MiB**.
- Returning only the missing 16 Ki prompt routes: 16 × 1024 × 480 = **7.5 MiB**.

These are raw logical sizes of the return tensor, excluding output routes, serialization and network framing. They do not represent an actual P→D route transfer. The client must still join its prefix rows to the returned suffix. On a cold start with no client prefix and no matching D-side rows, transferring KV alone from P cannot skip capture of prompt routing records required for training.

Versions form another boundary. By default the documented behavior clears the cache when weights change. With explicit retention, old KV and old routes can remain together and reflect the weights used when each position was originally computed. A cache block's token hash cannot substitute for its weight version or route provenance. Systems allowing cross-version reuse should define eligible versions and ranges. A shared session ID cannot establish one version for an entire trajectory.

## 3. Why faster speculative decoding might not accelerate RL

Current upstream documentation allows R3 with conventional fixed-width speculative verification. It rejects startup on this path with adaptive verification, PP > 1 or DCP/PCP > 1. For fixed verification, the learner needs **route rows produced by the target model forward and aligned with finally committed tokens**. Discarded draft suffixes never become training trajectories. A freshly sampled replacement token cannot be counted early either. For draft length versus accepted length, see the [illustrated guide to speculative decoding]({{ '/en/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }}).

A longer accepted span per round may shorten only D's generation phase. Repeated prefill, route return and assembly, reward validation and learner batch waits remain. The public [NIXL companion-transfer proposal](https://github.com/vllm-project/vllm/issues/55584) is not yet available for deployment. A separate [prefix-omission experiment](https://github.com/vllm-project/vllm/issues/56402) with Step 3.5 FP8 on 8 H200s reports mean request latencies of 5.695 / 6.642 / 5.793 seconds with routing disabled, full routing returned and the already-held prefix omitted. The return path itself can cost time. This experiment measures neither P/D recomputation here nor Ascend performance.

## 4. How to measure it

Start with three matched arms at the same version, model, resources and prompt/output distributions: P/D with R3 off as a systems-overhead control, R3 on without client prefix routes, and R3 on with a genuinely usable client prefix. In the latter two arms sweep fixed speculative widths. Keep unsupported adaptive modes out of the comparison.

- **Verify correctness first.** Compare logical IDs position by position using the execution that actually produced the corresponding KV as the oracle. Exercise first rejection, final output token, block crossings, cache eviction and midstream weight changes to check truncation, offset and version separately.
- **Account for system work.** Record prompt tokens actually forwarded on P and D for each rollout, beyond KV hit rate. Track P→D KV bytes, returned route bytes, encoding and transfer times separately, and report P95 TTFT and rollout completion latency.
- **Measure what reaches the learner.** With the same reward rules, policy-lag limits and hardware budget, compare valid trajectories or complete groups admitted to training per second, learner wait and overall step time. The R3-off arm estimates systems overhead without establishing equivalence between training protocols.

Prioritize the largest measured cost: how much prompt D repeated, how long route return took, or how long the learner waited for the last valid trajectory. Speculative decoding changes one of those phases.
