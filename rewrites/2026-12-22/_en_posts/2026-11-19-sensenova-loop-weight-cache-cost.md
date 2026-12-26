---
title: "Deploying SenseNova-Loop: the real bill behind 9B weights, two-pass compute and separate KV"
date: 2026-11-19T05:35:00+08:00
summary: "Official AWQ and GGUF weights are out. Break down shared weights, repeated execution, long-context caches and backend support—4-bit weights shrink parameter storage alone, and published capacity estimates stop at 256K against a 512K ceiling."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/11/19/sensenova-loop-weight-cache-cost/
translated_on: "2026-12-22"
source_sha256: "5456e8b207d97067226c1a68bc15e4910183a6d08553c128fd5f73a7260f3890"
---

Loop decouples parameter storage from execution depth: disk and VRAM hold one copy of the shared weights, while forward compute, memory traffic, and KV cache stay well above a conventional 9B model. Quantized weights get the model onto the card. Speed and long-context concurrency need their own numbers.

Following the formal release on November 17, SenseNova published official AWQ and GGUF weights on November 18. Hugging Face commit history shows the AWQ weights and MTP draft landed at 08:53 UTC, and GGUF at 09:28 UTC; at 20:52 UTC, the AWQ card updated its deployment instructions to point to a dedicated LightLLM branch. The breakdown below draws on the public model cards, commit records, and backend PR. [AWQ history](https://huggingface.co/sensenova/SenseNova-Loop-9B-AWQ/commits/main), [GGUF history](https://huggingface.co/sensenova/SenseNova-Loop-9B-GGUF/commits/main).

## 1. Separate three meanings of "size"

The release has about 9B distinct parameters and 32 physical decoder layers. The middle 24 layers, [4, 28), execute twice, so one forward pass runs 56 layer computations. The vendor also cites roughly 14.6B inference-equivalent parameters—a measure of effective compute scale rather than 14.6B stored weights or a direct latency multiplier on the same hardware. Every four layers pair three linear attention layers with one full attention layer, and the looped region uses dual-stream mHC. [Official model card](https://huggingface.co/sensenova/SenseNova-Loop-9B).

| Quantity | What Loop changes | Practical engineering impact |
| --- | --- | --- |
| Distinct weight bytes | Two executions point to the same parameters, cutting duplicate storage | Saves static VRAM; each token can still read those weights multiple times |
| Operator executions and FLOPs | Shared layers recompute in full on every forward pass | A 9B footprint leaves the latency of those extra 24 layer passes intact |
| Attention/recurrent state per visit | Two visits to the same layer receive different hidden states | Weights share cleanly; KV and recurrent state stay separate for each pass |
| Total request cost | Includes prefill, output length, draft verification, and tool waits | Faster single decode tokens may still leave total task cost unchanged |

Skip using `56/32` as a shortcut for end-to-end latency. That ratio only tracks decoder layer executions; embeddings, the vision encoder, output head, operator fusion, and scheduling scale differently.

## 2. Shared W still needs separate KV

One linear projection makes this clear: the first pass computes `K₁ = h₁Wₖ`, and the second computes `K₂ = h₂Wₖ`. Only `Wₖ` is shared. After the preceding pass, `h₂` has changed, so reusing the first pass's K/V history for the second pass produces the wrong result.

Backend code reflects the same split. [vLLM #64832](https://github.com/vllm-project/vllm/pull/64832) keeps independent attention/recurrent state for each loop visit and binds shared parameters only after weight processing. The PR also surfaces an easy startup trap: peak weight memory during loading can exceed steady-state weight memory. Sizing startup headroom strictly from the checkpoint file size invites an OOM before the first request arrives.

Under the public layer pattern, 56 visits split into 14 full-attention and 42 linear-attention visits. Allocating full-attention caches for only 8 of the 32 physical layers counts 8 instead of 14, underestimating by `(14−8)/14 ≈ 42.9%`—enough on its own to blow past a long-context concurrency budget. Dual-stream mHC adds no extra factor of two here: residual stream count, KV head count, and logical cache slots are separate quantities.

### A reproducible full-attention cache estimate

The [public Preview configuration](https://huggingface.co/sensenova/SenseNova-Loop-9B-Preview/blob/main/config.json) lists 4 KV heads and a head dimension of 256. The release model card also lists 4 KV heads; because the formal BF16 config is currently gated, the calculation below plugs in Preview's head dimension of 256, assuming the release and target backend keep both dimensions and allocate separate caches for all 14 visits. For a single 262,144-token sequence, the full-attention KV payload is:

```text
M_KV = 14 × 2(K,V) × 4(KV heads) × 256(head dim)
       × 262144(tokens) × bytes per element
```

| Cache element precision | Full-attention KV payload |
| --- | ---: |
| BF16 | 14 GiB |
| 8-bit | 7 GiB |
| 4-bit | 3.5 GiB |

These numbers cover only the raw full-attention KV payload. For capacity planning, add scales, paged allocation fragmentation, weights, recurrent/conv state for the 42 linear-attention visits, vision and MTP overhead, and runtime buffers to estimate how many concurrent sequences fit on a card.

## 3. Halving KV from 8-bit to 4-bit trims far less than half of total VRAM

The vendor's low-memory table estimates minimum GPU memory with W4 held fixed to frame a startup floor: [Official capacity notes](https://huggingface.co/sensenova/SenseNova-Loop-9B#low-memory-deployment). It presents theoretical budgets without binding them to a specific hardware, backend, and concurrency curve.

| Context | W4 + KV8 (vendor estimate) | W4 + KV4 (vendor estimate) | Total drop calculated from table |
| --- | ---: | ---: | ---: |
| 64K | About 10 GiB | About 9 GiB | About 10% |
| 128K | About 12 GiB | About 10 GiB | About 16.7% |
| 256K | About 15 GiB | About 12 GiB | About 20% |

Even when ideal KV payload drops by half, fixed memory items stay flat—so total VRAM falls by roughly 20% at 256K and only 10% at 64K. Watch the units too: the table cites roughly 4.9 **GB** for weights in decimal gigabytes, which needs conversion before adding it to GiB figures.

The published capacity points stop at 256K. The advertised 512K context ceiling still lacks published deployment measurements. Minimum memory budgets are also too thin for high-concurrency serving: larger batches amortize weights across requests, while per-sequence state and caches grow with every added stream.

## 4. Available paths and open evidence gaps

| Path | Available publicly | Still needs proof |
| --- | --- | --- |
| Official AWQ | 4-bit weights (including quantized embedding/output head) and an optional MTP draft; latest card points to LightLLM's `sensenovaloop_awq` branch and a single-card text-serving example | Independent AWQ vs. BF16 quality ablation; multimodal, KV4, and 256K behavior under this example |
| Official GGUF | Multiple quantization formats; quick start targets OpenSenseNova's llama.cpp fork with a 4096-token example context | Out-of-the-box compatibility with upstream llama.cpp; 256K or 512K deployment data |
| vLLM PR #64832 | Unquantized Preview text path, independent visit state, shared-weight handling, and correctness checks | Stable-release support for official AWQ, KV4, and multimodal paths |

Sources: [AWQ card](https://huggingface.co/sensenova/SenseNova-Loop-9B-AWQ) (revision `64bd16e`), [GGUF card](https://huggingface.co/sensenova/SenseNova-Loop-9B-GGUF) (revision `11c1210`), and [vLLM PR](https://github.com/vllm-project/vllm/pull/64832) (still open).

Two attribution traps stand out. First, the AWQ page explicitly states that its benchmark scores and BF16 examples carry over from the base model card, so post-quantization accuracy needs its own evaluation. Second, the formal release's gains over Preview come from other changes: both default to two loop passes, so the jump has nothing to do with adding another loop.

## 5. How I would benchmark real cost-effectiveness

To measure what this architecture actually delivers, run the five-step test plan below. Lock the checkpoint, backend commit, hardware, input/output lengths, and sampling settings first, then change one variable at a time:

1. **Isolate memory phases.** Record loading peak, prefill peak, and steady-state decode occupancy. Sweep 4K, 64K, 128K, and 256K, then fit the slope across points to extract real cache bytes per token instead of mistaking the reserved pool for useful payload.
2. **Isolate precision.** Compare KV8 vs. KV4 with W4 fixed, then BF16 vs. W4 at fixed KV precision, so gains from weights, cache, and backend changes stay separated. Run long-context retrieval, tool calling, and image-text quality checks alongside them.
3. **Separate latency from throughput.** Measure p50/p95 TTFT and TPOT at fixed concurrency, then hold a single latency budget to find max concurrency and qualified output tokens/s. Report single-sequence peak and saturated-card throughput separately rather than collapsing them into one speedup number.
4. **Profile repeated compute.** Capture time fractions for GEMM, attention, mHC, quantization conversion, and kernel launches, plus real HBM reads and writes. Weight sharing saves capacity; a full loop block sits between the two visits, so on-chip cache may well miss the reused weights.
5. **Toggle MTP independently.** Track acceptance rate, accepted tokens per step, and draft plus verification overhead alongside throughput. Count only final accepted tokens toward delivered throughput.

For tool-using agents, add two task-level metrics on the same task set and success criteria: **successful tasks/GPU-hour** and end-to-end time per successful task. Lower VRAM pays off when it buys more qualifying concurrency. If it stretches tail latency and drives up retries, raw tokens/s tells the wrong story.

## Conclusion

SenseNova-Loop bets on squeezing deeper computation out of fewer distinct parameters. The November 18 quantized weights and backend pointers make deployment concrete; apples-to-apples quality, throughput, and long-context runs still come next. Track four separate ledgers: **distinct weight capacity, actual execution work, per-visit cache state, and cost per successful task**. Keep them apart, and you will see whether fitting on the card turns into speed, accuracy, and more requests served.
