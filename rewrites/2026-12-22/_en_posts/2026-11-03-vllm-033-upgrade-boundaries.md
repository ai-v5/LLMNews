---
title: "vLLM 0.33.0 Upgrade Boundaries: Dropping cu129 Builds, Lossy FLy Verification, and the NIXL 1.5 Floor"
permalink: /en/2026/11/03/vllm-033-upgrade-boundaries/
date: 2026-11-03T08:03:00+08:00
summary: "These three changes cannot be bundled as pure speedups: CUDA 13 was already the default, so only extra cu129 builds are going away; FLy trades verification semantics for throughput; and NIXL 1.5 is a hard startup floor for its connector."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "69add9b4541a48fd8b4a2cde69c6ba0647725251c548e09f05f4b5ad5c3e3a1e"
---

## Bottom line

These three changes in vLLM 0.33.0 touch separate boundaries: build artifacts, sampling semantics, and distributed dependencies. I would validate each one on its own rather than bundling them as a stack of unconditional speedups.

This breakdown uses the [v0.33.0 release record](https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3), published **November 2, 2026 at 10:10:05 UTC** (18:10:05 Beijing time), along with the linked PRs. It falls in the 24-hour release window ending November 3 at 07:30 Beijing time. The PRs themselves merged earlier; this release pulls them into the same version.

One piece of release metadata is easy to misread: the release is titled `v0.33.0` with `prerelease=false`, yet it still sits under the `v0.33.0rc3` tag. Check the installed artifact version, release name, and source tag separately—reading the URL suffix alone will mislead you.

## 1. Extra cu129 builds are going away; CUDA 13 was already the default

[PR #62575](https://github.com/vllm-project/vllm/pull/62575) spells this out plainly: CUDA 13.0 was already the default variant. What leaves the release pipeline here are the extra CUDA 12.9 wheels, images, and multi-architecture manifest steps. Calling this vLLM's first jump to CUDA 13 gets the story wrong.

If your fleet pins `-cu129` or `-cu129-ubuntu2404` tags, the first break hits new-release delivery: those tag names will stop advancing with future versions. The PR touches only the release pipeline; it does not cover cleaning up historical artifacts, and it leaves room for CUDA 12 environments to build and run from source.

The PR also notes follow-up work still pending for automatic prebuilt-wheel selection and the install docs. Run the install path directly in your target environment before upgrading to confirm both wheel selection and documentation have caught up.

For rollout order, I recommend taking inventory of the image digests, drivers, GPUs, Python environments, and extensions actually running in production, then standing up a separate environment for validation. Keep a verified older artifact ready for rollback, and stop rolling tags from silently replacing pinned versions. Picking the right build and reaching startup is only gate one—operators and application paths still need live checks.

## 2. FLy rewrites the acceptance rule, making speculative decoding lossy

Standard speculative verification halts at the first rejection and throws away the rest of the draft. FLy, introduced in [PR #53987](https://github.com/vllm-project/vllm/pull/53987), relaxes that rule: when the target distribution's entropy passes a threshold and the next full window of drafts clears native verification, it can skip an isolated rejection. It avoids an extra target-model forward pass by changing which tokens get accepted.

This policy is opt-in and deliberately lossy; standard verification stays the default. FLy gives up preserving the target sampling distribution and offers no general accuracy floor. Watch the implementation closely, too: its entropy gate uses top-k probabilities from processed scores rather than the paper's full-vocabulary normalized entropy.

The PR's MRV2 throughput runs cover four models, MI355X and B300 hardware, and multiple batch sizes, with speedups varying across configurations—cherry-picking the top figure as your baseline expectation is asking for trouble. Quality was evaluated with single-run pass@1 on some small question sets and showed regressions; the author also notes that certain model evaluations were not rerun after the latest rebase and index-width fix.

I would treat FLy as its own experiment instead of flipping it on alongside an upgrade. Run at least a three-way comparison—direct target-model generation, standard speculative decoding, and FLy—with the model, prompts, sampling settings, stop criteria, and concurrency locked down. Look beyond output tokens/s to task correctness, long-output consistency, structured-output validity, and tail latency.

If your workload has to preserve the target sampling distribution, FLy is out on day one. If you can trade quality for speed, set your acceptable tolerance upfront; small samples looking "close to baseline" carry no guarantee.

## 3. NIXL 1.5 trims descriptor overhead without doubling transfer bandwidth

[PR #61032](https://github.com/vllm-project/vllm/pull/61032) swaps per-block KV descriptors for strided lists supported in NIXL 1.5. One row represents a group of regularly spaced blocks, cutting down the work of building and copying large descriptor arrays between Python/NumPy and NIXL during startup and handshake. Live requests still use the same flat block indices, and the transfer path itself is untouched.

That is why the win lands on the control plane rather than boosting steady-state inference in lockstep. On a single GB300 node running three rounds of P/D tests with Qwen3-8B, NIXL 1.5.0, prefill TP2 → decode TP1, a large KV pool, and a toy proxy, the author reported median cold first-request latency falling from 2,656 ms to 425 ms, with no matching gain on warm requests. Those numbers measure the cold-start path in that specific setup.

The sharper operational requirement is simple: **this connector refuses to start when NIXL is below 1.5.** Any deployment using this path has to upgrade the library; standalone single-node vLLM deployments without the connector are unaffected.

For disaggregated P/D upgrades, align images, connector libraries, and parallel layouts on both sides, then measure cold startup, initial handshake, and steady transfers separately. Shortening the control path for a large KV pool may leave network transfer bottlenecks right where they were—use warm-path numbers to project long-run throughput.

## Minimum acceptance table before rollout

| Boundary | Check | Common misread |
| --- | --- | --- |
| Release artifact | Actual version, tag, digest, and dependency stack | Assuming new releases still ship a cu129 variant |
| Output semantics | Evaluate standard verification and FLy separately | Treating higher throughput as lossless quality |
| KV connection | Meet the NIXL 1.5 floor on the connector and verify both ends | Treating faster startup as doubled steady-state bandwidth |
| Application regression | Cold/warm paths, structured outputs, failure recovery, rollback | Treating a few passing demos as production-ready |

This release also touches dependencies such as PyTorch and other serving behavior; the three items above are the ones that need separate sign-off here. Before rolling out, walk through the [full release notes](https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3) item by item, and base the go/no-go call on reproducible, reversible acceptance results in your target environment rather than a version number or one peak benchmark.
