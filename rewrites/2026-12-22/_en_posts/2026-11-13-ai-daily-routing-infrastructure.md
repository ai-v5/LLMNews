---
title: "AI Daily: NVIDIA Leadership Transition, Claude Manufacturing Plugin, and Inference Cache Optimizations"
date: 2026-11-13T05:39:02+08:00
summary: "NVIDIA sets up an interim CEO and Anthropic adds a manufacturing reference plugin to its official repo. SGLang pushes forward FP8 KV context parallelism and sticky session routing, while vLLM-Ascend offers a textbook case of diagnosing host overhead."
last_modified_at: "2026-12-22"
section: daily
label: "AI Daily"
tags: ["Industry", "Agents", "Inference systems", "Ascend", "Open source"]
demo: false
sources:
  - title: "Anthropic manufacturing plugin"
    url: "https://github.com/anthropics/claude-plugins-official/commit/e0ab6e51219eef74e417a0e1d89e5d53e5e763d4"
  - title: "NVIDIA CEO transition"
    url: "https://nvidianews.nvidia.com/news/nvidia-announces-ceo-transition"
  - title: "SGLang FP8 KV PCP"
    url: "https://github.com/sgl-project/sglang/pull/50096"
  - title: "SGLang FP8 KV DCP"
    url: "https://github.com/sgl-project/sglang/pull/50097"
  - title: "vLLM-Ascend ACLNN host overhead"
    url: "https://github.com/vllm-project/vllm-ascend/issues/21741"
  - title: "SGLang session routing"
    url: "https://github.com/sgl-project/sglang/pull/50180"
permalink: /en/2026/11/13/ai-daily-routing-infrastructure/
translated_on: "2026-12-22"
source_sha256: "a7e438aed052e1435d7c389718443509e95396d8f96b4a921a3886d8aff63195"
---

Today covers five public developments from **05:39 Beijing time on November 12, 2026, through 05:39 on November 13**, focused on industry, agents, and inference systems without padding the list with older model releases. All open-source PRs below remain unmerged, and performance figures come from their authors' reports.

## 1. NVIDIA announces a leadership transition; watch upcoming deliveries

