---
title: "Let Decode handle the next prefill? The first token wins, the stream can lose"
date: 2026-12-17T05:32:00+08:00
summary: "vLLM Ascend reuses a session’s local KV on the owning decoder. A three-NPU trial shows why cache locality needs a latency budget."
section: explainer
label: "Inference systems"
tags: [Inference, KV cache, vLLM]
demo: false
permalink: /en/2026/12/17/decoder-append-prefill-latency-tradeoff/v1/
translated_on: "2026-12-17"
source_sha256: 874d63a6519cc44197a1e9fda4722e22b0dcb5c250784c487a56ff8f3bca054b
sources:
  - title: "Merged Decoder Append-Prefill PR and benchmark"
    url: "https://github.com/vllm-project/vllm-ascend/pull/19884"
  - title: "DeepSeek chunked-prefill layer skipping"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26129"
  - title: "Prefill-side speculator trimming"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22892"
layout: post
lang: en
version_of: /en/2026/12/17/decoder-append-prefill-latency-tradeoff/
alternate: /2026/12/17/decoder-append-prefill-latency-tradeoff/v1/
---

*Evidence cutoff: December 17, 2026, 05:32 Beijing time.*

**P95 time to first token fell from 68.0 to 30.2 seconds, but P95 time per output token rose from 216.0 to 345.5 milliseconds.** Both came from one three-NPU test. Moving follow-up prefill to Decode avoids some Prefill queues and KV transfers, but puts new input work on the workers streaming tokens. The workload finished sooner, which does not establish more capacity for sessions that need smooth streaming.

## How data moves

![Session routing, live KV admission, local append and zero-output fallback]({{ '/assets/en/decoder-append-prefill-flow.svg' | relative_url }})

[PR #19884](https://github.com/vllm-project/vllm-ascend/pull/19884) merged December 16 at 22:47 Beijing time. It is off by default and uses a standalone proxy plus enabled Decoder workers. A merge does not establish availability or enablement in a stable wheel.

- **First turn: ordinary P/D.** Prefill processes the input and hands off KV to Decode. Record the Decoder instance and DP rank that owns the session.
- **Later turns: same session ID and full conversation.** Try the previous owner. The ID provides a routing hint, not a cache guarantee. At scheduling, a usable local prefix lets Decode compute only the uncached suffix and then generate locally.
- **On miss, fall back before output.** The scheduler rejects local admission and the proxy uses ordinary P/D. Once output starts, this is not a normal admission miss that can be replayed from scratch. Newly added or restarted workers need consistent configuration because the proxy does not probe capabilities.

This can avoid a trip through a congested Prefiller. Decode still computes new input, and mixing that work with live generations can lengthen a decode scheduling step.

## Gains and costs in one run

Three NPUs, Qwen3-30B-A3B-Instruct-2507 BF16, eager MRV2, 1P2D, 90 three-turn sessions, roughly 12.3K initial tokens, up to 64 output tokens per request, and 10 seconds of think time between turns. The author ran baseline then treatment with separate cache namespaces, not interleaved repeats.

| Metric | Ordinary P/D | Decoder Append-Prefill |
| --- | ---: | ---: |
| Peak Prefill queue in the arrivals window | 60 | 27 |
| P95 TTFT from turn eligibility | 68.007 s | 30.243 s |
| P95 TPOT | 216.0 ms | 345.5 ms |
| Whole-workload output throughput | 8.156 tok/s | 13.179 tok/s |
| Time to last completion | 295.233 s | 182.717 s |
| Answer-correct requests | 269/270 | 269/270 |

Of 180 follow-ups, **113 appended locally and 67 fell back before output**. The denominator for +61.6% output throughput includes think time and the completion tail, not just active decoding. The P95 metrics need not refer to the same requests; adding them does not reconstruct a typical slow request. Matching correct counts do not prove matching outputs. A separate forced memory-pressure experiment reported 72/72 correct, including one traced chain through append, preemption, offload, restore and resumed generation. That is functional coexistence, not a production recovery latency claim.

## Turn it into a routing decision

Local append is a candidate when the P queue is long, D has headroom and the fresh suffix is short. Even on a cache hit, ordinary P/D may be better if Decode is already streaming long outputs or the fresh suffix is expensive. Compare avoided queue and handoff time with the cost of doing the append locally, including delayed streams for other requests. This is a testable proposal, not a policy claimed to be in the merge.

On the same hardware, interleave ordinary P/D, cache-hit-only append, and a headroom-and-suffix-gated append arm. Join per-request arrivals, prefill, KV readiness, first token, streaming and task completion. Include fallbacks and failures. Size by **correct complete sessions that meet both first-token and streaming targets per node-hour**, sweeping short and long suffixes and Decode saturation.

Same-day merges [#26129](https://github.com/vllm-project/vllm-ascend/pull/26129) remove some prefill work on qualifying non-final text chunks, while [#22892](https://github.com/vllm-project/vllm-ascend/pull/22892) frees Prefill memory in compatible settings by keeping only needed speculator KV work. Removing work, freeing memory and moving work are different mechanisms, with no matched test of their combined effect here.
