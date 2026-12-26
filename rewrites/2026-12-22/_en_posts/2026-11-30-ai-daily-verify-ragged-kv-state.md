---
layout: post
title: "AI Daily: Speculative Verification Cuts Two Costs, and Hy4-Flash Stops Sorting Padding"
date: 2026-11-30T05:35:00+08:00
last_modified_at: "2026-12-22"
summary: "Inkling 2 skips bias computation in distant attention, and ROCm replaces full-vocabulary top-p sorting with threshold search. Also covered: variable-length selection in Hy4-Flash, GDN state commits, asynchronous KV lifetimes, and Kimi collective precision."
section: daily
label: "AI systems daily"
tags: [Inference, SGLang, vLLM, KV cache, Speculative decoding]
demo: false
sources:
  - title: "SGLang #53096: Inkling 2 Hopper verification attention"
    url: "https://github.com/sgl-project/sglang/pull/53096"
  - title: "SGLang #46808: ROCm speculative verification top-p and softmax"
    url: "https://github.com/sgl-project/sglang/pull/46808"
  - title: "SGLang #52400: Hy4-Flash variable-length IndexPool"
    url: "https://github.com/sgl-project/sglang/pull/52400"
  - title: "vLLM-Ascend #18612: GDN state with zero draft tokens"
    url: "https://github.com/vllm-project/vllm-ascend/pull/18612"
  - title: "vLLM-Ascend #23179: source-page lifetime for SWA saves"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23179"
  - title: "SGLang #51255: decode waits for recovery"
    url: "https://github.com/sgl-project/sglang/pull/51255"
  - title: "vLLM #65958: Kimi K3.1 Pro deployment recipe on MI325X"
    url: "https://github.com/vllm-project/vllm/pull/65958"
permalink: /en/2026/11/30/ai-daily-verify-ragged-kv-state/
translated_on: "2026-12-22"
source_sha256: "ecca59d145566ebc88947f05437e0d9322c64a04fa9f782b0b0a39be695f00ae"
---

Even when draft acceptance slips slightly, serving can still run faster. Two of today's merges cut separate bills: history attention during the target-model forward pass, and vocabulary sampling after it. Those two costs are independent, so track them separately instead of letting one acceptance-length number hide the gain. This issue covers GitHub merges from 05:35 November 29 to 05:35 November 30 (Beijing time); timestamps below are merge times, and performance figures come from each PR's public experiments.

## 1. Speculative verification: still read old KV, skip old bias, and drop the full sampling sort

