---
title: "AI Daily: Claude Duet ends its waitlist, and Google speeds up small agent decisions"
date: 2026-12-11T05:34:00+08:00
summary: "Claude Duet opens in over 150 countries, Google wires low-latency classifiers into agents, and AMD opens orders for its Kria robotics dev kit. Three open-source updates measure cache capacity, communication time, and the RL starting line separately."
last_modified_at: "2026-12-22"
section: daily
label: "AI News"
tags: [AI, Agents, Robotics, Low precision, Training]
demo: false
permalink: /en/2026/12/11/ai-daily-claude-duet-adk-kria-fp4/
translated_on: "2026-12-22"
source_sha256: "8fa3243abb7b11a7e38c25a7d60a56e2b19ff15d2b0781757bb6bc3139be3854"
sources:
  - title: "Anthropic: Claude Duet drops its waitlist"
    url: "https://claude.com/resources/articles/claude-duet-waitlist-lifted"
  - title: "Google Cloud: Decision models in ADK and benchmark results"
    url: "https://cloud.google.com/blog/topics/developers-practitioners/decision-models-in-adk"
  - title: "AMD: Kria AI Robotics Developer Platform opens for orders"
    url: "https://www.amd.com/en/blogs/2026/order-the-amd-kria-ai-robotics-developer-platform-now.html"
  - title: "SGLang: MXFP4 index-key cache at DCP1"
    url: "https://github.com/sgl-project/sglang/pull/53424"
  - title: "VeOmni: Intra-node BF16 ReduceScatter transport on Ascend"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1419"
  - title: "verl: Step 0 controls for Score Centering"
    url: "https://github.com/verl-project/verl/pull/9166"
---

Coverage window: December 10, 05:34 to December 11, 05:34, Beijing time (UTC+8). Vendor announcements keep their original site dates; PR merge times are in Beijing time.

## 1. Claude Duet ends its waitlist and opens its proactive agent to over 150 countries

On December 10, Anthropic moved Claude Duet out of research preview and dropped the waitlist. Pro, Max, Ultra, and Team subscribers in more than 150 countries now get access on the web, iOS, Android, and Mac. The European Economic Area, the UK, and Switzerland remain excluded, while Enterprise teams can apply for a private beta. Duet defaults to Claude Opus 5.5, prepares work proactively from connected email and calendars, and shares usage limits with Claude and Claude Code.

Anthropic says the release reduces interruptions before routine tasks and adds visibility and human takeover for the remote browser. Because a proactive agent acts without waiting for a fresh prompt, I would lock down three things before connecting live workflows: which connectors get read, draft, or send permissions, which actions stop for human approval, and whether audit logs trace every step afterward.

## 2. Google ADK splits routing, labeling, and scoring onto dedicated decision models

On December 10, Google Cloud shipped an experimental decision interface in ADK Python 2.16.0 covering three structured question types: Choice, Binary, and Score. A single call can ask multiple questions about the same input. Backends include Gemini Decision 1, OpenAI Decisions API, Jev, or a general LLM using structured output for prototyping.

Across 265 hand-labeled samples, Google reports 99.4% average accuracy across tasks, 205 ms median latency, and $0.027 per 1,000 calls for Gemini Decision 1. The three LLM baselines landed at 99.6%–100% accuracy, 2,813–7,239 ms median latency, and $0.86–$4.19 per 1,000 calls. On this batch, median per-decision latency dropped by roughly 14–35×, with a cost gap well over an order of magnitude. For agents that pick a queue or tool at every step, skipping free-text generation often beats switching to a faster main model. Before shipping, measure low-confidence fallbacks, class-level false acceptance and rejection rates, and tail latency—and keep explicit permission gates on high-cost actions.

## 3. AMD opens orders for the Kria robotics developer platform

On December 10, AMD opened orders for its previously announced Kria AI Robotics Developer Platform. The system pairs a Ryzen AI Embedded X199, a 16-core CPU, an integrated GPU with up to 40 compute units, an NPU rated up to 50 TOPS, and 128 GB of unified LPDDR5X memory. The carrier adds a Spartan UltraScale+ FPGA plus EtherCAT/TSN, CAN-FD, and GMSL camera interfaces, running on ROCm and ROS 2.

