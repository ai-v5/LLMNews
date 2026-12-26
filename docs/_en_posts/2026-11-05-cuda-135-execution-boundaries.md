---
layout: post
title: "CUDA 13.5 in depth: What inference systems should retest as support for Rubin reaches GA"
date: 2026-11-05T05:50:00+08:00
summary: "CUDA 13.5 goes beyond general availability for Vera Rubin. Resource allocation, inter-GPU communication inside Tile, GPU-resident control values and graph execution all advance, subject to driver, topology, shape and compatibility limits. We examine the official documentation and pinned source to identify what is worth testing and what cannot be extrapolated."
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
translated_on: '2026-12-26'
source_sha256: e36ff901908febed542445d6cfe16da3ceeda92609e2095c91458767c8e388e4
editorial_version: v2
last_modified_at: '2026-12-26'
---


At 02:46:07 Beijing time on November 5, 2026, NVIDIA published its CUDA 13.5 technical overview (the timestamp matches both `article:published_time` and JSON-LD on the page; the displayed US local date is November 4). This release moves Vera Rubin from early development to GA, alongside matching updates to resource management, Tile programming, tools, and libraries. [Official article](https://developer.nvidia.com/blog/nvidia-cuda-13-5-brings-nvidia-vera-rubin-ga-support/)

For inference teams, the most useful question is straightforward: which layer gained a new capability, and which existing execution assumptions need to be retested? A blanket expectation that upgrading CUDA will improve speed misses the conditions that determine the gains and risks.

Below, we walk through each layer using the official CUDA 13.5 interface documentation and the pinned CCCL v3.5.0 source. The evaluation framework below is our analysis. It does not report workload gains measured by NVIDIA, and we ran no performance experiments on Rubin or other GPUs.

## 1. Four meanings of support: compatibility and feature availability have different floors

CUDA 13.5 pairs with the R620 driver branch. The release notes draw a clear line: existing CUDA 13.x applications run on R580 or later when minor-version compatibility rules are met, while new 13.5 features and newly enabled platforms require an R620 or newer driver that supports them. The Toolkit also no longer bundles driver installation automatically, a change dating to 13.4 on Linux and 13.1 on Windows. [Driver compatibility](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html#cuda-driver)

Track four questions separately:

1. Platform support: Is the target GPU, operating system, and driver combination on the supported list?
2. Program execution: Can the current driver load the compiled binary, and do existing interfaces satisfy compatibility rules?
3. Feature availability: Does the stack clear the higher hardware and driver bar for new APIs, communication paths, or compilation flows?
4. Workload benefit: Which implementation does the app actually execute, and do cost and latency improve under the target request distribution?

Each step is more restrictive. The right Toolkit in the container does not ensure the host driver implements all new features. Successful startup does not establish which operator path ran. Production acceptance should record at least the host driver, GPU architecture, key library versions, compilation target, and actual execution path rather than keeping just an image tag.

A component featured in a release may have appeared earlier. **CCCL 3.5.0 was released on October 7**, and **cuda.core 1.2.0's release notes give September 2**. Both belong in a CUDA 13.5 upgrade assessment, but neither first emerged as an independent development on November 4. [CCCL release](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0), [cuda.core release record](https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html)

## 2. Resource management: guaranteed capacity, borrowing, and reclamation are three separate problems

GPU sharing goes well beyond packing several processes onto one card. Online inference, offline evaluation, and background jobs arrive on very different patterns, so allocation policy has to balance minimum service capacity against utilization of idle headroom.

The 13.5 locality-domain partitions let an application choose equal numbers of SMs or include the extra SMs in each domain. The latter covers more allocatable resources, but SM counts can differ by domain. Query the actual partition capacities before assigning work. [Runtime resource interface](https://docs.nvidia.com/cuda/cuda-runtime-api/cuda_runtime_api/group__CUDART__EXECUTION__CONTEXT.html)

**Our analysis.** Equal partitions simplify symmetric scheduling. Unequal partitions require capacity-aware dispatch. If each receives the same fixed task count, the slowest partition can determine completion time for the batch. Making more SMs available changes a resource constraint. It does not demonstrate that synchronized work automatically accelerates.

MPS v3 requires explicitly selecting protocol version 3. The default remains v2, including after a Toolkit upgrade. [Enablement conditions](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#enabling-mps-v3)

MPS v3 also offers two different controls:

- Time-slice weights adjust each server's compute time-slice length. They do not guarantee the same percentage of GPU utilization.
- Static SM partitions can configure borrowing and lending capacity separately. A lending partition must have **no attached clients**. An attached but temporarily idle client does not qualify. Borrowing and lending are both disabled by default.

These conditions come from the [MPS v3 interface documentation](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#sm-partition-load-balancing). An operations system should not translate a 50% weight into a guaranteed half-card throughput purchase. Likewise, a shareable partition cannot substitute for a commitment to exclusive capacity.

Two more hard deployment constraints belong in the design doc up front: locality domains and static SM partitioning are mutually exclusive on the same server, and time-slice controls are restricted at runtime. Set global `compute-policy` before creating any server. It cannot change while a server entry exists. Per-server `timeslice-pct` can change only before startup or when no clients are attached. An attached client in any namespace causes rejection. [Partition exclusion](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#locality-domains), [conditions for settings changes](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#changing-settings)

I would let background jobs consume spare capacity first, then send in online traffic and watch tail latency during reclamation. Average throughput of two services at steady state misses this effect. Also cover client exit and reattachment, traffic bursts and a mix of communication-heavy and compute-heavy tasks. **Elasticity delivers its benefits under load changes, which is where its risks should be measured too.**

## 3. Inter-GPU Tile and SIMT interoperability push the fusion boundary forward without removing deployment gates

CUDA Tile divides cross-GPU memory access into unicast and multicast: unicast relies on NVLink connectivity between participating GPUs, while multicast also requires an NVSwitch fabric supporting NVLink SHARP. Memory mappings and pointers must be set up before kernel launch. [Tile cross-GPU model](https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html#multi-gpu-communication)

This allows compute and inter-device operations to occupy a more continuous execution path. Potential savings include launches between stages, trips back to global memory and scheduling handoffs. It does not remove data transfer volume or confer equivalent capabilities on arbitrary PCIe multi-GPU systems or cross-host networks.

Fusion cuts both ways. Producers can hand data to consumers sooner, which also couples their progress more tightly. Compare implementations on the same topology with the same numerical semantics and work. Measure communication waits, resource occupancy and end-to-end completion separately. A kernel with fewer launches can still lose if it uses more registers or a slow participant stalls other GPUs. This hypothesis requires measurement.

The other addition is preview support for calling SIMT library functions from Tile. For now it covers functions provided by supported NVIDIA libraries and excludes arbitrary user-defined device functions. The bytecode cannot go directly to the driver JIT. The tools and Tile library must compile and link it into a cubin. NVIDIA explicitly says this 13.5 preview bytecode is incompatible with future versions such as 13.6. Associated libraries ship separately and can arrive after the Toolkit. [Interoperability and compatibility limits](https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html#simt-interoperability)

Rubin GA and the Tile-SIMT preview sit at different maturity tiers. The safer rollout is to pilot one operator with a clean baseline, pin the toolchain and library versions together, and keep the existing path intact. Treating a preview interface as a durable plugin ABI turns today's optimization work into migration debt on the next upgrade.

## 4. Device-resident control values cut one host round trip; shape bounds still apply

CCCL 3.5's `cuda::args::deferred` lets a reduction read its element count directly from device memory. When a filter computes the valid element count, the next reduction can consume it without copying that count back to the CPU first; a captured graph can then read different counts across replays without updating or recapturing the graph for that change. [CCCL 3.5 release notes](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)

This targets a common control dependency: the GPU already knows how much work comes next, yet the CPU must wait, assemble arguments and send them back. In pipelines made of very short stages, the round trip can stand out more than the arithmetic.

A dynamic count does not mean unlimited graph shapes. Buffer capacity, argument bounds and the algorithm's input range still apply. Distinguish **allocated capacity** from **valid length on this invocation**. Allocate against a demonstrable bound, process valid elements only and handle excess explicitly.

Evaluate the whole pipeline here. Saving one host sync while allocating an oversized temporary workspace for a single upper bound can shrink concurrency enough to wipe out the local win. Track CPU wait, GPU gaps, peak temporary storage, and completion latency at target concurrency together.

## 5. Batched Top-K's hard constraints decide whether it fits your sampling path

NVIDIA links batched Top-K with token selection and sparse attention, but **the concrete API constraints matter more than the application label**.

In CCCL v3.5.0, the public `DeviceBatchedTopK` API initially targets small segments that fit within one thread block, requires a size upper bound known at compile time and is constrained by shared memory capacity. Interface checks also require the caller to explicitly accept nondeterministic, unsorted output. Tie-breaking has no fixed order. [v3.5.0 API and checks](https://github.com/NVIDIA/cccl/blob/v3.5.0/cub/cub/device/device_batched_topk.cuh)

For larger candidate spaces, a mechanical replacement of an existing Top-K call without checking shapes is unsafe. The caller may need segmented selection followed by a merge, or a different implementation. The API does not implement these design decisions on the caller's behalf.

Check three properties separately: correctness of the selected set, tie-breaking among equal scores and output ordering. An unordered candidate set may satisfy a downstream operator. A sampler or test relying on stable order or deterministic ties can produce different results. Performance and behavioral regression need separate acceptance outcomes.

In the same release, `DeviceScan` adds run-to-run reproducible floating-point summation, scoped to the same GPU, input, and build configuration. It establishes neither consistency across GPU models nor deterministic whole-model output. [CCCL determinism notes](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)

## 6. A Python wrapper has its own contract

The CUDA article discusses both graph capture for native batched 1D copy and the Python `copy_batch()` API. Their appearance together can suggest incorrectly that the Python wrapper supports everything the underlying API supports.

The **cuda.core 1.2.0** release notes explicitly reject graph capture for `copy_batch()` and rule out aliasing among copies within a batch. Its PDL interface requires compute capability 9.0 or higher. These are conditions of the Python package. The Toolkit version alone cannot establish them. [cuda.core 1.2.0 notes](https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html)

**Our analysis.** Features with similar names across layers often require version and semantic adaptation. For graph execution, a minimal test should cover the wrapper actually invoked by the application. A passing C++ example does not verify a Python service. Log package versions, bindings, driver, default stream, buffer lifetimes, and capture state as part of the reproducible environment.

## 7. Choose upgrade tests by bottleneck

Select evaluations for this release according to the problem:

- Noticeable host scheduling gaps: validate device-resident control values, graph reuse, and batched ops first, and watch request latency. Observe actual request latency.
- **Expensive inter-GPU stage transitions.** Pick an operator whose communication and computation can run in sequence, verify the topology, then compare fused and unfused paths.
- **Low utilization on shared GPUs.** Test reclamation and tail latency for elastic capacity. Average throughput is insufficient evidence of a service guarantee.
- Custom Top-K or scan kernels in maintenance: align shape, sorting, tie-breaking, and numerical reproducibility requirements before considering a swap.

Keep a rollback environment ready, validate outputs and error paths first, and benchmark performance last. For custom Tile kernels in particular, the release notes list known issues involving loop-carried load results and certain large indices that can produce incorrect results or miscompilation. Test these constructs directly where used. Successful compilation alone is insufficient. [CUDA 13.5 known issues](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html#known-issues)

CUDA 13.5 points in a clear engineering direction: tighter control over resource allocation, closer coupling between communication and compute, and fewer host round trips for dynamic execution. The trade-off is just as clear: the more control moves down into the runtime, compiler, and device, the more rigorously applications have to bake topology, shape, numerical, and lifetime constraints into their acceptance criteria.

## Source scope and unverified results

We consulted materials through November 5, 2026, Beijing time. The newly public CUDA 13.5 article is our starting point, supplemented by version and interface references. Earlier independent component dates are identified separately. CCCL links are pinned to v3.5.0. NVIDIA documentation marked `latest` can change, so preserve the corresponding revision when reproducing results.

We did not test Rubin, mixed workloads under MPS, Tile cross-GPU fusion or the various Python/C++ combinations. Gains in throughput, tail latency and cost for particular models remain unverified. This article provides a bounded evaluation approach rather than a promise of production capacity or compatibility.