- **Hopper attention (November 29, 15:52):** [SGLang #53096](https://github.com/sgl-project/sglang/pull/53096) splits Inkling 2 Small's global verify attention into two paths. Distant keys still enter QK and the weighted sum, but once a key sits far enough from the query, its relative position bias is already zero, so fully valid old tiles skip bias gathers and redundant masking. The recent tail keeps its existing logic, and the two partial outputs are merged at the end. The distant fast path depends on constraints including 64-aligned query-head rows, so an arbitrary batch of 64 query tokens may miss that speedup. In steady-state decode on 8×H200 at 16 streams × 128K, acceptance length dipped from 6.68 to 6.60, yet median speculative step time dropped from 28.1 ms to 25.2/25.3 ms and output throughput climbed +11.5%. At 64 streams × 2K, throughput slipped 0.5%. At the operator level, the attention component itself ran 2.25× faster on the specified long-context shape.
- **ROCm sampling (November 29, 12:30):** [SGLang #46808](https://github.com/sgl-project/sglang/pull/46808) optimizes the full chain from target logits through temperature softmax, top-p renormalization, and rejection sampling. Top-p now searches for a threshold over the ordered bit representation of nonnegative FP32 probabilities, keeping entries at or above the threshold and renormalizing; right at an FP32 rounding boundary, the output can differ from the sorted version by one token. On 384 rows × 154,880 vocabulary entries, top-p fell from 4.426 ms to 0.739 ms and softmax from 0.261 ms to 0.129 ms. On MI355X TP4 running GLM-5.3-Flash, a separate C64 long-prompt decode step dropped from 35.86 ms to 31.35 ms, while a C32 mixed AgentX run saw only +1.2% per-GPU input+output throughput. This work targets the ROCm sampling path and is independent of the CUDA attention optimization above.

## 2. Hy4-Flash: size graphs for the upper bound, sort only real entries per row

At 21:23 on November 29, [SGLang #52400](https://github.com/sgl-project/sglang/pull/52400) updated Decode's IndexPool logits kernel to emit the actual number of scored groups per row, then run ragged top-k and expand the selected groups into token indices with −1 in empty slots. Graph logits buffers still allocate for the maximum length, but each step drops the work of filling invalid columns with −∞ before sorting. Prefill stays unchanged. On B300, the single-layer 16-row selection component fell from 30.5 μs to 17.6 μs. In the same PR's B300 TP4 FP8 8K/1K serving comparison at C16, output throughput rose from 1,337.6 to 1,395.2 tok/s and TPOT fell from 10.27 ms to 9.77 ms—the component gain showed up directly in serving throughput and latency. A later B200 follow-up compared two revisions of the PR and mainly improved out-of-range padding for small row counts; read it separately from the B300 serving comparison.

## 3. When current drafts hit zero, GDN still needs last round's committed state

At 19:54 on November 29, [vLLM-Ascend #18612](https://github.com/vllm-project/vllm-ascend/pull/18612) fixed a boundary bug in MRV2 structured output: grammar filtering can wipe out every MTP draft for the current step, yet the next single-token forward still has to pick its recurrent state using the previous acceptance count. Taking the ordinary decode metadata path pulls the wrong state. The fix separates runtime zero-draft rows from graph-capture dummy rows. A single-NPU ragged reproduction verified the indices, and the 325 relevant tests recorded in the PR ran before the final alignment edit. On hybrid-attention models, verification has to manage linear-attention state commits alongside tokens and KV.

## 4. KV writes have to protect source pages, and a read hit still waits for recovery

At 17:06 on November 29, [vLLM-Ascend #23179](https://github.com/vllm-project/vllm-ascend/pull/23179) merged a lifetime fix for asynchronous SWA saves. Core records the physical block table for the step, and the scheduler deduplicates and retains the source pages being read until the final worker acknowledges completion. The device-only path can return right after enqueueing, with later writes guarded by a fence before overwrite; HiSparse host mirror still waits for the queue to drain because device-page references cannot protect host memory. The PR includes isolated CPU and two-worker acknowledgment tests, with no throughput or merged-version multi-NPU data yet.

There is a mirror case on the read side: [SGLang #51255](https://github.com/sgl-project/sglang/pull/51255), merged at 15:31 on November 29, covers host-only Mamba checkpoint mode. When two decode requests hit the same prefix while it is still being restored, the second stays pending and retries next round instead of consuming L3 span metadata early. The PR reports 18 focused tests on H200. When reading profiles, split out three timestamps: key hit, recovery enqueue, and device ready.

## 5. Kimi on a single node: collective precision doesn't need to drop to INT4

At 16:33 on November 29, [vLLM #65958](https://github.com/vllm-project/vllm/pull/65958) added a single-node MI325X TP8/DCP8 recipe for Kimi K3.1 Pro. Eligible prefill all-reduces of at least 4 MiB use INT6 QuickReduce, while small decode reductions stay in BF16. Under the same C1 setup, TTFT dropped 4.6% at both 32K and 128K, with no observed change in C1 TPOT. By comparison, INT4 shaved more off TTFT (about 9.5%) and passed all 14 passkey checks, yet answer logprob dropped at six of seven insertion depths at 120K. Discrete hit rates like passkey are too thin to sign off on communication quantization alone—pair them with long-context answer probabilities, error growth at larger scale, and full-task quality. This recipe covers single-node TP8/DCP8; cross-node P/D, EP, and speculative verification need separate runs.

The measurement habit worth stealing from today's merges: log committed tokens per step, split attention and sampling timings, device-state commit time, and actual recovery completion in the same run. Compare like shapes first, then check request-level experience under mixed load, so you can see whether milliseconds saved in one stage actually turn into whole-system throughput.
