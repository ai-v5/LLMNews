---
title: "Why Is Decode KV Still Full After Prefill Goes Offline?"
permalink: /en/2026/11/17/mooncake-kv-failure-recovery/
date: 2026-11-17T05:27:00+08:00
summary: "In a two-A800 fault test, vLLM #65575 cut the time for decoder KV to drop below half capacity from 556 seconds to 5.5. It targets faster capacity reclamation after a failure."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [vLLM, Mooncake, KV Cache, disaggregated prefill and decode]
demo: false
sources:
  - title: "vLLM #65575: terminate KV pulls when a prefill worker disconnects (merged November 16, 2026)"
    url: "https://github.com/vllm-project/vllm/pull/65575"
  - title: "vLLM #64193: decoder renews leases for KV on the prefiller (merged October 29, 2026)"
    url: "https://github.com/vllm-project/vllm/pull/64193"
translated_on: "2026-12-22"
source_sha256: "c09d01487661fde727bb1bfe8fa52f1c93068d7b2942891565ca30f2e39dcb8d"
---

Merged to mainline on November 16, [vLLM #65575](https://github.com/vllm-project/vllm/pull/65575) fixes a classic "falsely full" failure in disaggregated prefill/decode: prefill (P) has already exited, yet decode (D) hangs onto its memory.

In the author's two-A800 test, after force-killing P, the time for D's KV occupancy to drop below 50% fell **from 556 seconds to 5.5 seconds**. Completed requests differed by one (53/128 vs. 54/128). In production terms, the healthy side frees memory for new traffic two orders of magnitude faster. Requests already stalled in flight still fail; they just exit sooner.

## Why the old version timed out twice

On Mooncake's pull path, D reserves local KV blocks for a request and then pulls data from P. In the older build the author reproduced, after P exited, the control connection could keep reconnecting in the background. The upper layer never received a timely failure signal to abort those requests, so the first batch waited until the application timeout expired.

The second wave made it worse. D's address cache still pointed to the exited worker. Once the first batch freed a bit of room, queued requests moved in, hit the same dead address, and went through the same wait all over again.

A single timeout setting cannot cover this. Two pieces of state have to converge together:

- In-flight pulls must fail promptly and release their local KV blocks.
- The remote address cache used by later pulls must be invalidated at the same time.

Clearing only the address leaves allocated blocks pinned in memory. Failing only a single pull sends later requests right back to the stale endpoint.

The patch makes D watch disconnect and reconnect events, terminate affected pulls under the existing KV load failure policy, and invalidate the matching remote address cache entry so subsequent requests run endpoint discovery again. When a connection is already established and the peer stops responding, heartbeats catch the dead link. Requests still in handshake or endpoint discovery stay governed by their own timeouts, so convergence time varies by failure stage.

## 5.5 seconds on kill, 109 seconds on hang

The [PR author's experiment](https://github.com/vllm-project/vllm/pull/65575) used two A800s running DeepSeek-MoE-16B, TP1 on both P and D, and a 30-second KV lease. It sent 128 requests—about 2.4x D's KV capacity, enough to fill D's memory and build a queue. Every timestamp below starts when the fault signal was sent:

| Metric | Old version, P terminated | Fixed version, P terminated | Fixed version, P suspended |
|---|---:|---:|---:|
| Stalled requests report failure | 545 s, second wave 1,084 s | 2–4 s | 12–102 s |
| D KV occupancy below 50% | 556 s | 5.5 s | 109 s |
| Completed requests | 53/128 | 54/128 | 53/128 |

Read these numbers as two separate metrics: completion rate measures how many existing user requests survive, while healthy-side reclamation time measures how long the wreckage holds onto resources. The dramatic gain is all in the second metric. And 5.5 seconds is specifically what happens when P is force-killed on two GPUs; suspend the process instead and the same metric stretches to 109 seconds, while network jitter and larger clusters need their own runs.

The tradeoff is straightforward: transient connection errors that used to retry transparently may now fail requests sooner. Before shipping, weigh that trade explicitly—a higher failure rate on transient connection errors in exchange for avoiding nearly ten minutes of pinned VRAM after a crash.

## Both sides hold KV, with opposite cleanup rules

The earlier [vLLM #64193](https://github.com/vllm-project/vllm/pull/64193) handles the opposite side: P has finished computing and holds KV, while D is too busy to pull it yet. If P reclaims those blocks on a fixed short deadline, a healthy D loses the data by the time it reaches that request. The optional lease renewal lets D renew while queued to signal it still needs the blocks; P only reclaims them after the last valid renewal expires if D actually vanishes.

In a separate, crash-free overload test using the same 20-second deadline, fixed timeouts completed 49/128 requests and lease renewal completed 128/128. That run tests a live-but-queued peer and sits apart from the P-crash table above.

Put the two patches side by side and the policy is clear: fail fast once peer loss is confirmed; when the peer is alive and still owns the request, avoid evicting blocks solely because the wait ran long. Before setting any cleanup rule, establish whether P or D holds the KV at that moment.

## What to test before deployment

A single kill test leaves too much blind. I would split acceptance testing into three buckets:

- **Inject process exit, process hang, and brief network drops separately.** Log first failure, last failure, when D releases KV, and how long endpoint rediscovery takes. Restart the same instance under fresh traffic to verify stale cached addresses stop misrouting requests.
- **Track usable capacity alongside error rate.** Beyond the KV occupancy threshold, record blocks held awaiting transfer, TTFT for new requests, and gateway retry traffic. Faster errors that trigger runaway retries simply move the bottleneck from D to ingress.
- **Keep a healthy-but-congested peer control.** Watch valid renewals and premature evictions, separating three states: a live connection, a progressing transfer, and a request that still needs that KV. Set production thresholds from your own cluster data; treat the two-GPU settings as a baseline reference.

In disaggregated P/D, **how KV moves** is only part of the design. You also have to settle who holds it, when it is confirmed dead, and who gets to reuse the freed capacity. Watch bandwidth on the normal path and reclamation speed on the failure path, and sign off on both separately.
