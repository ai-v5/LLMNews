---
title: "vLLM 0.33.0 Upgrade Boundaries: Fewer CUDA Builds, Lossy FLy Verification, and a NIXL Minimum"
permalink: /en/2026/11/03/vllm-033-upgrade-boundaries/
date: 2026-11-03T08:03:00+08:00
summary: "Dropping extra cu129 builds does not mark the first move to CUDA 13. FLy changes verification semantics to gain speed. NIXL 1.5 is a connector startup requirement. Each change needs its own upgrade test."
section: explainer
label: "Inference systems"
tags: [vLLM, speculative decoding, CUDA, KV transfer]
demo: false
sources:
  - title: "vLLM v0.33.0 release record"
    url: "https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3"
  - title: "Discontinuing extra CUDA 12.9 release builds: PR #62575"
    url: "https://github.com/vllm-project/vllm/pull/62575"
  - title: "Lossy FLy speculative verification: PR #53987"
    url: "https://github.com/vllm-project/vllm/pull/53987"
  - title: "NIXL 1.5 strided descriptors: PR #61032"
    url: "https://github.com/vllm-project/vllm/pull/61032"
translated_on: '2026-12-26'
source_sha256: 6ec31b81fcfd1a0e34111ee1f1a9539b9ce2263d68ce05e4e1eb893a23375d48
editorial_version: v2
last_modified_at: '2026-12-26'
---


## Release reviewed and conclusions

This breakdown uses the [v0.33.0 release record](https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3), published **November 2, 2026 at 10:10:05 UTC** (18:10:05 Beijing time), along with the linked PRs. It falls in the 24-hour release window ending November 3 at 07:30 Beijing time. The PRs merged earlier. The new event covered here is the release that brings them together.

When checked, the release was named `v0.33.0` with `prerelease=false`, although the record was still attached to the `v0.33.0rc3` tag. Verify the installed artifact version, release name, and source tag separately. The URL suffix alone cannot determine release status. We did not independently test performance or compatibility.

**These changes cannot be treated as unconditional, additive speedups.** They affect build artifacts, sampling semantics, and distributed dependencies, each requiring separate acceptance.

## 1. Extra cu129 builds are going away; CUDA 13 was already the default

[PR #62575](https://github.com/vllm-project/vllm/pull/62575) spells this out plainly: CUDA 13.0 was already the default variant. What leaves the release pipeline here are the extra CUDA 12.9 wheels, images, and multi-architecture manifest steps. Calling this vLLM's first jump to CUDA 13 gets the story wrong.

Teams relying on `-cu129` or `-cu129-ubuntu2404` tags first face a change in **how new releases are delivered**. They cannot assume matching variants will continue. The PR does not establish that historical artifacts were deleted or that compilation and execution are theoretically impossible in all CUDA 12 environments.

The PR also notes follow-up work still pending for automatic prebuilt-wheel selection and the install docs. We have not verified every subsequent fix, so cannot determine whether a reader's current installation path will succeed or fail.

For rollout order, I recommend taking inventory of the image digests, drivers, GPUs, Python environments, and extensions actually running in production, then standing up a separate environment for validation. Retain a verified earlier artifact for rollback and avoid letting a rolling tag silently replace a pinned version. Choosing the right build and reaching startup are early gates. Neither establishes compatibility of every operator and application path.

## 2. FLy changes acceptance rules for speculative decoding

Standard speculative verification stops accepting further drafts at the first rejection. FLy, introduced in [PR #53987](https://github.com/vllm-project/vllm/pull/53987), relaxes that rule: when the target distribution's entropy passes a threshold and the next full window of drafts clears native verification, it can skip an isolated rejection. It changes token acceptance without another target-model forward pass.

The policy is **opt-in and deliberately lossy**. Standard verification remains the default. FLy does not preserve the target distribution or guarantee a universal accuracy floor. Its code gates on top-k probabilities of processed scores, differing from the paper's full-vocabulary normalized entropy. Consult the actual version when interpreting behavior.

PR-reported MRV2 tests cover four models, MI355X and B300, and several batch sizes, with throughput gains varying by configuration. The best result cannot be generalized to all users. Quality was measured with single-run pass@1, including small question sets and observed regressions. The author notes that some model evaluations were not rerun after the latest rebase and index-width fix.

**Engineering implications.** Make FLy a separate experiment when upgrading. Run at least a three-way comparison—direct target-model generation, standard speculative decoding, and FLy—with the model, prompts, sampling settings, stop criteria, and concurrency locked down. Look beyond output tokens/s to task correctness, long-output consistency, structured-output validity, and tail latency.

If an application requires the target sampling distribution to be preserved, FLy's design rules it out. Where quality–speed tradeoffs are acceptable, set the business tolerance in advance. Small samples close to baseline offer no quality guarantee. These are our proposed checks, separate from any official project certification.

## 3. NIXL 1.5 trims descriptor overhead without doubling transfer bandwidth

[PR #61032](https://github.com/vllm-project/vllm/pull/61032) swaps per-block KV descriptors for strided lists supported in NIXL 1.5. One row represents a group of regularly spaced blocks, cutting down the work of building and copying large descriptor arrays between Python/NumPy and NIXL during startup and handshake. Actual requests still use the same flat block indices. The PR explicitly says the transfer path is unchanged.

Consequently, steady inference cannot be assumed to gain proportionally. On a single GB300 node running three rounds of P/D tests with Qwen3-8B, NIXL 1.5.0, prefill TP2 → decode TP1, a large KV pool, and a toy proxy, the author reported median cold first-request latency falling from 2,656 ms to 425 ms, with no matching gain on warm requests. These are three rounds with a specified large KV pool and toy proxy, rather than a result established across hardware and networks.

The immediate operating constraint is that **this connector refuses to start with NIXL below 1.5**. It is a hard requirement for that path. Single-machine vLLM deployments that do not use the connector are outside this claim.

**Engineering implications.** For disaggregated P/D, check both images, connector libraries, and parallel configurations. Measure cold startup, first handshake, and steady transfers separately. A shorter control path with a large KV pool may leave network transfer bottlenecks unchanged. Cold-request gains cannot forecast long-run throughput.

## Minimum acceptance table before rollout

| Boundary | Verify | Unsupported inference |
| --- | --- | --- |
| Release artifact | Actual version, tag, digest, and dependency combination | A cu129 variant must exist for the new version |
| Output semantics | Evaluate standard verification and FLy separately | Higher throughput preserves quality |
| KV connection | NIXL connector meets the 1.5 minimum and both ends connect | Startup optimization increases steady-state bandwidth |
| Application regression | Cold/warm paths, structured outputs, failure recovery, rollback | A few passing demos establish production readiness |

The release also changes dependencies such as PyTorch and other serving behavior. These three issues are only part of a migration. Consult the [full release notes](https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3) item by item. Reproducible acceptance results and a tested rollback in the target environment provide a firmer basis for upgrading than a version number or one peak result.
