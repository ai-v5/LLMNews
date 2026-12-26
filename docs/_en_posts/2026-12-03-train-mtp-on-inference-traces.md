---
layout: post
title: "How to Train a Better Drafter Without Changing the Main Model"
date: 2026-12-03T09:11:00+08:00
summary: "Use finalized inference traces to tune MTP, DSpark, or DFly. Public evidence shows when longer accepted prefixes translate into better serving throughput."
section: explainer
label: "Inference systems"
tags: [Speculative decoding, MTP, DSpark, DFly2, Inference traces]
demo: false
permalink: /en/2026/12/03/train-mtp-on-inference-traces/
translated_on: '2026-12-26'
source_sha256: f2efd1dce9d6cc1a0d6c0bffb1ff26ceb980c645332f0a925accc0e7b4e51c04
sources:
  - title: "Exact speculative decoding"
    url: "https://arxiv.org/abs/2211.17192"
  - title: "FastMTP: frozen-verifier comparison on MiMo"
    url: "https://arxiv.org/html/2509.18362"
  - title: "Aurora: adapting to request streams and rejected-branch ablations"
    url: "https://arxiv.org/html/2602.06932v4"
  - title: "AngelSpec: native MTP training and DFly"
    url: "https://arxiv.org/html/2607.25852v1"
  - title: "DeepSeek DSpark: semi-autoregressive drafting and scheduling"
    url: "https://arxiv.org/html/2607.05147v1"
  - title: "Tencent DFly2: reuse of target sparsity and KV"
    url: "https://arxiv.org/html/2611.34776v1"
  - title: "DeepSeek-V4.1-Flash-1017 checkpoint configuration"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json"
  - title: "Inferact and Red Hat: release of the Kimi K3.1 Pro drafter"
    url: "https://vllm.ai/blog/2026-12-01-inferact-redhat-speculative-decoding"
  - title: "Kimi K3.1 Pro DSpark acceptance by position"
    url: "https://huggingface.co/Inferact/Kimi-K3.1-Pro-DSpark"
  - title: "vLLM Speculators: native MTP guide"
    url: "https://docs.vllm.ai/projects/speculators/en/stable/user_guide/algorithms/mtp/"
  - title: "Speculators: training from token trajectories"
    url: "https://docs.vllm.ai/projects/speculators/en/latest/user_guide/tutorials/train/"
  - title: "DistillSpec: on-policy distillation"
    url: "https://arxiv.org/abs/2310.08461"
  - title: "Acceptance-aware training objectives"
    url: "https://arxiv.org/html/2609.24150v1"
  - title: "vLLM: wider specialized verification for Kimi"
    url: "https://github.com/vllm-project/vllm/pull/69998"
  - title: "vLLM: within-request n-gram lookup"
    url: "https://docs.vllm.ai/en/stable/features/speculative_decoding/n_gram/"
editorial_version: v2
last_modified_at: '2026-12-26'
---


**You can leave the target model untouched.** Turn the continuations it already emits into training examples, replay them later with the same frozen target to recover intermediate states, and update only the MTP, DSpark, or DFly drafter. Start there. If the drafter cannot see distant evidence, change what it reads. If accepted prefixes are already long, verification or queuing may be the actual bottleneck.

*Sources checked through December 3, 2026. This article uses public papers, documentation, and model cards. Diagrams are illustrative; budgets and thresholds are examples. It uses no actual user requests, production records, or nonpublic data and reports no new hardware measurements.*

