---
layout: post
title: "CUDA 13.5 breakdown: Which execution boundaries inference systems should retest now that Rubin is GA"
date: 2026-11-05T05:50:00+08:00
summary: "CUDA 13.5 delivers more than GA support for Vera Rubin. Resource allocation, cross-GPU Tile communication, device-resident control values, and graph execution all move forward, each bounded by driver, topology, shape, and wrapper contracts. Using the official docs and pinned CCCL v3.5.0 source, we break down what to test during an upgrade evaluation and what to watch for."
last_modified_at: "2026-12-22"
section: explainer
label: "GPU software stack"
tags: ["CUDA", "NVIDIA", "Inference systems", "GPU", "CUDA Graph", "Compilers"]
demo: false
sources:
  - title: "Official CUDA 13.5 release overview"
    url: "https://developer.nvidia.com/blog/nvidia-cuda-13-5-brings-nvidia-vera-rubin-ga-support/"
  - title: "CUDA Toolkit 13.5 Release Notes"
    url: "https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html"
  - title: "MPS v3 interface"
    url: "https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html"
  - title: "CUDA Tile IR programming model"
    url: "https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html"
  - title: "CCCL v3.5.0 Release"
    url: "https://github.com/NVIDIA/cccl/releases/tag/v3.5.0"
  - title: "CCCL v3.5.0 batched Top-K API and constraints"
    url: "https://github.com/NVIDIA/cccl/blob/v3.5.0/cub/cub/device/device_batched_topk.cuh"
  - title: "cuda.core 1.2.0 Release Notes"
    url: "https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html"
permalink: /en/2026/11/05/cuda-135-execution-boundaries/
translated_on: "2026-12-22"
source_sha256: "7344f862c3cb733f0a0e88a7ad944909fe696d06d3eb967e8b3ebebe8ce91777"
---

