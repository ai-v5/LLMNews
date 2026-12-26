---
title: "What can a student learn from only 128 teacher probabilities?"
date: 2026-12-19T05:32:00+08:00
summary: "Starting from vLLM's vocabulary parallelism and prefix cache, this piece separates distillation signal, data transport, and training gains, and works out what the tail loses and how many bytes are saved."
last_modified_at: "2026-12-22"
section: explainer
label: "Training systems"
tags: [Systems, Open Source]
demo: false
permalink: /en/2026/12/19/teacher-topk-auxoutput-distillation/
translated_on: "2026-12-22"
source_sha256: "1f45dcc8f0710ba4e5a0fbb46ae0b5eecc0e1271aa8f64a84837ba80b93b9232"
sources:
  - title: "vLLM Top-K AuxOutput PR"
    url: "https://github.com/vllm-project/vllm/pull/75289"
  - title: "vLLM logits processor"
    url: "https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/logits_processor.py"
  - title: "vLLM teacher scoring"
    url: "https://docs.vllm.ai/en/latest/training/rollout_artifacts/prompt_token_id_logprobs/"
---

Sending probabilities for only 128 tokens makes teacher output very small. The missing probability mass is gone for good, though, and the record does not describe the sampling policy.

[vLLM #75289](https://github.com/vllm-project/vllm/pull/75289), merged December 18 at 09:29 Beijing time, adds a sparse record to the teacher distillation path that can be delivered along with the prefix cache. For post-training teams, I'd run three separate experiments: is the data right, is the transport worth it, and does the trained student actually improve.

## 1. It returns a candidate distribution, not just the sampled token's score

Say the current prefix is "The capital is". A sampling log usually records at least the score of the token actually chosen. Distillation wants more: the teacher's relative judgment across several candidates.

At each captured position, the new interface returns the top K token IDs from the teacher's raw distribution along with their logprobs. That is a different tool from the existing [teacher scoring for specified IDs](https://docs.vllm.ai/en/latest/training/rollout_artifacts/prompt_token_id_logprobs/), where the student nominates candidates and the teacher returns scores by ID. Suppose the student strongly favors a token the teacher ranks 500th. The top-128 packet won't show how much the teacher disagrees; a lookup by ID will.

![Data flow: compute vocabulary shards, merge candidates and normalizers, then serve cached objects to the learner]({{ '/assets/en/teacher-topk-dataflow.svg' | relative_url }})

## 2. Computing raw probabilities for the selected tokens without shipping the vocabulary

The vocabulary head is sharded across TP ranks. Each GPU computes its own slice of logits, applies scaling, soft caps, and padding handling through the [logits processor](https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/logits_processor.py), picks K local candidates, and computes log-sum-exp over all of its valid local vocabulary entries.

Two merges follow:

- A second log-sum-exp over the per-rank normalizers gives the full-vocabulary denominator;
- The K candidates from each rank are merged, and the global K are selected from them.

The selection is safe: if a token can't make its own shard's top K, there are already at least K entries globally that score no lower. Ties need an explicit tie-breaking rule. The output is logprobs normalized over the full vocabulary, not a fresh softmax over the 128 retained entries.

The code marks this field as requiring a TP collective. All relevant TP ranks on the last PP stage take part, and only the output rank writes the object. Fields that don't need a collective don't have to be captured again on other ranks.

There is still a cost. The shard-local matmuls and normalization still run, and on top of that come candidate communication, object reads and writes, and lifetime management. What goes away is gathering the full vocabulary across GPUs and shipping it out; the vocabulary head computation itself is unchanged.

## 3. How much less gets sent, and what gets lost

Start with bytes. At K=128, an int32 ID and a float32 logprob are 4 B each, so each position costs 1,024 B. 16,384 captured positions come to exactly 16 MiB of raw data. Assuming a vocabulary of 151,936, a full FP32 distribution is 593.5 KiB per position, or about 9.27 GiB for 16,384 positions.

The roughly 594× figure compares bytes against a hypothetical baseline that exports the full float32 vector. It says nothing about TP traffic or end-to-end latency, and it leaves out object headers, read amplification, queues, and hidden states sent alongside. At 100,000 captured positions per second, the raw sparse payload is about 102.4 MB/s. Do capacity planning in captured positions; the decode TPS users see is the wrong unit here.

Now what gets lost. If the retained probabilities sum to 0.8, you can infer a tail mass of 0.2, but the record says nothing about how that 0.2 is distributed.

A counterexample you can check by hand:

- Teacher: 0.8 on the chosen token A, 0.19/0.01 on tail tokens B/C;
- Student: 0.8 on A, 0.01/0.19 on B/C.

Looking only at A plus a tail bucket, the two are identical. The full teacher→student KL is still 0.18×ln(19)≈0.53 nats. Renormalizing inside the top K throws away the head's overall confidence as well.

A workable approach: measure a tail-bucket loss and a renormalized loss separately, then take the union of teacher candidates, student candidates, and the realized token, and rescore it by specified ID as a control. The tail outside that union remains unknown.

## 4. What the current evidence covers

The authors tested on Qwen3-8B, H200s, and a real Mooncake 400G IB RDMA setup:

- TP1 and TP2 each checked 452 positions, with K=128 at every position;
- Against a BF16 vocabulary head with FP32 log-softmax as reference, the top K matched once ties were accounted for, with maximum score differences of 2×10⁻⁶ and 3×10⁻⁶ respectively;
- The second turn reused 384 shared-prefix positions.

These experiments validate score correctness and cache delivery under the tested configuration. Throughput gains, long-sequence stability, and student quality are all still untested: the PR has no full-vocabulary baseline at matched throughput, and no task win rates after training on these objects.

The easiest trap is using raw teacher logprobs as the rollout's behavior logprobs. Temperature, top-p, and grammar masks all change the sampling distribution.

Across tool-call turns and weight refreshes, bind model version, tokenizer, position, prefix identity, and score definition together. Records from old weights must not quietly mix in with new weights, and token IDs from different tokenizers can't be aligned directly. [Why the routing snapshot can't be rewritten](/LLMNews/en/2026/12/02/verl-r3-tool-turn-route-history/) dealt with expert IDs; this is the same class of trap showing up in probability fields, although the two kinds of records are not interchangeable.

## 5. How I would qualify it

1. **Numerics and positions:** Fix the model, inputs, realized token records, and cache hits, then compare a full-vocabulary reference, direct top K, and cached top K. Cover TP1/2, multi-turn tool insertions, shard boundaries, ties, and stale weights. Check row offsets, tail-mass quantiles, and the student candidate miss rate.
2. **System cost:** Sweep K=32/128/512 and record vocabulary head and TP communication time, object-ready P95, physical writes after hits, rereads on failure, learner wait time, and incremental device memory. Count new and reused positions separately. Compare under a fixed request trace and training consumption rate; don't treat a single cache-hit latency as an on/off A/B for the feature.
3. **Learning gain:** With the same starting point and sample budget, compare sampled-token supervision, teacher top K, top K with a tail bucket, and a small full-distribution or specified-ID teacher control. Report independent task scores at equal compute or time. If K=128 can't reliably beat the simple baseline, all you've saved is data, not training budget.

My recommendation: pilot top K as a data interface, not as an algorithmic promise. If the student often puts probability mass outside the teacher's top K, add targeted scoring by ID first. If the bottleneck is the learner waiting on data, then invest in caching and the data plane.
