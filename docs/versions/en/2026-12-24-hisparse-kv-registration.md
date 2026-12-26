---
title: "Why can an operator read a KV cache that the transport cannot register?"
date: 2026-12-24T05:29:00+08:00
summary: "A Qwen3.8-Flash-Next KV handoff fix on Ascend 950DT exposes the contract between logical blocks, kernel pages and physical blocks. Here is what the 32 KiB versus 2 MiB stride difference, 32 correct requests and a counterfactual test establish."
section: explainer
label: "Inference systems"
tags: [vLLM, HiSparse, KV Cache, Tensor Parallelism]
demo: false
permalink: /en/2026/12/24/hisparse-kv-registration/v1/
translated_on: "2026-12-24"
source_sha256: 6d681e5695b22fff07da7785d7d4fb43b642b6c72253965189b3e5c84fceeabe
sources:
  - title: "vLLM-Ascend #27370: merge, tests and limitations"
    url: "https://github.com/vllm-project/vllm-ascend/pull/27370"
  - title: "Merged implementation and tests"
    url: "https://github.com/vllm-project/vllm-ascend/commit/a618326e8eaf0b10411bf951ab8c924a26998efb"
  - title: "Q1 2027 KV cache management RFC"
    url: "https://github.com/vllm-project/vllm-ascend/issues/27704"
layout: post
lang: en
version_of: /en/2026/12/24/hisparse-kv-registration/
alternate: /2026/12/24/hisparse-kv-registration/v1/
---

