---
title: "MiniMax MSA2: Why Shifting the Same Record Can Make It Disappear"
date: "2026-12-08T05:25:00+08:00"
summary: "An illustrated guide to the 128K phase test, five-layer mitigation and 4 KiB main KV payloads."
section: "explainer"
label: "Sparse attention"
tags: ["MiniMax", "Long context", "Sparse attention", "KV cache"]
demo: false
permalink: "/en/2026/12/08/minimax-msa2-index-phase-blind-spots/"
translated_on: '2026-12-26'
source_sha256: 7d8123882ca821214eab5f1ca36cab71661a775a50a72d049510d39aca35b18c
sources:
  - title: "MiniMax MSA2 technical paper v1"
    url: "https://arxiv.org/html/2612.07395v1"
  - title: "Seed collaboration: Periodic Weak Spots"
    url: "https://arxiv.org/abs/2609.36322"
  - title: "Open MFlashKV implementation"
    url: "https://github.com/MiniMax-AI/MFlashKV"
editorial_version: v2
last_modified_at: '2026-12-26'
---

## The same record can disappear after a small shift

For MiniMax's compressed index, even a few tokens of displacement can change retrieval, with the question, record and 128K context length fixed. **Appendix F** of [MSA2 v1](https://arxiv.org/html/2612.07395v1#A6) uses the same large checkpoint in a controlled comparison with and without 4:1 pooling in every index layer. Mean accuracy drops from **97.2% to 68.2%** and traces a four-token cycle. The 29-point gap comes from a synthetic probe designed to expose the issue; average live M4 API regression remains unmeasured.

The technical paper appeared in arXiv's December 7 listing, with an editorial cutoff of 05:30 Beijing time on December 8. This follows the [earlier M4 architecture article]({{ '/en/2026/12/04/minimax-m4-architecture-benchmarks/' | relative_url }}); the figures come from the authors unless marked as our calculations, with no independent M4 run.

![Two data paths and why a four-token window changes the target key's neighbor]({{ '/assets/en/minimax-msa2-window-phase.svg' | relative_url }})

## 1. Index compression controls selection and main KV controls data reads

Sparse attention works like an archive: one branch selects pages and another reads their contents. MSA2's learned pooling combines four neighboring index keys per entry, scores those entries and selects up to 128 blocks of 16 tokens; the separate main branch shares a KV vector with 256 FP8 values per token, totaling 4,096 payload bytes for sixteen vectors. In later layers, the indexer looks at the residual before layer n−2's MoE and prepositions read requests alongside previous computations and expert-parallel communication. The 4 KiB figure measures the main KV payload alone, before transport headers, scale metadata and file overhead.

Three different measures need separate denominators: four-to-one pooling cuts index entries; the main branch independently cuts per-token KV relative to MSA by fourfold; and the paper's **4.48× / 8.00×** compare FP8 prefill/decode sparse-attention kernel TFLOP/s with MSA under different head configurations, leaving whole-model tokens/s and SSD bandwidth unmeasured. A separate 512K training experiment reports 68.7% less per-layer total KV communication when exchanging only mask-selected blocks, then 77.2% less remaining inter-node traffic from a hierarchical layout. These successive reductions cover different traffic sets; whole-job speedups require their own measurement.

## 2. Neighbor mixing changes with the pooling phase

For each record the synthetic probe uses four single-token fields: key, colon, value and period. By adding and removing padding at either end, researchers take 1,000 base prompts at 128K and generate **8,000 variants** at offsets 0 through 7; records, questions and lengths stay constant. Scores tend to be higher at phases 0 and 4, when the target key opens the pooling window, and fall at 2, 3, 6 and 7. Testing eight offsets spans two full cycles and helps rule out a one-off positional accident.

Fig. 28 illustrates the mechanism with one prompt and head. A target key near the front shares its window with its own value, both contributing positively. A small shift can make the preceding record's value a heavily weighted, negatively contributing neighbor instead; the example's pooled score falls from **0.603–0.660** to **0.249–0.310**. These are example scores rather than averages. Main attention can read selected data quickly but cannot retrieve a block the index omitted.

MiniMax cites [the Seed collaboration “Periodic Weak Spots”](https://arxiv.org/abs/2609.36322) on phase sensitivity in DeepSeek's compressed sparse attention, examining the related effect in its own design; the citation gives no evidence of adopting Seed's model architecture. See the [earlier Seed research survey]({{ '/en/2026/12/05/seed-research-18-months/' | relative_url }}). The authors also report a four-token cycle in Qwen3.8-Flash-Next under that model's tokenizer, so raw scores from differently tokenized probes lack a common denominator.

## 3. Five exception layers recover most misses in a distinct test

The mitigation uses a separate 800-prompt test, distinct from the 8,000 variants above. From that test, the authors pick 200 prompts and rank layers by the sum of recovered answers when unpooling that layer alone and losses when pooling it alone.

| 128K single-token key retrieval | Correct / total | Accuracy | Modeled index entries vs all pooled |
|---|---:|---:|---:|
| All 68 layers pooled | 596/800 | 74.50% | 1.00× |
| No pooling for L32, L21, L15, L28 and L26 | 747/800 | 93.38% | 1.22× |
| All 68 layers unpooled | 756/800 | 94.50% | 4.00× |

Assuming equal index widths and precision and ignoring padding, pooled cache is 68/4=17 units versus 5+63/4=20.75 with five unpooled layers: **22.1% more index entries**, still 30.5% of the all-raw count (about 3.28× smaller). It restores 151 of the 160 missing correct responses against raw retrieval, but the 200 prompts used for layer selection are also in the final tally, precluding held-out validation. The 22.1% estimate applies only to index entries; main KV, extra scoring, workspaces and service latency sit outside it. The authors report no regressions on other tests and retain all-layer compression as default; whether the five exceptions ship as deployment configuration remains unspecified.

## 4. Phase-sweep acceptance separates retrieval from I/O

Start with a paired offset sweep: fix question, underlying record and length, verify actual token offsets and test 0–7 per example. Check phases 0 and 4 agree before folding into four buckets; report the worst phase, mean and spread alongside both synthetic single-token keys and new multi-token keys, record spacing and natural agent traces. Select layers on one split, validate on independently held-out templates, record index and main KV residency separately and track index scoring, prefetch hits and tail TTFT. Capacity and latency need distinct metrics.

[MiniMax's open MFlashKV repository](https://github.com/MiniMax-AI/MFlashKV) exposes transport boundaries. The CUDA example uses GPU-side GPUNetIO with a RoCEv2 target; the public Ascend 950 example drives UDMA from AIV toward same-host CPU URMA backed by DRAM. The examples establish transport primitives, leaving a complete production M4 SSD path on that NPU and matched results against other storage systems unverified.

Budget main KV for how much data can move, and the index for moving the right data.
