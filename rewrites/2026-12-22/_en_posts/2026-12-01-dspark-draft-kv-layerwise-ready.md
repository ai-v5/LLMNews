---
layout: post
title: "Why a DSpark KV Hit Can Still Stall a Request"
date: 2026-12-01T05:34:00+08:00
last_modified_at: "2026-12-22"
summary: "Two layerwise DSpark KV bugs in vLLM-Ascend: writes that save too early and miss draft slices, and reads that wait repeatedly on an ordinary hook due to a layer-name alias mismatch."
section: explainer
label: "Inference systems explained"
tags: [DSpark, KV cache, Speculative decoding, Ascend, vLLM]
demo: false
sources:
  - title: "vLLM-Ascend #22855: layerwise DSpark draft KV"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22855"
  - title: "Merged source: 39661ac"
    url: "https://github.com/vllm-project/vllm-ascend/commit/39661ac3cceb4eaee953255cdaee43fb1749bebe"
  - title: "vLLM-Ascend #23505: independent Mooncake A5 verification"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23505"
permalink: /en/2026/12/01/dspark-draft-kv-layerwise-ready/
translated_on: "2026-12-22"
source_sha256: "2d9ea2da33089ddd8e2fb9d11070d3bee9fa0dfac6a891522d63d8e3a7034ee5"
---

An external cache hit 8,192 / 8,256 tokens, yet the request timed out after 120 seconds with zero output. The exact same repro finished cleanly on a patched build, returning output token IDs identical to the cold run. That exposes a blind spot in routine cache metrics: finding a prefix, loading KV for the target model, and loading state for the draft model are three separate milestones. Miss any handoff and a high hit rate still stalls.

This post walks through [vLLM-Ascend #22855](https://github.com/vllm-project/vllm-ascend/pull/22855), merged at 09:25 Beijing time on November 30, along with its public verification logs. The scope is the AscendStore layerwise path (Memcache and Mooncake).

![Three lanes show the DSpark writer saving after propose, the reader restoring after target forward, and ordinary hooks bypassing the draft SWA alias]({{ '/assets/en/dspark-draft-kv-layerwise-flow.svg' | relative_url }})

## 1. Write path: which slices are in a group, and when they are ready, are separate

Take a logical prefix block P whose cache group expects target slice T and draft slice D. When target forward finishes, T may already be written, while D is only populated during DSpark `propose`. Relying on the ordinary per-layer save hooks inside target forward cannot guarantee D reaches the external pool; in a shared group, the pool ends up missing an object needed to reuse the whole prefix. Even if you split T and D into separate groups, write order still applies—saving still has to wait until `propose` fills D.

The [merged patch](https://github.com/vllm-project/vllm-ascend/commit/39661ac3cceb4eaee953255cdaee43fb1749bebe) takes a direct route: register DSpark draft layers before constructing the connector so they reuse the existing deferred draft lifecycle. In code order: ordinary target-layer save → draft generation and KV write → `wait_for_save()` for the draft save. The source reuses the existing field name `dflash_draft_layer_names`, though it still drives DSpark underneath. Regression tests cover both shared and separate group layouts. The change strictly ensures required slices are saved at the right stage; the external pool itself gains no cross-object atomic commit protocol.

## 2. Read path: two names for one cache trigger an extra wait

On the read path, external lookup returns the reusable range first. When target forward finishes, the connector's `finish_forward()` restores the deferred draft KV for the DSpark step that follows. In the DeepSeek V4 Flash case, the names disagreed: the registered cache name ended in `.swa_cache`, while the draft attention hook passed `.attn`. Direct string comparison missed the pair, so after `finish_forward()` the hook entered an ordinary wait again. From the logs, every rank repeatedly waited on layerwise layer 43 even though external prefix lookup had already succeeded.

The fix routes ordinary load and save bypasses through one predicate: check the registered name first, then recognize the matching `.self_attn.attn` / `.self_attn.swa_cache` alias pair. Once a draft layer matches, it skips the ordinary hooks and leaves actual recovery and saving to their deferred stages. Tracing who initiates each read or write and which stage each waiter expects is far more direct than blaming storage bandwidth.

## 3. Two hardware test logs

- **DeepSeek V4 Flash / eight 950DT cards.** The [repro in PR #22855](https://github.com/vllm-project/vllm-ascend/pull/22855) ran an early fix commit `fce4c89` with TP8 + EP, DSpark, and Memcache layerwise, with shared buffers and local prefix caching disabled. The sample that previously timed out restored 8,192 / 8,256 tokens, recomputed 64, and finished in 1.37 seconds. All 24 output IDs matched the cold run, the layer-43 wait logs disappeared, and there was also a natural-EOS check. That 1.37 s is the post-fix single-request latency; the earlier 120 s was only a timeout cap, so dividing the two yields no speedup ratio, and the log omits batch throughput and cold-run latency.
- **Kimi K3.1 / A5 / reduced experts.** The [independent Mooncake run #23505](https://github.com/vllm-project/vllm-ascend/pull/23505) enabled both DSpark and RecoverSSM. In 1P1D, the warm run hit 15,360 / 16,384 tokens, with the corresponding object count moving from 48 to 58. Across 32 A5s in 2P2D, both Memcache and Mooncake reported 15,360 hits in both cross-prefill directions and matched cold-run continuation. Those numbers come from an independent verification build with reduced experts, confirming cross-prefill hits and continuation parity. Mooncake hardware retests on the final merged SHA and full-expert throughput still need separate runs.

## 4. Recommended retest timestamps

When I retest issues like this, I record four timestamps on the same request: lookup returns → every required cache group is consumable → first output token → request completes. Attach per-group object counts, restored bytes when the backend exposes them, recomputed tokens, output comparison, and actual draft acceptance length. With version, layout, and prompt fixed across cold requests, cross-instance warm requests, and natural EOS, I also recommend one negative control: keep target slices while dropping draft slices, and verify the system degrades or errors out explicitly instead of waiting indefinitely. When comparing backends, lock down identical conditions with both execution paths confirmed first.

Our previous post on [R3 routing replay]({{ '/en/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) covered which routing records have to be saved alongside KV. This failure sits one layer lower: who writes draft KV and when it becomes readable. For long-draft deployments, clear this correctness gate before comparing acceptance length and TPOT, or cache fallbacks, timeouts, and stray waits will masquerade as algorithmic effects.
