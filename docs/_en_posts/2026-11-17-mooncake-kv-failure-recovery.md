---
title: "Why Is Decode KV Still Full After Prefill Goes Offline?"
permalink: /en/2026/11/17/mooncake-kv-failure-recovery/
date: 2026-11-17T05:27:00+08:00
summary: "In a vLLM Mooncake failure experiment, decoder KV fell below half capacity in 5.5 seconds instead of 556. The improvement concerns reclaiming capacity after failure, distinct from normal throughput."
section: explainer
label: "Inference systems"
tags: [vLLM, Mooncake, KV Cache, disaggregated prefill and decode]
demo: false
sources:
  - title: "vLLM #65575: terminate KV pulls when a prefill worker disconnects (merged November 16, 2026)"
    url: "https://github.com/vllm-project/vllm/pull/65575"
  - title: "vLLM #64193: decoder renews leases for KV on the prefiller (merged October 29, 2026)"
    url: "https://github.com/vllm-project/vllm/pull/64193"
translated_on: '2026-12-26'
source_sha256: def734c5e533d4e6c8a4249405a65f8c1e69c771b670f17d15289b00f9ed9fb1
editorial_version: v2
last_modified_at: '2026-12-26'
---


With disaggregated prefill/decode, the loss of prefill (P) need not free decode (D) immediately. D may have allocated KV blocks to requests awaiting transfer responses from P. Those requests make no progress while still occupying memory. If queued requests are sent to the same dead address, a second wave starts waiting.

On November 16, [vLLM #65575](https://github.com/vllm-project/vllm/pull/65575) merged to mainline to address this failure sequence. In the author's two-A800 test, after force-killing P, the time for D's KV occupancy to drop below 50% fell **from 556 seconds to 5.5 seconds**. The two runs differed by just one completed request. **The fix frees the healthy side's capacity sooner by ending stalled requests. It does not resurrect those requests.**

## Why the old version timed out twice

On Mooncake's pull path, D reserves local KV blocks for a request and then pulls data from P. In the old version reproduced by the author, the control connection could continue reconnecting in the background after P exited. The upper layer received no prompt failure signal on which to end requests. The first batch waited for the application timeout. Meanwhile the address cache still pointed to the exited worker. As the first batch freed slots, queued requests filled them and began the same wait.

A single timeout setting cannot address both problems. **Two kinds of state must converge: outstanding pulls and the cached addresses used by subsequent pulls.** Invalidating only the address does not immediately release allocated blocks. Failing one pull without invalidating the address can send later requests back to the stale endpoint.

The patch watches disconnect and reconnect events on D, ends affected pulls according to the existing KV load failure policy, and invalidates the remote address cache entry. Future requests must rediscover the endpoint. For a previously established connection whose peer becomes unresponsive, the patch also uses heartbeats. Requests still in handshake or discovery remain subject to their respective timeouts. Failure modes retain different convergence times, and retries are not guaranteed to succeed.

## Process termination and suspension are different failures

The [PR author's experiment](https://github.com/vllm-project/vllm/pull/65575) used two A800s running DeepSeek-MoE-16B, TP1 on both P and D, and a 30-second KV lease. It sent 128 requests, approximately 2.4 times D's KV capacity. Times below start when the signal was sent.

| Metric | Old version, P terminated | Fixed version, P terminated | Fixed version, P suspended |
|---|---:|---:|---:|
| Stalled requests report failure | 545 s, second wave 1,084 s | 2–4 s | 12–102 s |
| D KV occupancy below 50% | 556 s | 5.5 s | 109 s |
| Completed requests | 53/128 | 54/128 | 53/128 |

Read these numbers as two separate metrics: completion rate measures how many existing user requests survive, while healthy-side reclamation time measures how long the wreckage holds onto resources. Only the latter improved materially here. The results do not establish higher throughput or a significant gain in request success. Nor is 5.5 seconds a commitment for process suspension, network jitter, or large deployments. The patch has an explicit tradeoff: some transient connection errors that once retried transparently may now fail requests earlier.

## Both sides hold KV, with opposite cleanup rules

The earlier [vLLM #64193](https://github.com/vllm-project/vllm/pull/64193) addresses the reverse situation. P has finished computing and holds KV, but D is busy and has not pulled it yet. If P reclaims it on a fixed short deadline, a healthy D may miss the data by the time it reaches that request. Optional lease renewal lets D signal that it still needs the blocks. If D actually disappears, P reclaims them after the last valid renewal expires.

A separate overloaded but crash-free comparison from the author used the same 20-second deadline in both arms. Fixed timeout completed 49/128 and renewal completed 128/128. This illustrates the **live but queued** case and must be kept separate from the previous table. Put the two patches side by side and the policy is clear: fail fast once peer loss is confirmed; when the peer is alive and still owns the request, avoid evicting blocks solely because the wait ran long.

## What to test before deployment

I would use three groups of tests, beyond a single kill test:

- **Inject process exit, suspension, and brief network disconnection separately.** Record first and final request failures, D KV release, and endpoint rediscovery. Restart the same instance and send new traffic to check whether any cached address still misroutes requests.
- **Track usable capacity alongside error rate.** Beyond the KV occupancy threshold, record blocks held awaiting transfer, TTFT for new requests, and gateway retry traffic. Faster errors that trigger runaway retries simply move the bottleneck from D to ingress.
- **Include a healthy but congested peer.** Observe valid renewals and premature reclamation. Distinguish a live connection, a progressing transfer, and a request that no longer needs KV. Set production thresholds from the local cluster's data rather than copying two-GPU settings.

Disaggregated P/D requires a design for **who owns KV, when it is known to be unnecessary, and who can reuse freed capacity**, in addition to **how KV moves**. Check bandwidth on the normal path and reclamation time on failure. Each needs separate acceptance.

Sources checked through **November 17 at 05:27 Beijing time**. Performance and failure results are from the original PR author. We did not independently reproduce them.
