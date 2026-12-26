---
title: "AI Daily | Remote SSDs hold KV, and reordering ranks cuts step time 12.3% on 128 NPUs"
date: "2026-12-08T05:30:00+08:00"
summary: "CENT$ prices the throughput and tail-latency trade-off of SSD-backed remote KV, alongside Ascend rank placement, SGLang KV reads, a Kimi INT4 regression, vLLM draft temperature, and a P/D proxy update."
last_modified_at: "2026-12-22"
section: "daily"
label: "AI News"
tags: ["KV cache", "Distributed training", "Inference", "MoE"]
demo: false
permalink: "/en/2026/12/08/ai-daily-remote-kv-rank-order-draft-temperature/"
translated_on: "2026-12-22"
source_sha256: "7614c447afc44e6b4bed981d2451f109a4f8a9f8caab7cf5cef5d27f25dd8927"
sources:
  - title: "CENT$ remote KV paper v1"
    url: "https://arxiv.org/html/2612.07902v1"
  - title: "The Rank-Provenance Gap v1"
    url: "https://arxiv.org/html/2612.06664v1"
  - title: "SGLang: NVLink-C2C page copies"
    url: "https://github.com/sgl-project/sglang/pull/55753"
  - title: "SGLang: gfx950 INT4 MoE"
    url: "https://github.com/sgl-project/sglang/pull/55953"
  - title: "vLLM: draft temperature scale"
    url: "https://github.com/vllm-project/vllm/pull/72219"
  - title: "vLLM Ascend: P/D example proxy"
    url: "https://github.com/vllm-project/vllm-ascend/pull/24911"
---

This issue covers roughly the 24 hours leading up to 05:30 Beijing time on December 8. Papers carry their arXiv listing date and code entries carry their merge timestamp and target branch; figures come from the linked papers, PRs, and calculations noted below.

## 1. Remote SSDs hold KV: 82.7%–95.2% throughput kept, about 71% off pool parts