Jensen Huang has resigned as NVIDIA's president, CEO, and director, effective immediately. Current CFO Colette Kress is stepping in as interim CEO alongside her existing role, and Harvey C. Jones becomes board chair. According to [NVIDIA's board announcement](https://nvidianews.nvidia.com/news/nvidia-announces-ceo-transition), the search for a permanent CEO is underway, the board expects continuity across operations, customer commitments, and the product roadmap, and the next quarterly earnings release remains scheduled for November 17.

The [original GlobeNewswire release](https://www.globenewswire.com/de/news-release/2026/11/12/3401635/0/en/nvidia-announces-ceo-transition.html) is timestamped November 12 at 08:48 ET (13:48 UTC, 21:48 Beijing time), matching the date and appointments on NVIDIA's news page.

For infrastructure procurement and system planning, focus on upcoming product deliveries, software support, and roadmap execution rather than assuming a hardware generation is delayed solely because leadership changed. The board gave an expectation of continuity, the announcement leaves out the reason for the departure, and actual execution will show up at the milestones ahead.

## 2. Claude adds a manufacturing plugin aimed at factory knowledge work

Anthropic's official plugin repository [added `claude-for-manufacturing` 1.0.0](https://github.com/anthropics/claude-plugins-official/commit/e0ab6e51219eef74e417a0e1d89e5d53e5e763d4) on November 12 at 06:06:30 UTC (14:06:30 Beijing time)—that is the commit date, separate from a later product webinar date. It packs 17 skills spanning RFQ quoting, nonconformance records and corrective action, troubleshooting, and daily production reports. The job is turning existing factory documents and system data into executable workflows, with no direct equipment control.

The vertical-plugin pitch is practical: narrow a general-purpose agent down to business processes with clear inputs, steps, and deliverables. Still, [that version's README](https://github.com/anthropics/claude-plugins-official/blob/e0ab6e51219eef74e417a0e1d89e5d53e5e763d4/plugins/claude-for-manufacturing/README.md) is blunt about what it is—a reference implementation provided as is, without active maintenance or monitoring, and every business write or outbound send requires user approval. Anyone wiring it near the shop floor will need to validate connectors, factory data quality, and safety themselves; treating it as a knowledge-work assistant is the safest fit.

## 3. SGLang advances FP8 KV context parallelism on Ascend 950

SGLang split the work into two paired PRs opened on November 12 at 11:34:57 and 11:35:19 UTC (19:34:57 and 19:35:19 Beijing time):

- [PR #50096](https://github.com/sgl-project/sglang/pull/50096) (head `1eb151f`) hooks packed FP8 KV indexing and attention into GLM-5.2's DSA prefill context parallelism (PCP) on Ascend 950.
- [PR #50097](https://github.com/sgl-project/sglang/pull/50097) (head `517bb1e`) builds decode context parallelism (DCP) on top and depends on a separate NPU operator. Each rank returns local softmax statistics for the existing cross-rank LSE merge rather than summing locally normalized outputs directly.

Both PRs were still open and unmerged at the end of the window. DCP's [Base CI](https://github.com/sgl-project/sglang/actions/runs/43239194987) hit a rate-limit gate for lower-permission contributors, skipping all subsequent build and test jobs, so neither the NPU algorithm nor the hardware path has been exercised in CI yet.

In a DCP2 run at batch 1, 64k input, and 32 output tokens, the author reports 130.106 ms with BF16 KV and 122.911 ms with C8 KV—about 7.2 ms (5.5%) faster. That number measures a single long-context request shape; production serving throughput needs its own benchmark. The PCP table also pulls from a combined branch, a different code snapshot from the split `1eb151f` commit. More broadly, KV quantization goes far beyond storage format: indexing, paging metadata, speculative verification, and cross-rank normalization all have to move together. Before deploying, check precision, operator versions, and a wider set of workloads closely.

## 4. vLLM-Ascend host overhead report: a lead, but no verified fix yet

[Issue #21741](https://github.com/vllm-project/vllm-ascend/issues/21741) (opened November 12 at 14:14:46 UTC, 22:14:46 Beijing time) documents a classic host bottleneck: on Qwen3.6 with Model Runner V2 (MRV2), speculative decoding, and ACL Graph enabled, host-side workspace/tiling work climbed while NPU kernel time held steady. Across six paired tests at 2,048 tokens and batch 4, MRV2 ran **2.59%** slower on average, yet single-run variance hit 4–5%—the noise already swamps the mean difference, making one-off runs easy to misread.

Opened two minutes later, [PR #21748](https://github.com/vllm-project/vllm-ascend/pull/21748) (unmerged, head `2756c27`) adds `ACLNN_CACHE_LIMIT` documentation, a startup hint, and tests. The author did see the descriptor cache approaching its default cap of 10,000, but raising it to 100,000 in a small A/B test showed no gain, so the PR sticks to a diagnostic hint and leaves the default untouched.

When modeling performance, separate host dispatch, device execution, and end-to-end queuing. Spotting a nearly full cache stops short of fully attributing this regression, and a separate long-context regression still needs its own investigation.

## 5. SGLang proposes pinning sessions to a DP rank to boost multi-turn cache hits

[PR #50180](https://github.com/sgl-project/sglang/pull/50180) (opened November 12 at 20:33:15 UTC, November 13 at 04:33:15 Beijing time, head `419c827`) proposes DP-affinity routing by session routing key: repeat keys return to their original rank when possible, while new keys or stale mappings fall back to request-load selection. It targets the case where each DP rank inside one engine holds an independent prefix cache and multi-turn requests miss warm entries; it adds no model capability and performs no automatic KV migration. The PR remains unmerged, blocked at a label gate that skipped subsequent tests, so CI has not finished yet.

In a single experiment across four H200s and 64 eight-turn sessions, the author reports cache-hit token share on turns 2–8 climbing from 54.1% to 83.6% (up 29.5 percentage points), cutting total runtime from 43.8 to 34.5 seconds—9.3 seconds shorter (about 21%). The trade-off is just as stark: sticky routing magnifies rank imbalance when hot sessions cluster, so aggregate hit rate improves while individual users on busy ranks can still take a tail-latency hit. For routing boundaries, parameters, and experimental limits, see [today's analysis of SGLang's sticky DP routing proposal]({{ '/en/2026/11/13/sglang-session-routing-cache/' | relative_url }}).
