---
title: "Why can an operator read a KV cache that the transport cannot register?"
date: 2026-12-24T05:29:00+08:00
summary: "A Qwen3.8-Flash-Next KV handoff fix on Ascend 950DT exposes the contract between logical blocks, kernel pages and physical blocks. Here is what the 32 KiB versus 2 MiB stride difference, 32 correct requests and a counterfactual test establish."
section: explainer
label: "Inference systems"
tags: [vLLM, HiSparse, KV Cache, Tensor Parallelism]
demo: false
permalink: /en/2026/12/24/hisparse-kv-registration/
translated_on: '2026-12-26'
source_sha256: cce1bb428f8e2b5012ad3bb4d248718fc3ab150ed4eacb247a98fcc231ecd461
sources:
  - title: "vLLM-Ascend #27370: merge, tests and limitations"
    url: "https://github.com/vllm-project/vllm-ascend/pull/27370"
  - title: "Merged implementation and tests"
    url: "https://github.com/vllm-project/vllm-ascend/commit/a618326e8eaf0b10411bf951ab8c924a26998efb"
  - title: "Q1 2027 KV cache management RFC"
    url: "https://github.com/vllm-project/vllm-ascend/issues/27704"
editorial_version: v2
last_modified_at: '2026-12-26'
---

Disaggregated serving works only when the receiving process knows where each KV block belongs. Merged December 23 at 11:13 Beijing time, vLLM-Ascend [#27370](https://github.com/vllm-project/vllm-ascend/pull/27370) adds limited TP4/TP2 interoperability to Qwen3.8-Flash-Next's HiSparse path. Some page layouts can prevent Decode startup even when TP sizes match: the transport registered the Indexer's kernel view.

This change concerns functionality before throughput. To plan different compute-to-capacity ratios for Prefill and Decode, start by aligning logical positions, physical storage and transport metadata. Our sources, checked through December 24 at 05:29 Beijing time, consist of merged code and contributor-reported tests; independent hardware reproduction remains outstanding.

## 1. A block has three distinct granularities

- **Logical KV block:** the runtime allocates and identifies cache blocks by request token position and tracks which are still valid.
- **Kernel view:** sparse attention consumes a tensor shape and strides; the device-side Indexer reads historical information to select the relevant Main KV entries.
- **Physical management view:** the allocator manages actual storage blocks and address relationships, providing the contract transport endpoints use to place incoming data.

The same bytes can have different granularities, and hybrid models must handle both attention history and Mamba-like recurrent state allocation and alignment. Correct kernel computation requires the appropriate elements in its tensor view; external KV handoffs require registration in the allocator's units, which the kernel tensor shape alone cannot specify.

In the PR's TP2 case the views had address strides of 32 KiB and 2 MiB; dividing 2 MiB by 32 KiB gives 64. That ratio describes address spacing, which includes any space between valid blocks, leaving 64 times the data transferred or 64 times the HBM capacity unsubstantiated without calculating useful payload separately.

![Kernel view versus physical management view]({{ '/assets/en/hisparse-kv-registration.svg' | relative_url }})

The diagram is a conceptual layout; it leaves the actual physical chip address map unspecified. Its arrows clarify ownership: the operator reads its view, whereas transport registers the physical management view. The merged code preserves the device layer-binding checks, registers the original manager view for the Indexer and uses runtime-bound views elsewhere, leaving validation and RDMA/MemFabric intact without creating a whole contiguous KV copy.

## 2. Head replicas let TP4 P and TP2 D exchange KV

Tensor parallelism (TP) distributes attention heads across ranks; KV may be replicated when their head count is smaller than the number of ranks. Both tested layouts have one KV head per rank, with two copies of each of the two heads at TP4.

| Configuration | Conceptual KV contents |
|---|---|
| TP2 | Two ranks, one distinct head each |
| TP4 | Four ranks, each head appears twice |

TP4 to TP2 can pick the matching source replica, while the reverse path sends each destination replica its corresponding head. Both paths avoid joining distinct heads into a new tensor; this example of data correspondence leaves actual rank numbering to the runtime.

Pull now accepts an integer TP ratio with compatible KV heads, and still checks context parallelism and Host page size. Mooncake's scheduler and the Push writer remain intact. Broad resharding across arbitrary TP, head counts or HBM layouts is unestablished; reported support excludes TP1 and multi-head transfers.

Functional TP4-to-TP2 transfers finally make it possible to ask whether independently sizing P and D resource pools improves costs or concurrent-request capacity. Actual hardware and KV traffic requirements still need measurement before anyone could estimate a reduction by half: the amount consumed depends on replicas, hierarchical caches, scheduling windows, concurrency and queue lengths.

## 3. A controlled experiment isolates the Indexer layout

Rather than simply show patch success, the contributor removed only the Indexer management-view change and retained unequal-TP Pull to isolate the role of TP rank mapping.

| Code and page-sizing condition | P/D configuration | Contributor-reported outcome |
|---|---|---|
| Full update, 512-token blocks | TP4→TP2 and TP2→TP4; Pull and layerwise Push | Four groups, 8/8 each, 32/32 overall |
| Without the Indexer-view change, automatic block sizing | TP2→TP2, TP4→TP2 and TP2→TP4; both transports | 48/48 combined |
| Same control, fixed 512-token blocks | Same six combinations | All six failed at Decode registration |

Automatic sizing need not produce 512: according to the contributor, the examined QSA configuration initially picked 128 tokens, then adjusted to 1,664 for TP2 and 896 for TP4 to align Mamba pages. These are effective page sizes for this test configuration; they offer no sizing recommendation for other deployments. With automatic sizing both the block counts and strides of these views happened to agree, masking the problem. Because the fixed-size experiment also failed with matched TP, the evidence rules out unequal TP as the sole explanation for failure.

The complete patch ran on one Ascend 950DT host: Qwen3.8-Flash-Next W4A8-MXFP, BF16 KV, DP1, EP enabled, MemFabric, PCP/DCP=1 at both endpoints and Decode PP=1, with MTP and prefix caching disabled. Each group exercised four sequential and four concurrent passkey requests. The contributor reports matching answers and generated token IDs against a reference, 16 associated Pull READs and 16 Push callbacks without the proxy recomputing Prefill; a separate suite passed 1,062 tests with three warnings.

The reported results support a narrow functional claim of layout interoperability in the given test configuration; the passkey task and related cases leave equivalence across arbitrary tasks an open question. The image incorporates a Core residency change and Host pool compatibility adjustment beyond the PR; Pull also logged peer-shutdown cleanup errors after responding although the process exited with status 0. The trials did not measure throughput, TTFT, TPOT or cross-host performance.

## 4. P/D planning needs measured correctness and goodput

The [earlier layerwise Push explainer]({{ '/en/2026/12/03/mooncake-hisparse-layerwise-push/' | relative_url }}) tackles link traffic saved by Prefill cache hits, and the [DCP explainer]({{ '/en/2026/12/20/dcp-packed-kv-index-remap/' | relative_url }}) covers eliminating local reorder after all-gather. Here the focus is the handoff contract itself.

Before deployment, test three stages:

1. **Layout contract:** record requested and actual allocation granularities separately and verify physical layouts, components, head replicas and kernel views layer by layer under automatic and explicit sizes. Successful startup is only the beginning; check data consistency and reject unsupported layouts.
2. **End-to-end function:** compare P/D output on controlled inputs against independent Decode, track actual external transfer or silent recomputation, and check release and shutdown separately. Expand to different lengths, concurrency and real tasks, validating new features such as prefix hits and MTP individually.
3. **Performance at matched quality:** hold the model, precision, usable KV capacity and request trace constant for equal and unequal TP. Measure P and D accelerator use separately, network bytes, waits, correct completions and goodput under both TTFT and TPOT targets; reducing Decode work or accuracy invalidates the comparison.

The public [Q1 2027 KV management RFC](https://github.com/vllm-project/vllm-ascend/issues/27704) proposes unifying non-contiguous KV layouts and avoiding implicit contiguous copies that increase peak HBM. The proposal itself has no shipped capability to demonstrate yet, but it reinforces the distinction maintainers have begun to draw between separate engineering problems: allocation, tensor views and the transport contract.

As P/D resource pools become more independent, a deployment with different TP sizes or even different accelerator types needs a transport interface grounded in model-independent physical storage and semantics. There should be room for each operator to choose the best view of its tensor data, while a stable, checkable, regression-tested handoff contract keeps the peers in agreement. Saturating the link should be the next step, after exchanging the right data.