Listed on arXiv on December 7. Backing remote KV with SSDs trims about 70% (roughly 71%) off remote-pool component cost, at the expense of slower tail TTFT. [CENT$](https://arxiv.org/html/2612.07902v1) keeps all four CXL hybrid devices on the storage side (8 TB of SSD for KV, 128 GB of device DRAM for staging), so compute GPUs stay off the CXL fabric. The data path is straightforward: the storage side stages a window into device DRAM, transfers it into GPU HBM over GPUDirect RDMA, and frees the staging slot once the local send completes.

Across two compute nodes with eight H200s running Qwen3-Coder-30B-A3B, the authors replay Opus 4.5 and Kimi-K2 coding-agent traces. Compared with 1.5 TB of remote DRAM, combined input-plus-output throughput stays at 82.7% and 95.2%, while P99 TTFT stretches by 20.61% and 16.90%. That trade-off fits async or batch coding agents well; if your workload enforces tight interactive P99 latency, keep a close eye on that extra 17%–21%.

Read the cost math closely: assuming $5,000 per controller, remote-pool components run roughly $31K versus $108K. Those figures cover the remote-pool hardware under the two tested configurations, so whole-system TCO and equal-capacity quotes need a separate tally; the paper's other "roughly one-tenth" phrasing reflects the component subtotal with controllers left out. Its CMX comparison also runs on a CPU/SPDK software emulator, so leave room for real-hardware differences before reading it as a BlueField-4 number.

## 2. Reordering ranks cuts step time 12.3% on the same 128 NPUs

Listed on arXiv on December 7. Without swapping a single node, changing rank placement speeds up GRPO training meaningfully. [The Rank-Provenance Gap](https://arxiv.org/html/2612.06664v1#S5) compares three orders on 16 hosts and 128 Ascend 910C dies with nodes and bucketed refit fixed: mean step time drops from 178.65 seconds for historical lexical IP order, to 161.19 seconds for uniform order, down to 156.70 seconds for chassis-contiguous ranks. At fixed work, the chassis-contiguous layout trims step time by 12.3% and lifts nominal step rate by about 14.0%.

Two of those orders trigger the same four chassis crossings under the circular-neighbor metric and still diverge in step time. That count reflects host ordering alone; actual HCCL link behavior has to be checked separately. Because the experiment lacks a control that replays the original order through the same override path, treat the numbers as specific to this layout and measure a baseline before applying them to other EP/TP configurations.

In production, I would add one cheap check: right after process-group initialization, export the real rank-to-device-to-chassis mapping alongside actual collective-group membership, then verify both again after restart.

## 3. SGLang widens parallel KV reads on GB300; short suffixes see the win

Merged to main at 00:33 Beijing time on December 8. [SGLang #55753](https://github.com/sgl-project/sglang/pull/55753) bumps NVFP4 HiCache page-row copies on NVLink-C2C hosts from two CTAs to eight, keeping two on the non-C2C CUDA path. With all four GB300 GPUs reading from host simultaneously, per-GPU bandwidth climbs from roughly 78 to 173 GB/s.

At the request level, gains cluster on long cached prefixes paired with short new inputs: with a 64K cached prefix, eight concurrent requests, and 128 new input tokens, median TTFT drops from 188.5 to 170.5 ms (18 ms faster). Expanding the new suffix to 16K leaves TTFT nearly flat, and device cache hits hold steady. More than doubling copy bandwidth only translates end to end in proportion to how much time host loads occupy on the TTFT critical path.

## 4. Kimi W4A16 regression: reading a packed byte twice skewed Triton layout selection

Merged to the SGLang AMD branch at 18:48 Beijing time on December 7. A sharp throughput drop after moving to Triton 3.9 traces back to how the kernel reads packed weights. [SGLang #55953](https://github.com/sgl-project/sglang/pull/55953) updates the gfx950 INT4 MoE kernel to load each packed byte once before unpacking both nibbles, and adds tuning for tested shapes covering Kimi-K2.5 and K2.6. Per the author's investigation, the earlier expression pushed Triton 3.8 and 3.9 into different memory layouts.

In a synthetic K2.6 run on four MI355Xs at concurrency 32 with 8K input / 1K output, output throughput on the W4A16 INT4 path plunged from 430.5 tok/s on Triton 3.8 to 130.1 tok/s on 3.9. Applying the full fix on 3.9 (single-byte load unpacking plus shape tuning) restores it to 505.6 tok/s, well ahead of 3.8. The authors also checked main separately; for now the patch sits on the AMD branch, so teams tracking stable releases should watch upcoming merges and release notes.

## 5. vLLM adds draft temperature scaling and aligns verification with it

Merged to main at 00:02 Beijing time on December 8. [vLLM #72219](https://github.com/vllm-project/vllm/pull/72219) adds `draft_temperature_scale`. Target sampling temperature stays untouched, while the draft proposal temperature and the proposal probabilities used in rejection sampling move together to stay consistent. Setting the scale to zero selects greedy drafting; positive values clamp very small temperatures.

In the earlier patch's eight SPEED-Bench configurations, conversation-mean acceptance length rose 3.27–13.09%. That figure tracks acceptance length; before rolling it out, benchmark per-step draft cost, verification time, and final output rate separately to confirm higher acceptance turns into a real end-to-end speedup.

## 6. Ascend P/D proxy update: ~10× faster in a mock, +2.62% on a real model

Merged to the v0.34.0 release branch at 19:47 Beijing time on December 7. [vLLM Ascend #24911](https://github.com/vllm-project/vllm-ascend/pull/24911) makes two changes: it eliminates one deep copy of long prompts and bumps the example proxy's default worker count to four.

At 64K prompt length and concurrency 128, the mock backend jumps from 9.37 to 95.86 requests/s—about 10× faster—though that harness only covers HTTP, callbacks, and SSE forwarding. On the same A3 layerwise P/D backend serving DeepSeek-V4-Flash-0731-W8A8 (fixed warm prefix, 32 concurrent clients, two-run mean), output throughput moves from 428.45 to 439.68 tok/s, up 2.62%. That reflects the combined effect of fewer copies and four worker processes. When deploying, I would check the changed default and callback ports first—that matters far more than the 10× mock headline.

Separate illustrated explainer: [Why MiniMax MSA2 can miss the same record after shifting it a few tokens]({{ '/en/2026/12/08/minimax-msa2-index-phase-blind-spots/' | relative_url }}).