At 02:46:07 Beijing time on November 5, 2026, NVIDIA published its CUDA 13.5 technical overview (the timestamp matches both `article:published_time` and JSON-LD on the page; the displayed US local date is November 4). This release moves Vera Rubin from early development to GA, alongside matching updates to resource management, Tile programming, tools, and libraries. [Official article](https://developer.nvidia.com/blog/nvidia-cuda-13-5-brings-nvidia-vera-rubin-ga-support/)

For inference teams, the most useful question is straightforward: which layer gained a new capability, and which existing execution assumptions need to be retested? Treating the release as "upgrade CUDA and go faster" misses the conditions that actually govern gains and pitfalls. Below, we walk through each layer using the official CUDA 13.5 interface documentation and the pinned CCCL v3.5.0 source. NVIDIA docs under `latest` keep evolving, so save snapshots when archiving results for reproduction.

## 1. Split "support" into four layers instead of treating the compatibility floor as the feature floor

CUDA 13.5 pairs with the R620 driver branch. The release notes draw a clear line: existing CUDA 13.x applications run on R580 or later when minor-version compatibility rules are met, while new 13.5 features and newly enabled platforms require an R620 or newer driver that supports them. The Toolkit also stopped bundling driver installation automatically back in 13.4 on Linux and 13.1 on Windows. [Driver compatibility](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html#cuda-driver)

When evaluating an upgrade, I would split "support" into four separate questions and check them in order:

1. Platform support: Is the target GPU, operating system, and driver combination on the supported list?
2. Program execution: Can the current driver load the compiled binary, and do existing interfaces satisfy compatibility rules?
3. Feature availability: Does the stack clear the higher hardware and driver bar for new APIs, communication paths, or compilation flows?
4. Workload benefit: Which implementation does the app actually execute, and do cost and latency improve under the target request distribution?

Clearing one layer only confirms that layer's requirement. The right Toolkit inside a container still depends on the host driver to unlock new features; a clean startup still calls for checking runtime traces to confirm which operator path ran. Production acceptance should record at least the host driver, GPU architecture, key library versions, compilation target, and actual execution path rather than keeping just an image tag.

Component dates are worth keeping straight, too: CCCL 3.5.0 shipped on October 7, and cuda.core 1.2.0's release notes list September 2. Both belong in a CUDA 13.5 upgrade evaluation, though each was released before November 4. [CCCL release](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0), [cuda.core release record](https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html)

## 2. Resource management: guaranteed capacity, borrowing, and reclamation are three separate problems

GPU sharing goes well beyond packing several processes onto one card. Online inference, offline evaluation, and background jobs arrive on very different patterns, so allocation policy has to balance minimum service capacity against utilization of idle headroom.

CUDA 13.5's locality-domain partitions offer two modes: equal SM counts, or including extra SMs inside each domain. The second option exposes more allocatable compute, though SM counts can vary by domain, so schedulers have to query each partition's actual capacity before dispatching work. [Runtime resource interface](https://docs.nvidia.com/cuda/cuda-runtime-api/cuda_runtime_api/group__CUDART__EXECUTION__CONTEXT.html)

Equal partitions keep symmetric scheduling simple; unequal partitions require capacity-aware dispatch. Splitting work into fixed equal shares on unequal partitions lets the slowest partition stall the whole batch. Extra SMs enlarge the resource pool, while synchronized batch speedup depends on whether the slowest branch gets faster.

Then there is MPS v3. Upgrading the Toolkit leaves protocol v2 as the default; turning on v3 requires explicitly selecting protocol version 3. [Enablement conditions](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#enabling-mps-v3)

MPS v3 exposes two distinct knobs:

- Time-slice weights adjust each server's compute time-slice length. Actual GPU utilization still depends on workload shape, so operations tooling should avoid converting a 50% weight into a guaranteed half-card throughput budget.
- Static SM partitions configure borrowing and lending capacity separately, with both disabled by default. A partition can lend only when zero clients are attached; an attached client sitting idle does not qualify. Services with hard exclusive-capacity commitments still need dedicated partitions rather than shareable ones.

Those rules come from the [MPS v3 interface documentation](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#sm-partition-load-balancing). Two more hard deployment constraints belong in the design doc up front: locality domains and static SM partitioning are mutually exclusive on the same server, and time-slice controls are restricted at runtime. Global `compute-policy` must be set before creating any server and cannot change while any server entry exists; per-server `timeslice-pct` can only change before startup or when no clients are attached, and an attached client in any namespace rejects the update. [Partition exclusion](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#locality-domains), [conditions for settings changes](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#changing-settings)

Steady-state average throughput tells you very little about this mechanism. I would let background jobs consume spare capacity first, then send in online traffic and watch tail latency during reclamation. Client exit and reattachment, batch bursts, and mixes of communication-heavy and compute-heavy workloads should all be covered. Elasticity pays off when load shifts, so measure its risk there too.

## 3. Inter-GPU Tile and SIMT interoperability push the fusion boundary forward without removing deployment gates

CUDA Tile divides cross-GPU memory access into unicast and multicast: unicast relies on NVLink connectivity between participating GPUs, while multicast also requires an NVSwitch fabric supporting NVLink SHARP. Memory mappings and pointers must be set up before kernel launch. [Tile cross-GPU model](https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html#multi-gpu-communication)

That opens the door to packing compute and inter-GPU operations into a more continuous execution path, trimming inter-stage launches, global memory round trips, and scheduling handoffs. Total data moved stays the same, and hardware requirements remain tied to NVLink or NVSwitch topologies.

Fusion still cuts both ways. Producers can hand data to consumers sooner, which also couples their progress more tightly. For fair comparisons, I would lock topology, numerical semantics, and total work, then track communication wait, resource occupancy, and end-to-end completion time separately. Fewer launches can still finish slower if register usage climbs or one slow participant holds up the rest.

The other addition is preview support for calling SIMT library functions from Tile. For now it covers functions provided by supported NVIDIA libraries and excludes arbitrary user-defined device functions. Generated bytecode skips direct driver JIT and must be compiled and linked with the corresponding tools and Tile library into a cubin. NVIDIA also specifies that 13.5 preview bytecode is incompatible with future releases such as 13.6, and companion libraries ship separately and can lag the Toolkit. [Interoperability and compatibility limits](https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html#simt-interoperability)

Rubin GA and the Tile-SIMT preview sit at different maturity tiers. The safer rollout is to pilot one operator with a clean baseline, pin the toolchain and library versions together, and keep the existing path intact. Treating a preview interface as a durable plugin ABI turns today's optimization work into migration debt on the next upgrade.

## 4. Device-resident control values cut one host round trip; shape bounds still apply

CCCL 3.5's `cuda::args::deferred` lets a reduction read its element count directly from device memory. When a filter computes the valid element count, the next reduction can consume it without copying that count back to the CPU first; a captured graph can then read different counts across replays without updating or recapturing the graph for that change. [CCCL 3.5 release notes](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)

This targets a common control dependency in inference pipelines: the GPU already knows how much work comes next, yet the CPU waits for the value, builds launch arguments, and sends the next command back. The shorter each stage, the more obvious that round trip becomes.

What turns dynamic is the valid element count for the current run; buffer capacity, argument bounds, and algorithm input ranges still apply. In practice, separate allocated capacity from valid length: size allocations to a provable upper bound, execute only over the valid slice, and handle overflows explicitly.

Evaluate the whole pipeline here. Saving one host sync while allocating an oversized temporary workspace for a single upper bound can shrink concurrency enough to wipe out the local win. Track CPU wait, GPU gaps, peak temporary storage, and completion latency at target concurrency together.

## 5. Batched Top-K's hard constraints decide whether it fits your sampling path

The release post pairs batched Top-K with token selection and sparse attention, though application labels tell you little about fit; API constraints make the decision.

In the pinned CCCL v3.5.0 source, `DeviceBatchedTopK`'s public API documentation scopes initial support to small segments that fit inside one thread block, requires a compile-time upper bound on size, and is constrained by shared memory capacity. Interface checks also require callers to explicitly accept nondeterministic, unsorted output, with no guaranteed tie-breaking order. [v3.5.0 API and checks](https://github.com/NVIDIA/cccl/blob/v3.5.0/cub/cub/device/device_batched_topk.cuh)

Once candidate spaces exceed that envelope, callers need segmented selection followed by a merge, or a different implementation altogether. Before swapping anything in, I would check three properties separately: whether the selected set is correct, how equal scores break ties, and whether output is sorted. Order barely matters if a downstream op only consumes an unordered candidate set; samplers and test workflows that depend on stable ordering or deterministic ties will shift results. Keep performance and behavioral regression sign-offs separate.

In the same release, `DeviceScan` adds run-to-run reproducible floating-point summation, scoped to the same GPU, input, and build configuration. Cross-GPU-model consistency and full-model determinism fall outside that guarantee. [CCCL determinism notes](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)

## 6. Python wrappers carry their own contracts; skip extrapolating from the C API

The release article mentions graph capture for native batched 1D copy alongside Python's `copy_batch()`. Reading them together makes it easy to assume the Python wrapper picked up the exact same capability.

Check the cuda.core 1.2.0 release notes for the actual contract: `copy_batch()` explicitly rejects graph capture and forbids aliasing among copies in a batch, while its PDL interface requires compute capability 9.0 or higher. Those rules belong to the Python package itself, so the Toolkit version alone hides them. [cuda.core 1.2.0 notes](https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html)

Version gaps and semantic adaptation routinely sit between similarly named APIs across layers. For graph execution, run the minimal check directly through the wrapper the service calls; signing off a Python service off a passing C++ sample invites surprises. Log package versions, bindings, driver, default stream, buffer lifetimes, and capture state as part of the reproducible environment.

## 7. Pick upgrade tests by bottleneck rather than version number

I would choose what to test first based on where the system actually hurts:

- Noticeable host scheduling gaps: validate device-resident control values, graph reuse, and batched ops first, and watch request latency.
- Expensive inter-GPU stage handoffs: pick one operator that chains compute and communication, verify topology first, then benchmark fused against unfused.
- Low utilization on shared GPUs: add reclamation and tail-latency tests for elastic capacity instead of trusting steady-state average throughput as a service guarantee.
- Custom Top-K or scan kernels in maintenance: align shape, sorting, tie-breaking, and numerical reproducibility requirements before considering a swap.

Keep a rollback environment ready, validate outputs and error paths first, and benchmark performance last. Teams writing custom Tile kernels should pay extra attention to the release notes' known issues, including loop-carried load results and certain large indices that can cause wrong outputs or miscompilation. Run targeted tests wherever those constructs appear; a clean compile is far from clearance. [CUDA 13.5 known issues](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html#known-issues)

CUDA 13.5 points in a clear engineering direction: tighter control over resource allocation, closer coupling between communication and compute, and fewer host round trips for dynamic execution. The trade-off is just as clear: the more control moves down into the runtime, compiler, and device, the more rigorously applications have to bake topology, shape, numerical, and lifetime constraints into their acceptance criteria.
