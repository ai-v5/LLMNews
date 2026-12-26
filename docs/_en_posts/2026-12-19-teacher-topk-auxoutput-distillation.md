---
title: "What can a student learn from only 128 teacher probabilities?"
date: 2026-12-19T05:32:00+08:00
summary: "How vLLM’s vocabulary-parallel top K and prefix cache change the data path, what the tail still hides, and what to test before training."
section: explainer
label: "Training systems"
tags: [Systems, Open Source]
demo: false
permalink: /en/2026/12/19/teacher-topk-auxoutput-distillation/
translated_on: '2026-12-26'
source_sha256: 2da5a67c1f6727699c656c5a2ae37bcf949c1ca5679abc693299864deec4d44d
sources:
  - title: "vLLM Top-K AuxOutput PR"
    url: "https://github.com/vllm-project/vllm/pull/75289"
  - title: "vLLM logits processor"
    url: "https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/logits_processor.py"
  - title: "vLLM teacher scoring"
    url: "https://docs.vllm.ai/en/latest/training/rollout_artifacts/prompt_token_id_logprobs/"
editorial_version: v2
last_modified_at: '2026-12-26'
---


Evidence cutoff: December 19, 05:32 Beijing time (UTC+8).

**Bottom line: sending probabilities for only 128 tokens shrinks teacher output. It does not recover the missing probabilities or record the actual sampling policy.** [vLLM #75289](https://github.com/vllm-project/vllm/pull/75289), merged December 18 at 09:29 Beijing time, adds sparse records that can be served from a prefix cache. Treat numerical correctness, transport economics, and student gains as three separate experiments.

## 1. This is not just scoring the sampled token

A sampling log usually needs at least the score of the token actually selected. A distillation pipeline may want the teacher’s judgment on alternatives. At each captured position, the new interface returns the top K token IDs from the teacher's raw distribution along with their logprobs. This differs from [teacher scoring for specified IDs](https://docs.vllm.ai/en/latest/training/rollout_artifacts/prompt_token_id_logprobs/), where the student can nominate candidates and the teacher scores those IDs. If the student strongly favors the teacher’s 500th-ranked token, the top-128 packet cannot tell you how strongly the teacher disagrees. A targeted query can.

![Data flow: compute vocabulary shards, merge candidates and normalizers, then serve cached objects to the learner]({{ '/assets/en/teacher-topk-dataflow.svg' | relative_url }})

## 2. How to normalize without shipping the vocabulary

The vocabulary head is tensor-parallel. Each GPU computes its own slice of logits, applies scaling, soft caps, and padding handling through the [logits processor](https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/logits_processor.py), picks K local candidates, and computes log-sum-exp over all of its valid local vocabulary entries. A second log-sum-exp across rank normalizers gives the full-vocabulary denominator. Merge the local candidates and select the global K: a token outside its own shard’s top K already has at least K entries no lower than it, with a tie policy needed for equal values. Returned log probabilities are normalized across the full vocabulary, not within the retained 128 entries.

The code marks this field as requiring a TP collective. All relevant TP ranks on the last PP stage take part, and only the output rank writes the object. Fields without collectives need not be captured redundantly. This is not free: shard-local matmuls and normalization, candidate communication, object traffic and lifetime management remain. What disappears is **full-vocabulary gathering and delivery**, not head computation.

## 3. What shrinks and what goes missing?

With K=128, a four-byte int32 ID and a four-byte float32 logprob give **1,024 B per position**. At 16,384 captured positions that is 16 MiB of raw data. For an illustrative vocabulary of 151,936, a full FP32 vector is 593.5 KiB per position and about **9.27 GiB** across those positions. The roughly 594× ratio compares exported payload against a hypothetical dense float32 output, not TP traffic or elapsed time; it excludes headers, read amplification, queues, and concurrently exported hidden states. At 100,000 captured positions/s, the sparse payload is about **102.4 MB/s** before overhead. Size the interface using captured positions, not visible decode TPS.

If retained mass sums to 0.8, the tail mass is 0.2, but its allocation is unknown. A simple counterexample: teacher probabilities on A/B/C are 0.8/0.19/0.01, and the student uses 0.8/0.01/0.19. A plus a tail bucket make them look identical, yet the full teacher-to-student KL is **0.18×ln(19)≈0.53 nats**. Renormalizing only inside top K also discards total head confidence. Compare a tail-bucket loss with renormalized top K, and test explicit rescoring of the union of teacher candidates, student candidates, and the realized token. Even that union does not reveal the rest of the tail.

## 4. What was tested?

The authors used Qwen3-8B on H200s with Mooncake over 400G IB RDMA. TP1 and TP2 each checked 452 positions at K=128. Against a BF16 head with FP32 log-softmax, tie-aware top K matched and maximum error was **2×10⁻⁶ / 3×10⁻⁶**, respectively. Turn two reused **384** shared prefix positions. This validates scores and cache delivery under the tested setup, not a throughput gain, long-context stability, or student quality. The PR does not report a matched-rate dense baseline or task win rates after training on these objects.

Do not pass raw teacher logprob off as behavioral rollout logprob: temperature, top-p, and grammar masks can change the sampling distribution. Across tool-call turns and weight refreshes, bind model version, tokenizer, position, prefix identity, and score definition together. A shared token ID is not portable across tokenizers, and old scores must not silently acquire a new weight version. [The earlier routing snapshot analysis](/LLMNews/en/2026/12/02/verl-r3-tool-turn-route-history/) covered expert IDs; an analogous bookkeeping trap exists here for probability fields, but the records are not interchangeable.

## 5. How I would qualify it

1. **Numerics and alignment:** Fix model, inputs, realized tokens, and cache behavior. Compare a full-vocabulary reference to direct top K and cached top K. Cover TP1/2, multi-turn tool insertions, shard boundaries, ties, and stale weights. Check row offsets, tail-mass quantiles, and the student candidate miss rate.
2. **System cost:** Sweep K=32/128/512. Measure the head and TP stages, object-ready P95, physical writes after hits, rereads after failure, learner stalls and incremental device memory. Count new and reused positions separately. Match traces and learner consumption rather than treating one cache-hit timing as an on/off comparison.
3. **Learning gain:** Use matched initialization and sample budgets to compare sampled-token supervision, teacher top K, top K with a tail bucket, and a limited dense or specified-ID control. Report independent task scores at equal compute or time. If K=128 can't reliably beat the simple baseline, all you've saved is data, not training budget.

My recommendation: pilot top K as a data interface, not as an algorithmic promise. If the student often puts probability mass outside the teacher's top K, add targeted scoring by ID first. If the bottleneck is the learner waiting on data, then invest in caching and the data plane.
