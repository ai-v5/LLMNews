---
layout: post
title: "Why a DSpark KV Hit Can Still Stall: Target Forward, Draft Recovery and Cache Publication"
date: 2026-12-01T05:34:00+08:00
last_modified_at: "2026-12-01"
summary: "Three timelines for the target, draft and cache pool explain two layerwise DSpark KV failures: late-written data misses the save, and a cache hit waits on the wrong hook."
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
permalink: /en/2026/12/01/dspark-draft-kv-layerwise-ready/v1/
translated_on: "2026-12-03"
source_sha256: c480295ab5ffb8983eea9f26720bf0c31e9caf02e1ab6183b70ae032f84c6908
lang: en
version_of: /en/2026/12/01/dspark-draft-kv-layerwise-ready/
alternate: /2026/12/01/dspark-draft-kv-layerwise-ready/v1/
---

An external-cache replay reported a hit for **8,192 / 8,256 tokens**, then **timed out after 120 seconds with no output**. The same reproduction completed on a corrected version, returning the same output token IDs as a cold run. The case exposes a blind spot in cache metrics. Finding a prefix, making KV readable by the target and making the draft model’s own state readable are distinct milestones.

This article draws on [vLLM-Ascend #22855](https://github.com/vllm-project/vllm-ascend/pull/22855), **merged at 09:25 on November 30** Beijing time, and its public verification. Materials were checked through **05:34 on December 1**. The scope is the AscendStore layerwise path (Memcache / Mooncake). Other speculative decoding and P/D transports require separate evidence.

![Three lanes show the DSpark writer saving after propose, the reader restoring after target forward, and ordinary hooks bypassing the draft SWA alias]({{ '/assets/en/dspark-draft-kv-layerwise-flow.svg' | relative_url }})

## 1. Writing: group membership and slice readiness are separate facts

Consider logical prefix block P. Suppose its group expects target slice T and draft slice D. When target forward finishes, T may already be written. D is filled only during DSpark `propose`. Ordinary per-layer save hooks in target forward cannot ensure D reaches the external pool. A shared group can therefore lack an object needed to reuse the full prefix. Separate groups must also respect write order. Splitting groups does not make an early save valid.

The [merged source](https://github.com/vllm-project/vllm-ascend/commit/39661ac3cceb4eaee953255cdaee43fb1749bebe) registers DSpark draft layers before constructing the connector, letting them reuse the existing deferred draft lifecycle. In code order: normal target-layer save → draft generation and KV write → `wait_for_save()` handles the draft save. `dflash_draft_layer_names` is a reused internal name. DSpark has not been replaced by DFlash. Regression tests cover shared and separate groups. Completing the set here means processing required slices at the correct stage. It does not introduce an atomic cross-object commit protocol into the external pool.

## 2. Reading: one physical cache, two names and an unnecessary ordinary wait

An external lookup first returns a reusable range. At the end of target forward, the connector’s `finish_forward()` restores deferred draft KV for DSpark. In the DeepSeek V4 Flash case, the registered cache name ended in `.swa_cache` while the draft attention hook supplied `.attn`. Direct string comparison failed to identify them as the same deferred draft layer. After `finish_forward()`, the hook entered the ordinary wait again. All ranks repeatedly waited for layerwise layer 43. External prefix lookup itself had succeeded.

The fix uses a shared bypass predicate for ordinary load and save. It first checks the registered name, then recognizes matching `.self_attn.attn` / `.self_attn.swa_cache` aliases. A matching draft layer bypasses the normal hooks, with actual recovery and saving still taking place in their deferred stages. The source identifies the cause more precisely than blaming poor storage bandwidth after a high hit rate: **which component starts each read or write, and which stage is the waiter expecting?**

## 3. What two hardware tests establish

- **DeepSeek V4 Flash / eight 950DT cards.** The [corrected reproduction](https://github.com/vllm-project/vllm-ascend/pull/22855) used early fix `fce4c89`, TP8 + EP, DSpark and Memcache layerwise, with shared buffers and local prefix caching disabled. The previously timing-out sample restored **8,192 / 8,256** tokens, recomputed **64**, finished in **1.37 seconds** and produced **24** output IDs identical to the cold run, with no layer-43 wait logs. There was also a natural-EOS comparison. The earlier 120 seconds was a timeout limit. Dividing it by 1.37 seconds would not establish a speedup. The report provides neither batch throughput nor cold-run timing.
- **Kimi K3.1 / A5 / reduced experts.** The [independent Mooncake record #23505](https://github.com/vllm-project/vllm-ascend/pull/23505) enabled both DSpark and RecoverSSM. In 1P1D, the warm run hit **15,360 / 16,384 tokens** and the corresponding object count changed **48→58**. On 32 A5s in 2P2D, Memcache and Mooncake both reported 15,360 hits in both cross-prefill directions and matched cold-run continuation. This was an independent verification revision, separate from a Mooncake hardware retest of the final merged SHA or a full-expert model throughput measurement.

## 4. Retesting: record four timestamps for the same request

Record **lookup returns → every required cache group is consumable → first output token → request completes**. Add object counts per group, restored bytes where the backend exposes them, recomputed tokens, output comparison and actual draft acceptance length. At fixed version, layout and prompt, test cold requests, warm requests across instances and natural EOS. Add a negative control retaining target slices but omitting draft slices. Verify explicit degradation or failure rather than indefinite waiting. Across backends compare only matching conditions with both execution paths confirmed.

Our earlier article on [R3 routing replay]({{ '/en/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) examined routing records required in addition to KV. Here the issue is who writes draft KV and when it becomes readable. For long-draft deployments, verify correctness before comparing acceptance length and TPOT, or cache fallback, timeouts and unnecessary waits can be mistaken for algorithmic effects.
