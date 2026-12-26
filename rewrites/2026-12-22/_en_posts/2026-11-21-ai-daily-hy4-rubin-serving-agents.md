---
title: "AI Daily: Hy4 Opens Full Weights, TensorRT-LLM Adds Rubin, and Agent Runtimes Improve State Management"
permalink: /en/2026/11/21/ai-daily-hy4-rubin-serving-agents/
date: 2026-11-21T05:32:00+08:00
summary: "Five new developments: BF16, FP8, and Base weights for Hy4; a Rubin preview and backend migration in TensorRT-LLM 1.3; remote execution, thread state, and prompt-cache updates in Codex CLI and Hermes; and a medicinal chemistry reasoning benchmark from OpenAI."
last_modified_at: "2026-12-22"
section: daily
label: "AI news"
tags: ["Open-weight models", "Rubin", "Inference systems", "Agents", "Performance engineering"]
demo: false
sources:
  - title: "Tencent Hy4 official model card"
    url: "https://huggingface.co/tencent/Hy4"
  - title: "TensorRT-LLM v1.3.0"
    url: "https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0"
  - title: "Codex CLI 0.171.0"
    url: "https://github.com/openai/codex/releases/tag/rust-v0.171.0"
  - title: "Hermes Agent v0.23.3"
    url: "https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.3"
  - title: "OpenAI MedChemBench announcement"
    url: "https://openai.com/index/introducing-medchembench/"
translated_on: "2026-12-22"
source_sha256: "c41fbb7edb474a121e933acf4d91bc442ee8701192c27ae2a94f321b2a07274a"
---

Today's thread is straightforward: large-model competition comes down to three practical engineering pieces—weights you can pull and run yourself, low-precision paths that actually save bandwidth, and agent infrastructure that keeps its state intact over long runs. The five items below cover the 24 hours ending 05:32 Beijing time on November 21, 2026; GitHub releases are timed by their `published_at` timestamp.

## 1. Hy4 opens full weights: a new testbed for long-context speculative decoding

