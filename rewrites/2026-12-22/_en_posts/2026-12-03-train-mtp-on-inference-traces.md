---
layout: post
title: "Train a Better MTP Drafter on Inference Traces Without Touching the Main Model"
date: 2026-12-03T09:11:00+08:00
summary: "Using public FastMTP and Aurora data, this guide explains how to fine-tune MTP, DSpark, or DFly on committed traces and verify that longer acceptance delivers real throughput."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [Speculative decoding, MTP, DSpark, DFly2, Inference traces]
demo: false
permalink: /en/2026/12/03/train-mtp-on-inference-traces/
translated_on: "2026-12-22"
source_sha256: "389c8d6cbd09167ef1fa0a90f0002c22f923b4e5e47910dcd9415edf1c2f8103"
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
---

You can leave the main model untouched. Collect the continuations it already generates in production, run the same frozen target version off-peak to recover intermediate states, and update only the MTP, DSpark, or DFly drafter that proposes ahead.

I would take this shortest path first. If the drafter simply cannot see distant context, switch architectures. If accepted prefixes are already long, the bottleneck is almost certainly verification or queuing rather than training.

Further reading: [MTP, DSpark, DFly2, and the 32-token threshold]({{ '/en/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }}). That piece covers theory and hardware ceilings; this one covers turning existing traffic into drafter training data.

## 1. Nail down what accepted length means

In each speculative decoding round, the drafter proposes K tokens, the target verifies them in sequence, and everything after the first rejection is discarded. Let A be the number of consecutive draft tokens accepted in that round and Sᵢ = P(A ≥ i). Then mean accepted draft tokens equals E[A] = S₁ + … + Sₖ. Most reports quote mean acceptance length (MAL) as 1 + E[A], counting the correction or bonus token supplied by the target. For EOS or length truncation, rely on the engine's committed-token counter. Fixed-K E[A]/K uses a different denominator from dynamic scheduling, so evaluate the two separately. [Original speculative decoding paper](https://arxiv.org/abs/2211.17192)

![Cumulative prefix survival for the same Kimi K3.1 Pro drafter on math and software engineering tasks]({{ '/assets/en/mtp-trace-prefix-survival.svg' | relative_url }})

Look at the public Inferact/Red Hat drafter for Kimi K3.1 Pro at K=7: on GSM8K, MAL reaches 5.566 and 43% of rounds survive through position 7; on SWE-bench Pro, MAL drops to 3.302 and only 9% survive to position 7. With the first seven positions and verifier unchanged, even a perfect eighth prediction on every surviving SWE round adds at most 0.09 tokens per round—blindly pushing K higher buys almost nothing. Start by finding where the curve drops hardest. A steep drop at position 1 points to traffic mix and what context the drafter sees; a mid-block drop points to missing exposure to the drafter's own recurrent states during training. [Per-position results on the Kimi drafter model card](https://huggingface.co/Inferact/Kimi-K3.1-Pro-DSpark)

## 2. Run a first pass on existing inference traces

![Data flow through capture, offline replay, and drafter training with the target frozen throughout]({{ '/assets/en/mtp-trace-training-flow.svg' | relative_url }})

| What to capture | How it gets used |
| --- | --- |
| Actual input token IDs, final committed token IDs, and a mask for model-generated positions | Run an off-peak forward pass through the frozen target to recover the hidden states the drafter expects, skipping full response resampling. Keep tool outputs in the input context and exclude them from draft labels |
| Model revision, tokenizer, template, quantization, and sampler settings | Tag every trace with its teacher version and task mode. Match the serving version during replay, and measure alignment drift before changing numerical precision |
| Optional: drafter version, proposals, first rejection index, and accepted count per round | Use these to diagnose failures first. To train on rejected branches later, re-score the **exact same candidate history** with the target; labels from a different prefix in the original response will not match |
| Optional: small samples of hidden states or logits | Standard multi-step MTP cross-entropy needs no full-vocabulary logits; pull the target distribution only for distributional distillation. Which layers to tap depends on the drafter architecture and varies across models |

As long as the verifier strictly preserves the target distribution, final committed continuations remain valid samples from the frozen target—even when an older drafter proposed them online. Within a single training window, online target states can serve as inputs and subsequent committed tokens as hard labels. Whenever precision, templates, structured-output constraints, or approximate verifiers change, bucket traces separately or run replay validation before mixing them. [Exact sampling derivation](https://arxiv.org/abs/2211.17192) · [Speculators training workflow](https://docs.vllm.ai/projects/speculators/en/latest/user_guide/tutorials/train/)

Keep full features out of production logs. Sampling 3 layers at width 7,168 in BF16 takes `1,000,000 × 3 × 7,168 × 2 ≈ 43 GB` of raw hidden tensors per million tokens before storage overhead. Persist minimal authorized traces and replay them off-peak instead; add sampled features or a dedicated feature pool once volume justifies it. Token IDs reconstruct raw text and hidden states still carry reconstruction risk, so lock down retention windows, access controls, and tenant isolation before collection starts. The entire workflow stays internal with no need to publish traces.

## 3. What public data says about expected gains

### Native MTP fine-tuning: same-target answers add a real bonus

FastMTP froze the MiMo-7B-RL backbone, embeddings, and LM head, training only the original 210.8M-parameter MTP module. All three arms ran on a single A10 at batch size 1, greedy decoding, and K=3, without extra vocabulary compression:

| How the drafter was trained | Tokens advanced per round (including 1 from the target) | Output tok/s |
| --- | ---: | ---: |
| Stock MTP | 1.83 | 38.04 |
| Fine-tuned on original dataset answers | 2.54 | 52.68 |
| Fine-tuned on answers from the same target | 2.73 | 57.01 |

Comparing the last two rows, swapping original dataset answers for completions from the same target adds about 0.19 accepted draft tokens per round and 8.2% output speed—aligning the teacher distribution pays off directly. That pair isolates the data source; the full climb from stock MTP to the final row (1.83 to 2.73) bundles fine-tuning itself with the data source, so re-measure on other models or concurrency tiers. AngelSpec ran a fixed K=3 experiment on Hy3 combining recursive training-time rollout with target-generated answers: seven-task mean MAL rose from 2.58 to 2.99 under greedy decoding and from 2.54 to 2.90 at temperature 0.9, capturing the combined effect of both changes. [FastMTP Table 1](https://arxiv.org/html/2509.18362) · [AngelSpec Table 2](https://arxiv.org/html/2607.25852v1)

### Online updates from request streams: start with committed sequences

Aurora leaves the SGLang/EAGLE-3 verifier untouched, streams verification outcomes and target states into a buffer, and updates a drafter copy in a separate training process. Over roughly 40,000 replayed prompts with distribution shifts, it reports up to an extra **1.25×** speedup over its static drafter. Ablations show traffic-matched updates capturing most of the gain at K=5 while rejected-branch supervision adds a small increment; rejected branches matter noticeably more in the K=10 Llama-3.1-8B coding run. The loop clearly works in practice, with real-world payoff governed by how far traffic drifts and how weights roll out. [Aurora §§3–6](https://arxiv.org/html/2602.06932v4)

### Missing distant context: change drafter inputs before piling on more data

DSpark emits base logits in parallel, then passes information from the previous proposal to the next position via a lightweight Markov module. Its confidence head mainly governs how deep to verify; recalibrating it alone leaves fixed-K draft guesses unchanged. DFly adds in-block hidden correction. DFly2 goes further on compatible natively sparse targets, reusing the target's selected historical positions and KV instead of maintaining a separate draft KV cache that grows with context length. [DSpark](https://arxiv.org/html/2607.05147v1) · [DFly](https://arxiv.org/html/2607.25852v1) · [DFly2](https://arxiv.org/html/2611.34776v1)

In the DFly2 paper's long-horizon agentic suite (DS-V4.1-Flash, temperature 1, non-thinking main table, proposal depth 5), the three designs separate cleanly: **DSpark 3.08, DFlash 3.25, and DFly2 3.75** MAL. That DSpark figure is a baseline retrained by the authors with the same recipe. Looking at the public 1017 config, it ships 3 draft layers and a DSpark block size of 5—layer count and proposals per round are separate knobs. On Kimi, the DSpark checkpoint released by Inferact and Red Hat makes a strong baseline; it follows the external DSpark path rather than Moonshot's native MTP. [DFly2 experiments](https://arxiv.org/html/2611.34776v1) · [1017 configuration](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json) · [Kimi drafter release](https://vllm.ai/blog/2026-12-01-inferact-redhat-speculative-decoding)

## 4. Structure the first round as an A/B/C experiment

1. **A: Freeze the shipped drafter.** Lock verifier revision, shared weights, precision, template, sampling, K, and parallel layout. Disable adaptive scheduling and log cumulative survival curves per bucket. Split train and test by whole session or repository and hold out a later time window so related windows stay strictly separated.
2. **B: Fine-tune on committed traces only.** For native MTP, start from the shipped head and unroll recursively using the previous step's draft hidden state up to deployment depth, while keeping teacher token labels (some implementations pair teacher token embeddings with recurrent draft states). For DSpark or DFly, hold architecture, window, and K fixed first, change only data or training, and verify tensor-by-tensor equality for the backbone, shared embeddings, and LM head. Speculators documents native MTP support for Qwen3-Next and Qwen3.5; confirm export paths separately for 1017 and Kimi drafters. [Native MTP interface](https://docs.vllm.ai/projects/speculators/en/stable/user_guide/algorithms/mtp/)
3. **C: Add matched-branch supervision if it pays off.** Sample near the first rejection, query the target on the actual prefix the drafter reached, and mix normal traces back in. Greedy decoding targets coherent top-1 predictions; randomized decoding compares CE/KL against TV and acceptance-length-oriented objectives. In a single step of standard token-level rejection sampling, post-rule overlap between target and drafter is `Σ min(p, q) = 1 − TV(p,q)`. That identity holds for one step at a fixed prefix; multi-step prefixes carry sequential dependencies, so marginal overlap rates do not multiply into prefix survival, and block verifiers follow their own acceptance rules. Run low-cost supervised comparisons first before considering complex online training or RL. [DistillSpec](https://arxiv.org/abs/2310.08461) · [Acceptance-aware objectives](https://arxiv.org/html/2609.24150v1)

On concrete models, I would line up two tracks next: for **DeepSeek 1017**, verify compatibility between the third-party DFly2 drafter, exact checkpoint, quantization, and sparse KV backend, then pit it against bundled DSpark at K=5 on 64K/128K tasks with a control that shifts the same evidence closer or farther away. For **Kimi K3.1 Pro**, fine-tune the public DSpark checkpoint at K=7 on tool and coding traces while tracking general traffic for regressions.

## 5. Ship gate: longer prefixes must turn into real throughput

Start at fixed K with S₁…Sₖ, E[A], and P(A=0), reporting uncertainty at the request or session level. Once cleared, let each candidate pick its best K and scheduler, then compare under the same tail-latency target across output tok/s per accelerator, throughput meeting the latency target, TTFT, TPOT, draft and verify stage timings, and draft KV occupancy. For correctness, greedy decoding checks exact output parity; randomized decoding validates output distribution and task quality, with no need for identical text under a fixed seed. When enabling adaptive truncation, use a verifier with correctness guarantees—the decision to verify a candidate token must stay independent of the candidate token itself. [DSpark's correctness discussion](https://arxiv.org/html/2607.05147v1)

At fixed load, one quick formula keeps everyone honest: **speed ratio ≈ progress-per-round ratio ÷ time-per-round ratio**. If progress climbs from 3.30 to 3.60 tokens per round while round time grows 12%, net speed actually drops by about 2.6%. Conversely, vLLM widened Kimi's verification fast path from 320 to 480 rows with zero drafter training changes, lifting p90 interactivity by **14.8%** on the same GB300 C128 setup—pure verification throughput rather than higher acceptance. For workloads full of repeated snippets, also benchmark zero-training within-request n-gram lookup as a baseline. [vLLM #69998](https://github.com/vllm-project/vllm/pull/69998) · [n-gram documentation](https://docs.vllm.ai/en/stable/features/speculative_decoding/n_gram/)

Run the payback math before shipping. As a worked example, saving 2 accelerator-hours per million committed output tokens (net of ongoing capture overhead) against 40 accelerator-hours for one replay and training pass puts static break-even at 20 million output tokens. When traffic shifts and demands periodic retraining, fold recurring update and canary rollout costs into that number.

**Do one thing first:** train B on properly authorized committed traces and benchmark it against A at the same K on later traffic. If prefixes fail to grow, find the position and workload where survival collapses. If prefixes grow while serving throughput stays flat, inspect verification latency, memory, and queuing before adding more draft depth.
