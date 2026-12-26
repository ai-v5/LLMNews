---
title: "The cost of deploying SenseNova-Loop: 9B weights, deeper computation and separate KV state"
date: 2026-11-19T05:35:00+08:00
summary: "Official AWQ and GGUF weights are out. Shared parameters, repeated execution, long-context caches and backend support explain why 4-bit weights do not imply 4-bit execution throughout, and why a 512K limit is not a 512K deployment measurement."
section: explainer
label: "Model deployment and caching"
tags: ["SenseNova", "Looped models", "KV cache", "Quantization", "Inference performance"]
demo: false
sources:
  - title: "Official SenseNova-Loop model card"
    url: "https://huggingface.co/sensenova/SenseNova-Loop-9B"
  - title: "Official AWQ model card and commit history"
    url: "https://huggingface.co/sensenova/SenseNova-Loop-9B-AWQ/commits/main"
  - title: "Official GGUF model card"
    url: "https://huggingface.co/sensenova/SenseNova-Loop-9B-GGUF"
  - title: "Native vLLM support PR"
    url: "https://github.com/vllm-project/vllm/pull/64832"
permalink: /en/2026/11/19/sensenova-loop-weight-cache-cost/v1/
translated_on: "2026-12-03"
source_sha256: f03b9a2355d351312b7f38e910a52e786d777eb8385b351244beed80d60a8bf0
layout: post
lang: en
version_of: /en/2026/11/19/sensenova-loop-weight-cache-cost/
alternate: /2026/11/19/sensenova-loop-weight-cache-cost/v1/
---

**Loop decouples parameter storage from execution depth. Compute, memory traffic and cache usage do not automatically fall to the levels of a conventional 9B model.** Low-precision weights help the model fit into device memory. Whether it runs faster and sustains concurrency at long contexts are separate questions.

