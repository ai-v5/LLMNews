---
title: "Hand the next prefill to Decode: the first token gets faster, the stream gets slower"
date: 2026-12-17T05:32:00+08:00
summary: "vLLM Ascend lets follow-up turns that hit local KV append directly on the Decode side; a three-NPU test lays out the trade-off between first-token latency and streaming latency."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [Inference, KV cache, vLLM]
demo: false
permalink: /en/2026/12/17/decoder-append-prefill-latency-tradeoff/
translated_on: "2026-12-22"
source_sha256: "86a69e3ef2dba1b1ce195e4e51dccc788a7a903db7030fbd39c57ce4a0a987e9"
sources:
  - title: "Merged Decoder Append-Prefill PR and benchmark"
    url: "https://github.com/vllm-project/vllm-ascend/pull/19884"
  - title: "DeepSeek chunked-prefill layer skipping"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26129"
  - title: "Prefill-side speculator trimming"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22892"
---

In one three-NPU test, P95 time to first token dropped from 68.0 to 30.2 seconds, while P95 time per output token (TPOT) rose from 216.0 to 345.5 milliseconds.

The reason is simple. The feature skips some Prefill queueing and KV transfer, and pays for it by moving the follow-up input computation onto the Decode cards that are busy emitting tokens. The whole batch does finish sooner, but that is a different thing from serving more sessions that need smooth streaming.

## How data moves

![Session routing, live KV admission, local append and zero-output fallback]({{ '/assets/en/decoder-append-prefill-flow.svg' | relative_url }})

[PR #19884](https://github.com/vllm-project/vllm-ascend/pull/19884) merged on December 16 at 22:47 Beijing time. The feature is off by default. The experiment used a standalone proxy plus Decoder workers with the feature turned on; stable wheels do not enable it by default.

- **First turn: ordinary P/D.** Prefill processes the input, hands the KV to Decode, and records the Decode instance and DP rank that own the session.
- **Later turns carry the full history and the same session ID.** The proxy first tries the previous turn's Decode owner. The session ID is only a routing hint; whether the cache is still there is settled at admission. The scheduler checks the locally usable KV prefix. On a hit, it computes only the uncached suffix and keeps generating locally.
- **On a miss, fall back before any output.** The scheduler rejects the local attempt and the proxy switches to ordinary P/D. A request that has already started emitting is not an ordinary miss and cannot be replayed from scratch. After scaling out or restarting, keep backend configuration consistent, because the proxy does not probe node capabilities.

So the gain is not "the same prefix computes faster." It is **not routing the work back through a congested P node**. D still has to compute the new input. When that work shares a scheduling step with other requests' generation, the requests already generating wait a little longer.

## Gains and costs in one run

Setup: three NPUs, Qwen3-30B-A3B-Instruct-2507, BF16, eager MRV2, 1P2D; 90 three-turn sessions, about 12.3K input tokens on the first turn, up to 64 output tokens per request, and a fixed 10-second pause between turns. The author ran the baseline first and the treatment second, with separate cache namespaces, one run each, no interleaved repeats.

| Metric | Ordinary P/D every turn | Decode-side local append |
| --- | ---: | ---: |
| Peak Prefill queue (new-session arrival window) | 60 | 27 |
| P95 TTFT (from the moment the turn is ready to send) | 68.007 s | 30.243 s |
| P95 TPOT | 216.0 ms | 345.5 ms |
| Output throughput (whole run) | 8.156 tok/s | 13.179 tok/s |
| Start to last completion | 295.233 s | 182.717 s |
| Graded correct | 269/270 | 269/270 |

Of the treatment's 180 follow-up turns, **113 appended locally and 67 fell back with zero output**.

A few things to read correctly in this table:

- The +61.6% output throughput has a denominator that includes the between-turn pauses and the completion tail. It measures how fast the whole job finishes; the model's pure decode rate is a separate number.
- The two P95 columns refer to different requests. Adding them together does not give you a "typical slow request."
- Both arms score 269/270 on grading. Individual outputs were not compared one by one.

A separate experiment with artificially induced memory pressure passed all 72 requests and traced one full chain: local append, then preemption, offload, restore, and resumed generation. It shows this path coexists with preemption and offload. Production recovery latency needs its own measurement.

## Turning it into a usable scheduling policy

My call: when the P queue is long, D has headroom, and the new suffix is short, try local append first. Conversely, if D is serving long outputs, or the missing suffix is suddenly long, going through P may be the better deal even on a cache hit.

The testable criterion: **do the saved P queueing and KV handoff time exceed the wait for local append plus the latency it adds to requests that are already streaming?** The merged code has no such adaptive policy yet; this is the evaluation direction I recommend.

I suggest interleaving three paths on the same hardware:

1. Everything through P/D;
2. Local append whenever KV hits;
3. On top of a hit, gate on D headroom and suffix cost.

Join each request's arrival, prefill, KV ready, first token, streaming intervals, and task completion, and count fallbacks and failures too. Size capacity by **complete sessions per node-hour that meet both first-token and streaming targets and are graded correct**, and sweep three traffic classes separately: short suffixes, very long suffixes, and a saturated D.

Two related changes merged the same day, each with a different mechanism: [#26129](https://github.com/vllm-project/vllm-ascend/pull/26129) makes some non-final text chunks **compute less**; [#22892](https://github.com/vllm-project/vllm-ascend/pull/22892) has P do only the speculative KV work it needs under compatible configurations, to **free memory**. This article is about **moving compute**. There is no like-for-like result for all three combined.