Related: [MTP, DSpark, DFly2, and the 32-token threshold]({{ '/en/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }}). That article covers architecture and hardware limits. This one focuses on turning existing traffic into drafter training data.

## 1. Nail down what accepted length means

A drafter proposes K tokens. The target checks them, and draft acceptance stops at the first rejection. Let A be the number of consecutive draft tokens accepted in that round and Sᵢ = P(A ≥ i). Then mean accepted draft tokens equals E[A] = S₁ + … + Sₖ. Most reports quote mean acceptance length (MAL) as 1 + E[A], counting the correction or bonus token supplied by the target. Use actual committed-token counters for EOS or length truncation. Do not compare E[A]/K at fixed K with a rate that uses an adaptive denominator. [Original speculative decoding paper](https://arxiv.org/abs/2211.17192)

![Cumulative prefix survival for the same Kimi K3.1 Pro drafter on math and software engineering tasks]({{ '/assets/en/mtp-trace-prefix-survival.svg' | relative_url }})

With the public Inferact/Red Hat Kimi K3.1 Pro drafter at K=7, MAL is **5.566** on GSM8K and **3.302** on SWE-bench Pro. The seventh draft token survives on **43%** and **9%** of rounds, respectively. With the first seven positions and verifier unchanged, even a perfect eighth prediction on every surviving SWE round adds at most 0.09 tokens per round—blindly pushing K higher buys almost nothing. Look at where the curve drops. When it starts low, investigate the traffic mix and the information the drafter sees. When it drops in the middle, check whether training exposed the drafter to its own recurrent states. [Per-position results on the Kimi drafter model card](https://huggingface.co/Inferact/Kimi-K3.1-Pro-DSpark)

## 2. Run a first pass on existing inference traces

![Data flow through capture, offline replay, and drafter training with the target frozen throughout]({{ '/assets/en/mtp-trace-training-flow.svg' | relative_url }})

| Suggested capture | How to use it |
| --- | --- |
| Actual input token IDs, final committed token IDs, and a mask marking model-generated positions | Run an off-peak forward pass through the frozen target to recover the required hidden states. There is no need to sample the response again. Keep tool results in the input context, not as labels the drafter is expected to generate |
| Model revision, tokenizer, template, quantization, and sampler settings | Associate each trace with the correct teacher and task mode. Replay using the serving version and measure alignment before using a different precision |
| Optional: drafter version, proposals, first rejection, and accepted count per round | Diagnose failures first. To train from rejected branches, score the **same candidate history** with the target. Do not copy labels from the original response when its prefix differs |
| Optional: a small sample of hidden states or logits | Multi-step MTP cross-entropy need not store full-vocabulary logits. Obtain the appropriate teacher distribution for distributional distillation. Feature taps depend on the drafter; the last layer is not a universal interface |

If the speculative verifier preserves the target distribution exactly, the finalized continuation is still a sample from the frozen target, even when an older drafter generated proposals in production. Within a single training window, online target states can serve as inputs and subsequent committed tokens as hard labels. Different precision, templates, structured-output constraints, or approximate verifiers call for separate buckets or replay validation before treating the samples as equivalent. [Exact sampling derivation](https://arxiv.org/abs/2211.17192) · [Speculators training workflow](https://docs.vllm.ai/projects/speculators/en/latest/user_guide/tutorials/train/)

**Avoid logging all features on the serving path.** With three feature layers, width 7,168, BF16, and one million tokens, the raw hidden tensors occupy `1,000,000 × 3 × 7,168 × 2 ≈ 43 GB` before storage overhead. Start with a minimal authorized trace and replay it off-peak. Consider sampling feature captures or using a separate feature service at larger scale. Token IDs are recoverable as text, and hidden states are not proof of anonymization either. Establish retention, use permissions, and tenant isolation before collection. This workflow does not require making the training traces public.

## 3. What public data says about expected gains

### Native MTP fine-tuning: same-target answers add a real bonus

FastMTP froze the MiMo-7B-RL backbone, embeddings, and LM head, training only the original 210.8M-parameter MTP module. These three arms used a single A10, batch size one, greedy decoding, and K=3. None used the separate vocabulary compression optimization.

| How the drafter was trained | Tokens advanced per round, including one from the target | Output tok/s |
| --- | ---: | ---: |
| Stock MTP | 1.83 | 38.04 |
| Fine-tuned on original dataset answers | 2.54 | 52.68 |
| Fine-tuned on answers from the same target | 2.73 | 57.01 |

The last two rows differ by about **0.19 accepted draft tokens per round** and **8.2% output speed**. The teacher distribution is worth matching. The full gain versus stock cannot all be credited to the data or extrapolated to other models and concurrency levels. In a separate Hy3 experiment, AngelSpec combined recursive training-time rollout with answers generated by the target. At fixed K=3, seven-task mean MAL went from **2.58 to 2.99** under greedy decoding and from **2.54 to 2.90** at temperature 0.9. This, too, tests a combination rather than an isolated change. [FastMTP Table 1](https://arxiv.org/html/2509.18362) · [AngelSpec Table 2](https://arxiv.org/html/2607.25852v1)

### Updating from a request stream: learn from finalized output before retaining rejected branches

Aurora keeps the verifier fixed in SGLang/EAGLE-3, sends verification outcomes and target states to a buffer, and uses a separate process to update a copy of the drafter. On a replayed stream of approximately 40,000 prompts with distribution shifts, the paper reports up to an additional **1.25×** speedup over its static drafter. In its ablations, traffic-matched updates accounted for most of the gain at K=5; rejected-branch supervision added relatively little. The extra signal mattered more in a K=10 coding experiment with Llama-3.1-8B. This demonstrates feasibility, not a performance guarantee for swapping drafter weights in arbitrary production systems. [Aurora §§3–6](https://arxiv.org/html/2602.06932v4)

### When distant evidence is missing, change what the draft can read

DSpark produces base logits in parallel before using a lightweight Markov module to pass information from one proposed token to the next. Its confidence head mainly tells the verifier how far to look. Recalibrating that head alone does not make the fixed-K draft more accurate. DFly corrects hidden states within the block. DFly2 goes further on compatible natively sparse targets, reusing the target's selected historical positions and KV instead of maintaining a separate draft KV cache that grows with context length. [DSpark](https://arxiv.org/html/2607.05147v1) · [DFly](https://arxiv.org/html/2607.25852v1) · [DFly2](https://arxiv.org/html/2611.34776v1)

In the DFly2 paper's long-horizon agentic group for **DS-V4.1-Flash at temperature 1, thinking disabled in the main table, with five proposals per round**, MAL was **3.08 for DSpark, 3.25 for DFlash, and 3.75 for DFly2**. The authors trained the DSpark baseline with the same recipe. It is not a score for the drafter bundled with 1017. The public 1017 configuration has **three draft layers and DSpark block size five**. Layer count is different from proposal count. The public Kimi DSpark from its partners is a strong baseline, but it is not a native MTP head shipped by Moonshot. [DFly2 experiments](https://arxiv.org/html/2611.34776v1) · [1017 configuration](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json) · [Kimi drafter release](https://vllm.ai/blog/2026-12-01-inferact-redhat-speculative-decoding)

## 4. A first experiment with three arms

1. **A: Freeze the shipped drafter.** Lock verifier revision, shared weights, precision, template, sampling, K, and parallel layout. Disable adaptive verification and record each bucket's prefix survival curve. Hold out later requests, splitting by entire sessions or repositories so related windows do not leak across train and test.
2. **B: Fine-tune on finalized trajectories only.** Start with the same native MTP head and feed draft hidden states recursively up to the required deployment depth during training. Simulating recurrent inference does not mean abandoning teacher token labels. Some implementations pair teacher token embeddings with recurrent draft states. For DSpark or DFly, first keep architecture, window, and K fixed and change the data or training. Check that target backbone, shared embeddings, and output-head tensors have not changed. Speculators documents native MTP support for Qwen3-Next and Qwen3.5; do not assume the same export path for 1017 or a Kimi drafter. [Native MTP interface](https://docs.vllm.ai/projects/speculators/en/stable/user_guide/algorithms/mtp/)
3. **C: Add matched-branch supervision only if needed.** Sample near the first rejection and query the target on the prefix actually visited by the drafter; retain normal examples as well. For greedy decoding, prioritize consecutive top-1 agreement. For randomized decoding, compare CE/KL with TV or acceptance-aware objectives. Under standard token-level rejection sampling, one-step acceptance at a fixed prefix equals the post-sampler distribution overlap, `Σ min(p, q) = 1 − TV(p,q)`. For a multi-step prefix, do not multiply marginal averages computed in isolation or apply the formula to arbitrary block verifiers. Run low-cost supervised comparisons first before considering complex online training or RL. [DistillSpec](https://arxiv.org/abs/2310.08461) · [Acceptance-aware objectives](https://arxiv.org/html/2609.24150v1)

Two concrete tests: for **DeepSeek 1017**, first verify that the third-party DFly2 checkpoint, quantization, and sparse KV backend fit the exact target revision. Then compare it with bundled DSpark at K=5 on 64K/128K tasks, moving the same evidence near or far as a control. For **Kimi K3.1 Pro**, start with K=7 fine-tuning of the released DSpark for code and tool calls, then check for regressions on general traffic. These are proposed experiments, not additional measurements on those combinations.

## 5. Ship gate: longer prefixes must turn into real throughput

At fixed K, evaluate **S₁…Sₖ, E[A], and P(A=0)** with uncertainty estimates at the request or session level. Then let each version choose its best K and scheduling policy. At the same tail-latency target, compare **output tok/s per accelerator, throughput meeting the latency target, TTFT, TPOT, draft and verify timings, and draft KV occupancy**. Check output parity for greedy decoding. For randomized decoding, test distribution and task quality rather than requiring identical text for a fixed seed. Use a verifier whose adaptive truncation has the appropriate correctness guarantee; do not choose to verify a candidate based on its as-yet-unaccepted token. [DSpark's correctness discussion](https://arxiv.org/html/2607.05147v1)

A useful approximation at the same load is **speed ratio ≈ progress-per-round ratio ÷ time-per-round ratio**. Going from 3.30 to 3.60 tokens per round still reduces speed by about 2.6% if each round takes 12% longer. Conversely, vLLM extended Kimi's specialized verifier from 320 to 480 rows. In the same GB300 C128 configuration, p90 interactivity improved **14.8%** in an A/B that did not vary drafter training. That was a verification gain, not evidence of higher acceptance. For repeated snippets, also test within-request n-gram lookup as a no-training baseline. [vLLM #69998](https://github.com/vllm-project/vllm/pull/69998) · [n-gram documentation](https://docs.vllm.ai/en/stable/features/speculative_decoding/n_gram/)

Check the economics too. If each million committed output tokens saves two accelerator-hours after ongoing capture costs, and one replay and training run costs 40 accelerator-hours, static break-even is about 20 million output tokens. This is an example. If traffic shifts and the drafter needs frequent retraining, include recurring training and rollout costs.

**Do one thing first:** train B on properly authorized committed traces and benchmark it against A at the same K on later traffic. If prefixes do not get longer, find the failing position and workload. If prefixes grow while serving throughput stays flat, inspect verification latency, memory, and queuing before adding more draft depth.