On November 20 (Beijing time), Tencent released the full weights for Hy4, Hy4-FP8, and Hy4-base, distinct from the previously launched API and Hy4 flash. The three official repositories recorded commit timestamps of 11:05:49, 11:05:53, and 11:05:54 that day; those are repository update times. The models ship under the Tencent Hy License rather than Apache 2.0, so review the terms before production use or redistribution. [Official model card](https://huggingface.co/tencent/Hy4) · [FP8 weights](https://huggingface.co/tencent/Hy4-FP8) · [Base weights](https://huggingface.co/tencent/Hy4-base)

For sizing, the language backbone has 770B total parameters with 49B active per token, paired with a vision encoder and a 3.3B DFly2 draft model. Keep the two budgets separate: use the 49B active count to estimate compute, and plan memory capacity around the full 770B weights. Base is a pretrained checkpoint meant for continued training or fine-tuning; pick the instruction-tuned Hy4 for chat.

The standout design choice is that DFly2 reuses the main model's corresponding layer KV and sparse indices. According to the model card, each draft layer reads about 2K positions selected by the indexer, avoiding a separate draft KV store, and under disaggregated PD the draft model skips prefill. That makes it a useful reference for measuring the real incremental cost of long-context speculative decoding—though the 3.3B draft weights and forward passes still carry overhead. Current tooling has clear limits as well: SGLang's DFly2 deployment path supports neither P/D disaggregation nor context parallelism, and while weights can run in FP8, KV must stay in BF16. [SGLang deployment notes](https://docs.sglang.io/cookbook/autoregressive/Tencent/Hy4) · [DFly2 and deployment notes](https://huggingface.co/tencent/Hy4#dfly2-for-speculative-decoding)

These specs and design details come from the model card. To evaluate the release properly, I would hold hardware, input/output lengths, and concurrency fixed, run two pairs of comparisons—BF16 against FP8, and drafting on against drafting off—and track accuracy, acceptance rate, per-request latency, and per-card throughput.

## 2. TensorRT-LLM 1.3: Rubin preview arrives as the legacy backend exits

NVIDIA released TensorRT-LLM v1.3.0 at 10:45 Beijing time on November 20. It introduces preview support for Rubin SM107, validated on Vera Rubin, and lists model support including DeepSeek-V4 and Kimi K3. The release also removes the TensorRT backend and the old C++ Executor/runtime APIs, making PyTorch the sole backend—legacy workflows built around `trtllm-build` will need to be migrated. [Official release](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)

Several concrete low-precision additions stand out: Rubin NVFP4 MoE defaults to uGPU locality to keep memory accesses local to each GPU die where possible; new MXFP8 W8A8 linear/MoE and DSA FP4/FP8 decode kernels arrive; and Marlin adds an NVFP4 W4A16 low-precision weight path for Hopper and Ada.

Where the speedup comes from depends on the hardware and operator path. Native FP4 multiply throughput lives on platforms with FP4 units, while Hopper and Ada take Marlin's W4A16 low-precision weight path. To see actual gains and accuracy trade-offs on your own model, inspect weight storage, activation precision, the operator backend actually selected, HBM traffic, and model quality one by one.

For RL workloads, the release adds Router Replay to return per-token expert routing alongside in-flight weight updates. Those interfaces wire up the training-to-inference boundary; any convergence or throughput gains still need to be measured in real RL runs.

I would not swap this major release straight into production—cut a dedicated regression branch instead. Rubin remains in preview, and the release notes still list known issues across certain NVFP4, disaggregated PD, and FP8 KV configurations. Bundle quality, stability, post-migration config consistency, and performance into a single evaluation pass.

## 3. Codex CLI 0.171: remote execution and subagent state share one workbench

Codex CLI shipped stable release rust-v0.171.0 at 08:44:47 Beijing time on November 20. The terminal workbench is now on by default, placing documents, images, and subagent records next to the main conversation. A new `codex exec --remote <ADDR>` flag starts or resumes noninteractive sessions on an existing app server, backed by a remote-control entry point inside the terminal. The model catalog also adds GPT-6.2 Sol and Astra. [Official release](https://github.com/openai/codex/releases/tag/rust-v0.171.0)

More useful than the UI layout are four underlying state fixes:
- Switching or resuming sessions keeps drafts, queued inputs, and interrupted inputs tied to their original threads.
- Changing the working directory preserves permission settings.
- Late completion events from a previous turn can no longer cancel approval in a new turn.
- Steering work mid-flight preserves the cumulative diff from earlier edits.

Concurrent worker count is only one metric for multi-agent tools. Day to day, usability comes down to tracing who changed what, knowing which thread owns each input, and stopping stale task events from polluting active context. This release strengthens the control plane and observability; whether adding more subagents raises accuracy still depends on task orchestration. On remote hosts, keep access controls and security boundaries configured independently.

## 4. Hermes Agent 0.23.3: prompt-cache lifetime becomes an explicit mechanism

GitHub published Hermes Agent v0.23.3 at 08:34:38 Beijing time on November 20 (converted from UTC `published_at`; the release body lists November 19). The release rolls a large batch of changes since the previous tag into a stable cut, with fully consolidated notes slated for v0.24.0. [Official release](https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.3)

The most notable engineering piece is explicit prompt-cache lifetime management: cache warming during long tool calls, compacting idle sessions before the one-hour cache expires, and defaulting `cache_ttl` to automatic selection. Alongside it sit two context-management defaults: archiving tool results removed during compaction and enabling proactive tool-result pruning.

Long-running agent spend depends on model pricing, tool waits, idle gaps, cache hits, and context compaction together. Because warming consumes resources and compaction can discard useful task details, the default settings are not automatically the cheapest. I would compare four metrics: cost per successful task, fraction of tokens served from cache, resumption latency, and retrieval accuracy for archived details.

Watch the delivery channels as well: CLI, Store, container, and installer desktop builds ship on different schedules. After spotting a new GitHub tag, verify directly on the target client that the build you run actually includes those changes.

## 5. OpenAI releases MedChemBench: four scorable stages for medicinal chemistry reasoning

On November 20 (the original announcement gives a date only), the [OpenAI announcement](https://openai.com/index/introducing-medchembench/) introduced MedChemBench. It splits 99 questions drawn from public research into four stages: structure recognition, evidence reasoning, candidate ranking, and property prediction. At the vendor-reported xhigh setting, GPT-6.2 Astra scored 84.5% of available points, compared with 83.3% for GPT-6 Astra. Both figures reflect cumulative partial-credit scores across grading points on public literature tasks, separate from whole-question accuracy or real-world drug discovery success rates.

Splitting the benchmark this way exposes failure modes directly: you can see whether a model slips on reading a figure, explaining a known experiment, or predicting a new outcome. Because the questions come from published literature, the scores measure retrospective performance; judging performance on unseen future experiments requires prospective validation.

## Today's assessment

In priority order, I would look at the Hy4 weights and TensorRT-LLM 1.3 first, then move to the two agent runtime updates. The first pair shapes new models and execution paths; the second tackles state, caching, and remote control during long-lived runs.

Taken together, these five updates point to the same engineering math: deployment cost does not drop just because weights are open, peak arithmetic depends on the operator your hardware actually executes, and concurrent subagents stay reliable only with state tracking and recovery underneath. Keep acceptance metrics anchored on cost, throughput, latency, and fault recovery at a fixed quality target.