The appeal is straightforward: robots run inference, ingest sensor streams, and hit control-loop deadlines all at once, so putting these compute blocks in one dev kit simplifies end-to-end integration. When qualifying the platform, look past the 50 TOPS headline and stress-test camera-to-action tail latency, along with jitter, memory contention, and power draw when vision, inference, and control run concurrently.

## 4. SGLang extends Kimi's MXFP4 index cache to DCP=1: 7.6% more slots, flat decode

PR #53424 merged on December 10 at 13:42. The MXFP4 path that previously required sharding now supports DCP=1. Compression targets only index K, which DSA uses to pick historical positions, leaving the main attention KV outside its scope.

On 8×MI355X running Kimi-K3.1-Pro (TP8), the author measured rank 0's target-model KV pool growing from 1,491,904 to 1,605,056 token slots (+7.6%), freeing extra room for context and concurrency. With the monolithic path turned off, decode speed at concurrency 4 stayed flat: median ITL held at 2.93 ms for random 4K inputs and 1K outputs, and 16K/1K output throughput at the same concurrency moved from 593.5 to 593.1 tok/s. This DCP1 path does not support HiCache or prefill/decode disaggregation. Since the memory savings primarily buy slots, turning that 7.6% headroom into serving throughput means measuring max admitted concurrency under a fixed tail-latency target, alongside long-context quality and time to first token.

## 5. VeOmni switches precision by bucket on Ascend: BF16 for large, FP32 for small

PR #1419 merged on December 10 at 12:12. Off by default, the feature covers eligible single-node HCCL shard groups. When enabled, it splits traffic at a default threshold of 64 MiB of padded FP32 input per rank: smaller buckets stay on native FP32 ReduceScatter, while larger ones exchange BF16 shards and accumulate into FP32 output.

In the author's eight-device A3 microbenchmark, the 64 MiB bucket dropped from 0.489 ms to 0.378 ms (about −23%). Scratch allocation fell by 64 MiB/rank relative to the initial BF16 version, though it still adds 64 MiB/rank over native. That 23% single-bucket drop shrinks sharply at the step level: in a small test on a randomly initialized four-layer Qwen3-MoE (EP2 × expert FSDP4), median step time ran 0.2% and 4.6% lower than native across two trials, with roughly 56 MiB/rank higher incremental peak memory. These figures cover node-local runs; for formal sign-off, break out dense and expert buckets separately, track size distributions, exposed critical-path time, per-device peak memory, and update parity, and verify multi-node behavior and long-run convergence separately.

## 6. verl fills in the Step 0 RL baseline: identical Pass@32, wide gap in single-sample accuracy

PR #9166 merged on December 10 at 17:47, adding offline measurements and updating the 32K AIME plot for Score Centering. On 8×H100, the contributor ran offline Step 0 evaluations of the same Qwen3-30B-A3B-Base across all 90 AIME 2024–2026 problems × 32 samples (2,880 trajectories per stack):

| Inference stack | Pass@32 | Mean@32 (correct samples) | Maj@32 |
| --- | --- | --- | --- |
| FP8_BLOCK W8A8 + BF16 KV (TP4/EP4) | 37.78% | 9.27% (267) | 18.33% |
| MXFP4A16 W4A16 + calibrated FP8 KV (TP4) | 37.78% | 7.81% (225) | 12.59% |

Both stacks hit the exact same Pass@32 (at least one correct response in 32), yet Mean@32 differed by 42 correct samples and Maj@32 separated by 5.74 percentage points. Looking only at whether one of 32 attempts lands hides how far apart the usable positive samples are before training starts. When comparing low-precision RL stacks, measure each stack's own Step 0 first and report output lengths alongside truncation rates. Because these two configurations changed weight, activation, and KV precision together with parallelism, the numbers reflect end-to-end stack behavior.
