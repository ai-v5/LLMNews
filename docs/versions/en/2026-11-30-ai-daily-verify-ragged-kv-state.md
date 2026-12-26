---
layout: post
title: "AI Daily: Speculative Verification Cuts Two Costs, and Hy4-Flash Stops Sorting Padding"
date: 2026-11-30T05:35:00+08:00
last_modified_at: "2026-11-30"
summary: "Inkling 2 skips bias work in distant attention and ROCm avoids full-vocabulary top-p sorting. Other changes cover variable-length selection in Hy4, GDN state commits, asynchronous KV lifetimes and Kimi collective precision."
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
permalink: /en/2026/11/30/ai-daily-verify-ragged-kv-state/v1/
translated_on: "2026-12-03"
source_sha256: 6a39cb5adc0cc71c7fa3a9f112fd9fda01fca3c3b76a094948af6a203da02850
lang: en
version_of: /en/2026/11/30/ai-daily-verify-ragged-kv-state/
alternate: /2026/11/30/ai-daily-verify-ragged-kv-state/v1/
---

**Serving can get faster even when it accepts slightly fewer draft tokens.** Two merges reduce separate costs: attention over history during target-model forward, and vocabulary sampling after forward. Their gains cannot be added or described by acceptance length alone. Selection window: 05:35 November 29 to 05:35 November 30, Beijing time. Times below are GitHub merge times. Performance comes from contributors’ public experiments.

## 1. Speculative verification still reads old KV, but can skip old bias and avoid a full sampling sort

- **Hopper attention, November 29 at 15:52.** [SGLang #53096](https://github.com/sgl-project/sglang/pull/53096) splits Inkling 2 Small global verify attention into two paths. Distant keys still take part in QK and the weighted sum, but relative position bias is already zero sufficiently far from the query. Fully valid old tiles can skip bias gathers and redundant masking. The recent tail keeps the required logic, and the two results are combined. The special distant path has constraints including 64 aligned query-head rows. An arbitrary set of 64 query tokens need not see the same gain. In steady-state decode on 8×H200, 16 streams × 128K, acceptance length moved **6.68→6.60**, median speculative step **28.1→25.2/25.3 ms** and output throughput **+11.5%**. At 64 streams × 2K, throughput fell **0.5%**. The 2.25× applies to the attention component at a specified long-context shape.
- **ROCm sampling, November 29 at 12:30.** [SGLang #46808](https://github.com/sgl-project/sglang/pull/46808) optimizes target logits → temperature softmax → top-p renormalization → rejection sampling. Top-p searches for a threshold using the ordered bit representation of nonnegative FP32 probabilities, retains entries at or above it and renormalizes. Near an FP32 rounding boundary the result can differ from sorting by one token. With 384 rows × 154,880 vocabulary entries, top-p fell **4.426→0.739 ms** and softmax **0.261→0.129 ms**. A separate C64 long-prompt GLM-5.3-Flash run on MI355X TP4 reduced decode step time **35.86→31.35 ms**. In a C32 mixed AgentX experiment, per-GPU **input + output** throughput rose only **1.2%**. These optimizations apply to neither CUDA nor the preceding Inkling attention change.

## 2. Hy4-Flash allocates graphs for maximum length and sorts only real entries per row

**At 21:23 on November 29**, [SGLang #52400](https://github.com/sgl-project/sglang/pull/52400) changed the decode IndexPool logits kernel to emit the number of scored groups for each row. Ragged top-k selects groups and expands them to token indices. Empty slots use −1. Graph logits still allocate for an upper bound, but each round avoids filling invalid columns with −∞ and sorting them. Prefill is unchanged. On B300 the one-layer 16-row selection component fell **30.5→17.6 μs**. The same PR’s B300 TP4 FP8 8K/1K serving comparison at C16 recorded **1,337.6→1,395.2 output tok/s** and TPOT **10.27→9.77 ms**. A later B200 follow-up compared two PR revisions and mainly improved out-of-range padding for small row counts. It is separate from the B300 serving test.

## 3. With zero current drafts, GDN still needs the state committed last round

**At 19:54 on November 29**, [vLLM-Ascend #18612](https://github.com/vllm-project/vllm-ascend/pull/18612) fixed an MRV2 structured-output case. Grammar filtering can remove every current MTP draft, yet the next single-token forward must use **the previous acceptance count** to select the corresponding recurrent state. Taking the ordinary decode metadata path is incorrect. Runtime zero-draft rows are handled separately from graph-capture placeholders. A single-NPU ragged reproduction checked the indices. The 325 relevant tests predated the final alignment change and cannot be described as an end-to-end test of the merged version. For hybrid attention, verification must commit the correct linear-attention state alongside tokens and KV.

## 4. KV writes must retain source pages, and a read hit still awaits recovery

**At 17:06 on November 29**, [vLLM-Ascend #23179](https://github.com/vllm-project/vllm-ascend/pull/23179) merged a lifetime fix for asynchronous SWA saves. Core records the physical block table for the step. The scheduler deduplicates and retains source pages until the last worker acknowledges completion. A device-only path can return after enqueueing, with subsequent overwrites still subject to a fence. HiSparse host mirror continues to wait for the queue to drain because device-page references cannot protect host memory. The PR reports isolated CPU and two-worker acknowledgment tests, with no throughput or merged-version multi-NPU result.

On the read side, [SGLang #51255](https://github.com/sgl-project/sglang/pull/51255) merged **November 29 at 15:31**. In host-only Mamba checkpoint mode, when two decode requests find the same prefix still being restored, the later request stays pending and retries next round, preserving its L3 span metadata until then. The PR reports 18 focused tests on H200. In a profile, mark key hit, recovery enqueue and device readiness as three separate times.

## 5. Kimi on one node: collective precision need not go all the way down to INT4

**At 16:33 on November 29**, [vLLM #65958](https://github.com/vllm-project/vllm/pull/65958) added a single-node MI325X Kimi K3.1 Pro TP8/DCP8 recipe. Eligible prefill all-reduces ≥4 MiB use INT6 QuickReduce. Small decode reductions stay in BF16. In the same configuration, C1 TTFT fell **4.6%** at both 32K and 128K, with no observed C1 TPOT change. INT4 improved TTFT more (about 9.5%) and answered all 14 passkey tests correctly. But at 120K, answer logprob declined at six of seven insertion depths. **Discrete hit rate alone is insufficient for accepting communication quantization.** Also compare paired long-context answer probabilities, error as scale increases and full-task quality. The recipe does not measure cross-node P/D, EP or speculative verification.

**A measurement worth reusing:** record tokens committed per step, separate attention and sampling times, device-state commit time and actual recovery completion in the same run. Compare like shapes first, then measure user experience under mixed loads. Milliseconds saved in a single stage can otherwise be mistaken for whole-system throughput.