**The takeaway: disaggregated prefill and decode must agree on where each KV block lives, not just on its values.** vLLM-Ascend [#27370](https://github.com/vllm-project/vllm-ascend/pull/27370), merged December 23 at 11:13 Beijing time, adds limited interoperability between TP4 and TP2 in Qwen3.8-Flash-Next's HiSparse path. The revealing part is that even when both sides have the same TP size, certain page configurations can prevent Decode from starting if the Indexer's kernel view is used instead of its transport registration view.

This is not another throughput improvement story. If Prefill and Decode are to use different compute-to-capacity ratios, their logical KV positions, storage and transport metadata must first agree. Sources checked through December 24 at 05:29 Beijing time. This is an analysis of merged code and contributor-reported tests, not an independent hardware rerun.

## 1. Three different concepts should not all be called a block

- **Logical KV block:** the runtime allocates and identifies cache blocks according to request token positions and records which blocks are still valid.
- **Kernel view:** the tensor shape and strides used by sparse attention. For instance, the device-side Indexer reads historical information to select the relevant entries in Main KV.
- **Physical management view:** the actual blocks and address relationships managed by the cache allocator. Transport endpoints need this contract to place incoming data into the appropriate storage blocks.

All three describe the same data, but they need not use the same granularity. A hybrid model also has to accommodate allocation and alignment for attention history and Mamba-like recurrent state. A kernel may compute correctly as long as it follows its own tensor view. When external KV is handed over to a different process, however, transport registration must describe the allocator's units. A kernel view's shape alone does not specify the transfer unit.

Consider the TP2 case recorded in the PR. The address strides in the two views are 32 KiB and 2 MiB. Dividing 2 MiB by 32 KiB gives 64. **That is a ratio of address strides, not 64 times the data transferred or 64 times the HBM capacity.** Strides account for the spacing between valid blocks in the layout; the useful payload length must be calculated separately.

![Kernel view versus physical management view]({{ '/assets/en/hisparse-kv-registration.svg' | relative_url }})

The diagram is a conceptual layout, not a physical chip address map. Its arrows emphasize ownership: the operator reads its intended view and the transport registers the physical management view. The merged implementation retains device layer-binding checks, keeps the original manager view for the Indexer, and uses the runtime-bound views for other device groups. This does not disable validation, rewrite the RDMA/MemFabric transport or fix the problem by making an entire contiguous copy of the KV cache.

## 2. Why can a TP4 P instance also hand off to TP2 D?

Tensor parallelism (TP) can distribute attention heads among ranks. When there are fewer KV heads than TP ranks, replicas may exist. The tested layouts have one KV head per rank; at TP4 each of the two distinct heads has two copies.

| Configuration | Conceptual KV contents |
|---|---|
| TP2 | Two ranks, one distinct head each |
| TP4 | Four ranks, each head appears twice |

Going from TP4 to TP2 can select a matching source replica. Going the other way, each destination replica needs its corresponding head. Neither requires joining multiple distinct KV heads into one new tensor. This example describes data correspondence, not actual rank numbering.

For Pull, the update relaxes matching TP size but checks an integer ratio, compatible KV head layout, context parallelism and Host page size. Existing Mooncake scheduling and the Push writer have not been rewritten. This is not a general resharder for arbitrary TP, head counts or HBM layouts: TP1 and multi-head transfers are outside the reported support.

This matters for capacity planning. Demonstrating functional TP4-to-TP2 transfer is a prerequisite for asking whether different P/D ratios are more cost-effective or handle more concurrent requests. It does not yet imply half the KV traffic or half the hardware. Replicas, hierarchical caches, scheduling windows, concurrency and queue lengths all affect resource use.

## 3. How the experiment separates the layout problem from TP

The contributor reports a comparison more informative than simply showing the patched system works: leave the unequal-TP Pull change in place, but remove only the Indexer management-view change. That isolates the question of whether the mapping between TP ranks itself is causing the problem.

| Code and page-sizing condition | P/D configuration | Contributor-reported outcome |
|---|---|---|
| Full update, 512-token blocks | TP4→TP2 and TP2→TP4; Pull and layerwise Push | Four groups, 8/8 each, 32/32 overall |
| Without the Indexer-view change, automatic block sizing | TP2→TP2, TP4→TP2 and TP2→TP4; both transports | 48/48 combined |
| Same control, fixed 512-token blocks | Same six combinations | All six failed at Decode registration |

An automatic size does not necessarily mean 512. The contributor reports that the examined QSA configuration initially selected 128 tokens, then adjusted to 1,664 at TP2 and 896 at TP4 for Mamba page alignment. These are effective sizes for a specific configuration, not recommended parameters for every deployment. Under automatic sizing the views happened to share the same block counts and strides, masking the problem. Failure under matching TP at the fixed size indicates that unequal TP is not the sole cause.

The full-patch hardware trial used one Ascend 950DT host, Qwen3.8-Flash-Next W4A8-MXFP, BF16 KV, DP1, EP enabled, MemFabric, PCP/DCP=1 on both endpoints and PP=1 on Decode. MTP and prefix caching were disabled. Each group had four sequential and four concurrent passkey requests. The contributor reports matching answers and output token IDs against a reference, 16 associated Pull READs and 16 Push callbacks, and no proxy prefill recomputation. A separate reported test suite passed 1,062 tests with three warnings.

This is functional evidence for layout interoperability, not equivalence across arbitrary tasks. The image used a Core residency change and a Host pool compatibility adjustment outside this PR. The Pull cases also logged peer-shutdown cleanup errors after responding. Exit status 0 is not evidence that cleanup was error-free. Throughput, TTFT, TPOT and cross-host performance were not measured.

## 4. What tests could inform a decision about P/D capacity ratios?

This is not the question of how many link bytes a Prefill cache hit can save (see the [earlier layerwise Push explainer]({{ '/en/2026/12/03/mooncake-hisparse-layerwise-push/' | relative_url }})), nor the problem of removing a local reorder after all-gather (see the [DCP explainer]({{ '/en/2026/12/20/dcp-packed-kv-index-remap/' | relative_url }})).

Before making a deployment decision, consider three acceptance stages:

1. **Layout contract:** record the requested and actual allocation granularities separately; check physical layouts, components, head replicas and kernel views at the layer level. Cover automatic and explicit sizes. Check data consistency and rejection of unsupported layouts, not merely successful process startup.
2. **End-to-end function:** compare P/D output against an independent Decode reference on controlled inputs, track whether external KV transfer actually happens or silently falls back to recomputation, and check release and shutdown separately. Then expand to different lengths, concurrency and real tasks; validate prefix hits, MTP and other features separately when adding them.
3. **Performance at matched quality:** compare equal and unequal TP deployments with the same model, precision, effective KV capacity and request trace. Track P and D accelerator use, network bytes, waiting, correct completions and goodput satisfying both TTFT and TPOT targets. Reducing Decode work or relaxing accuracy must not be mistaken for an improvement.

The public [Q1 2027 KV management RFC](https://github.com/vllm-project/vllm-ascend/issues/27704) proposes a unified approach to non-contiguous KV layouts and avoiding implicit contiguous copies that spike HBM usage. It shows that maintainers are treating allocation, tensor views and transport contracts as distinct engineering issues. It is still a roadmap proposal, not evidence that the proposed capabilities have shipped.

The broader lesson: as P/D resource pools decouple further and use different TP sizes or accelerator types, the transport interface should describe model-independent physical layout and semantics. Kernel views can adapt; the handoff contract needs to be stable, checkable and regression-tested. First exchange data correctly, then consider saturating the link.
