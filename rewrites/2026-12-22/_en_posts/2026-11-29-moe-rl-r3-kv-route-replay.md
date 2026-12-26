---
layout: post
permalink: /en/2026/11/29/moe-rl-r3-kv-route-replay/
title: "Why MoE RL Still Recomputes Prefill After a KV Hit"
date: 2026-11-29T05:35:00+08:00
last_modified_at: "2026-12-22"
summary: "verl wired R3 into two Ascend Qwen CI paths. Tracing KV, expert IDs, and token positions shows why disaggregated P/D can recompute prefill on the decode side and how to measure the cost."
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
translated_on: "2026-12-22"
source_sha256: "739eb680e7697163bfd0abd3f4f50c00d141e235194cd659b990094548d9c3a2"
---

With disaggregated prefill and decode, KV and expert routing records are two separate artifacts. Standard inference skips prefix compute as soon as it gets KV. MoE RL with R3 enabled also has to hand the learner the exact expert IDs each token position took. Under vLLM's current upstream docs, if the decode side holds remote KV without the matching route rows—and the client didn't cache those rows either—decode runs that prompt segment over again.

[verl #8779](https://github.com/verl-project/verl/pull/8779), merged on November 28, turns R3 on by default in two Ascend Qwen end-to-end CI launcher scripts and passes the Model Runner V2 config into Ray workers. The PR touches only those two launchers to wire the replay path into CI; it adds no P/D routing transfer. An earlier comparison build finished an E2E run on the full pretrained 35B model. The 30B comparison used a randomly initialized two-layer fixture with zero rewards and zero gradients, and the result of a separate full pretrained 30B run had not been checked yet. So what this milestone lands is the CI replay path itself. Useful gradients, element-wise route agreement, and training gains all need separate verification in later experiments.

## 1. What the learner actually needs

One token forward leaves two outputs behind. Attention writes that position's K/V into the cache for later tokens to read. The MoE router records the top-k logical expert IDs picked at each MoE layer so the learner can replay those choices. Logical IDs number experts inside the model, independent of which device hosts them in a given deployment. Replaying them locks in the expert choice alone; weight versions, old logprobs, off-policy drift, and numerical differences all have to be tracked separately.

The [vLLM docs](https://docs.vllm.ai/en/latest/training/rollout_artifacts/routed_experts/) define the returned shape as `[prompt_len + output_len − 1 − offset, number of MoE layers, Top-k]`. The final output token has just been sampled and hasn't passed through the model as an input yet, so it has no route row. Take prompt A, B, C with output X, Y, where the client already holds records for A and B: this call returns rows for C and X. Y only gets a row once a later forward consumes it. Align strictly by token position—the row that produced Y belongs to the input position that sampled it, not to Y itself.

## 2. How one request travels from P to the learner

![Prefill forks into KV and expert IDs. Decode reuses only the 48 Ki prefix covered by existing route records, recomputes the remaining 16 Ki, and delivers the aligned records together with client-held rows for training.]({{ '/assets/en/r3-pd-kv-route-flow.svg' | relative_url }})

[Open the diagram]({{ '/assets/en/r3-pd-kv-route-flow.svg' | relative_url }})

Consider a 64 Ki-token prompt. D has no route rows for it, while the client holds valid records for the first 48 Ki and passes that boundary in the decode request. P has already computed the full KV, but its route rows sit in the P engine's host memory. Provided cache state and block boundaries line up, D can reuse at most those 48 Ki. The remaining 16 Ki have to go through forward again to rebuild both KV and route rows. That 16 Ki is real prefill compute, and it lands directly in TTFT.

Using the documented DeepSeek-V4.1-Flash numbers (40 MoE layers × Top-6 × 2 bytes per ID), each position takes 480 B:

- Full prompt routes: 64 × 1024 × 480 = **30 MiB**.
- Missing 16 Ki suffix only: 16 × 1024 × 480 = **7.5 MiB**.

Both figures are raw logical tensor sizes for the prompt alone. On the wire, output routes, serialization, and network framing stack on top. Those bytes travel back to the client for stitching; there is no ready-made P→D route transfer today. On a cold start where neither the client nor D holds the prefix, shipping KV from P alone cannot bypass the prompt route capture required for training.

Weight version is the other hard boundary. By default, the docs clear the cache whenever weights change. When retention is enabled explicitly, old KV and old routes stay together, each tied to the weights that originally computed that position. A cache block's token hash tracks only token identity, not weight version or route provenance. If your system allows cross-version reuse, spell out the permitted versions and ranges explicitly instead of trusting a session ID to mean one weight version across the whole trajectory.

## 3. Faster speculative decoding won't necessarily speed up RL

Per upstream docs, R3 supports standard fixed-width speculative verification. Adaptive verification, `PP > 1`, and `DCP/PCP > 1` are rejected at startup on this path. Under fixed speculative verification, the learner gets the route rows emitted by the target model forward and aligned to finally committed tokens. Discarded draft suffixes stay out of training trajectories, and a newly sampled replacement token waits until the next forward consumes it. For how draft length relates to accepted length, see the [illustrated guide to speculative decoding]({{ '/en/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }}).

That is why longer accepted spans per round shorten mainly D's generation phase. Repeated prefill, route return and assembly, reward validation, and learner batch waits all stay on the critical path. The public [NIXL companion-transfer proposal](https://github.com/vllm-project/vllm/issues/55584) is still a proposal, so keep it out of deployment plans for now. Another [prefix-omission experiment](https://github.com/vllm-project/vllm/issues/56402) measured mean request latency on Step 3.5 FP8 across 8 H200s: 5.695 s with routing off, 6.642 s with full routing returned, and 5.793 s with the already-held prefix omitted. The return path clearly carries real cost, and omitting the cached prefix pulls latency close to routing off. Those H200 numbers isolate the return path itself, separate from P/D recomputation and Ascend.

## 4. How I would measure it

I would start with three matched arms on the same version, model, hardware, and prompt/output distributions: P/D with R3 off as the systems-overhead baseline; R3 on without client prefix routes; and R3 on with a usable client prefix. Sweep fixed speculative widths across the last two arms, leaving unsupported adaptive modes out of the matrix.

- **Verify correctness first.** Treat the execution that actually produced the KV as the oracle and compare logical IDs position by position. Target five edge cases—first rejection, final output token, block crossings, cache eviction, and midstream weight updates—to catch truncation, offset, and version bugs separately.
- **Reconcile the systems bill.** Log prompt tokens actually forwarded on P and D per rollout; KV hit rate alone hides recomputation. Break out P→D KV bytes, returned route bytes, encoding time, and transfer time, alongside P95 TTFT and rollout completion latency.
- **Check what reaches the learner.** Hold reward rules, policy-lag limits, and hardware budget fixed, then compare valid trajectories or complete groups admitted per second, learner wait time, and total step time. The two training protocols differ, so the R3-off arm serves strictly as your systems-overhead baseline.

Pick your first optimization by the biggest line item: how much prompt D recomputes, how long route return takes, or how long the learner waits for the last valid trajectory. Speculative decoding moves only one of those pieces.