The new event is the **November 18 release of official AWQ and GGUF weights**, following the formal model launch on the 17th. Hugging Face history shows the AWQ weights and MTP draft were added at 08:53 UTC on the 18th, and GGUF at 09:28 UTC. At 20:52 UTC, the AWQ card directed users to a dedicated LightLLM branch. Our sources are the public model cards, commit records and backend PR. We did not run the model or measure throughput. [AWQ history](https://huggingface.co/sensenova/SenseNova-Loop-9B-AWQ/commits/main), [GGUF history](https://huggingface.co/sensenova/SenseNova-Loop-9B-GGUF/commits/main).

## 1. Three meanings of model size

The release has about 9B distinct parameters and 32 physical decoder layers. The middle 24 layers, [4, 28), execute twice, so one forward pass makes 56 layer visits. The vendor also gives an inference-equivalent parameter count of about 14.6B. This does not represent 14.6B distinct weights or specify a latency ratio on the same hardware. Each group of four layers contains three linear attention layers and one full attention layer. The looped region also uses dual-stream mHC. [Official model card](https://huggingface.co/sensenova/SenseNova-Loop-9B).

| Quantity | What Loop changes | Unwarranted inference |
| --- | --- | --- |
| Distinct weight bytes | Two executions can point to the same parameters, reducing duplicate storage | Those parameters are read only once per token |
| Actual operator executions and FLOPs | The shared layers still execute again | 9B parameters guarantee conventional 9B latency |
| Attention/recurrent state per visit | Different visits to the same layer receive different hidden states | Weight sharing allows both visits' KV to be merged |
| Cost of an entire request | Also includes prefill, output length, draft verification and tool waits | Faster individual decode tokens guarantee a cheaper task |

This is an architectural analysis, not an additional performance measurement. In particular, 56/32 cannot be used directly as an end-to-end time multiplier. Embeddings, the vision encoder, output head, operator fusion and scheduling do not scale in that ratio.

## 2. Why shared W does not imply shared KV

Consider one layer's linear projection. The key on the first pass is `K₁ = h₁Wₖ` and on the second it is `K₂ = h₂Wₖ`. The shared quantity is `Wₖ`. After the preceding pass, `h₂` generally differs. A single history of K/V cannot replace the state of both logical visits.

There is implementation evidence as well. [vLLM #64832](https://github.com/vllm-project/vllm/pull/64832) explicitly preserves independent attention/recurrent state for each loop visit and binds shared parameters only after weight processing. An important engineering consequence of this implementation is that **peak weight memory during loading can exceed steady-state weight memory**. Using model file size to predict startup success misses this distinction.

The public layer pattern implies 14 full-attention and 42 linear-attention visits out of 56. Allocating full-attention caches for only 8 of the 32 physical layers would count 8 in place of 14, an underestimate of `(14−8)/14 ≈ 42.9%`. Dual-stream mHC does not introduce a further factor of two here. Residual streams, KV heads and logical cache slots are different quantities.

### A reproducible capacity estimate with explicit assumptions

The [public Preview configuration](https://huggingface.co/sensenova/SenseNova-Loop-9B-Preview/blob/main/config.json) specifies 4 KV heads and a head dimension of 256. The release card also lists 4 KV heads, but our head dimension comes from Preview. **If the release and target backend retain those dimensions and allocate independently for 14 visits**, the full-attention cache payload for one 262,144-token sequence is:

```text
M_KV = 14 × 2(K,V) × 4(KV heads) × 256(head dim)
       × 262144(tokens) × bytes per element
```

| Cache element precision | Conditional full-attention KV payload |
| --- | ---: |
| BF16 | 14 GiB |
| 8-bit | 7 GiB |
| 4-bit | 3.5 GiB |

Excluded are scales, paged allocation fragmentation, weights, recurrent/conv state for 42 linear attention visits, vision and MTP overhead, and runtime buffers. This is not a capacity measurement on a release backend and cannot determine how many concurrent sequences a card can serve. We did not obtain the gated release BF16 configuration and therefore retain the assumption about Preview's dimensions.

## 3. Moving KV from 8-bit to 4-bit does not halve total memory

The vendor's low-memory table gives **estimated minimum GPU memory with W4 held fixed**. It is not a measured curve with fixed hardware, backend and concurrency. [Official capacity notes](https://huggingface.co/sensenova/SenseNova-Loop-9B#low-memory-deployment).

| Context | W4 + KV8, vendor estimate | W4 + KV4, vendor estimate | Total reduction calculated from table |
| --- | ---: | ---: | ---: |
| 64K | About 10 GiB | About 9 GiB | About 10% |
| 128K | About 12 GiB | About 10 GiB | About 16.7% |
| 256K | About 15 GiB | About 12 GiB | About 20% |

Total memory includes items that stay the same when KV bit width halves. Even if the ideal KV payload halves, total memory falls by only a fraction. The table's weight size of about 4.9 **GB** also requires conversion before using it as GiB.

The capacity points stop at 256K. The model's stated 512K context limit is not a 512K deployment measurement. The minimum budgets are likewise insufficient to specify a highly concurrent service. Larger batches amortize weights while per-sequence state and caches still grow.

## 4. Available paths and the evidence for each

| Path | Current public evidence | What remains unproven |
| --- | --- | --- |
| Official AWQ | 4-bit weights including quantized embedding/output head and an optional MTP draft. The latest card points to LightLLM's `sensenovaloop_awq` branch and a single-card text-serving example | An independent AWQ versus BF16 quality ablation, or multimodal, KV4 or 256K performance with this example |
| Official GGUF | Multiple quantization formats. The quick start specifies OpenSenseNova's llama.cpp fork and a 4096 context | Out-of-box compatibility with arbitrary upstream versions, or a 256K or 512K measurement |
| vLLM PR #64832 | Unquantized Preview text path, independent visit state, shared-weight handling and several correctness checks | Stable-release support for the official AWQ, KV4 and multimodal paths |

Sources: [AWQ card](https://huggingface.co/sensenova/SenseNova-Loop-9B-AWQ), [GGUF card](https://huggingface.co/sensenova/SenseNova-Loop-9B-GGUF), [vLLM PR](https://github.com/vllm-project/vllm/pull/64832). The revisions we read were `64bd16e` for AWQ and `11c1210` for GGUF. The vLLM PR remained open.

The AWQ page explicitly inherits its displayed benchmark scores and BF16 examples from the base model card. Those scores cannot show unchanged quality after quantization. Likewise, improvements in the release over Preview are not an ablation of an extra loop. Both default to two passes.

## 5. How to test cost effectiveness

The following is a proposed experiment. Hold the checkpoint, backend commit, hardware, input and output lengths, and sampling configuration fixed, then vary one factor at a time:

1. **Separate memory phases.** Record loading peak, prefill peak and steady-state decode occupancy. Group 4K, 64K, 128K and 256K runs and estimate cache bytes per token from the slope across points. Reserved pool size alone does not measure useful payload.
2. **Isolate precision.** Compare KV8/KV4 with W4 fixed, then compare BF16/W4 at fixed KV precision. Otherwise the effects of weights, cache and backend changes are inseparable. Run long-context retrieval, tool calling and image-text quality tests alongside them.
3. **Separate latency and throughput.** At fixed concurrency measure p50/p95 TTFT and TPOT, then find maximum concurrency and accepted output tokens/s at the same latency threshold. Single-sequence peak and saturated-card throughput require separate speedup figures.
4. **Measure repeated work.** Record time fractions for GEMM, attention, mHC, quantization conversion and launches, as well as actual HBM reads and writes. Weight sharing saves capacity. An entire loop block separates visits, so assuming all weights remain in on-chip cache is unjustified.
5. **Toggle MTP separately.** Alongside throughput, record acceptance rate, accepted tokens per step, and draft and verification cost. Count only final accepted tokens toward delivered throughput.

For agents using tools, add **successful tasks/GPU-hour** and end-to-end time per successful task with the same task set and success criteria. Memory savings that increase concurrency within service limits have practical value. If they increase tail latency or failed retries, tokens/s alone can mislead.

## Conclusion

SenseNova-Loop seeks to support deeper computation with fewer distinct parameters. The November 18 quantized weights and backend guidance make the deployment paths more concrete. Comparable quality, throughput and long-context experiments remain necessary. Keep four accounts separately: **distinct weight capacity, actual execution work, per-visit cache state and cost per successful task**. Together they show whether fitting into memory translates into speed, accuracy and more requests served.
