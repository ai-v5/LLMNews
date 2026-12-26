---
title: "Why vLLM Hands Pipeline Transfers to SDMA: Copy Speed and Compute Interference"
permalink: /en/2026/11/16/vllm-rocm-pp-sdma-transport/v1/
date: 2026-11-16T05:39:00+08:00
summary: "A new SDMA path handles pipeline transfers on MI355X. The merged code reveals how buffers and signals coordinate their lifetimes, and why the PR’s 3.6% gain cannot be attributed directly to the final implementation."
section: explainer
label: "Inference systems"
tags: ["vLLM", "ROCm", "Pipeline parallelism", "Inference systems"]
demo: false
sources:
  - title: "vLLM PR #65658：ROCm PP SDMA hand-off"
    url: "https://github.com/vllm-project/vllm/pull/65658"
  - title: "Merged version: CopyEngineTransport"
    url: "https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/copy_engine.py"
  - title: "Merged version: ROCm SDMA implementation"
    url: "https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/rocm_sdma.py"
  - title: "Review noting that earlier results refer to a different implementation"
    url: "https://github.com/vllm-project/vllm/pull/65658#pullrequestreview-5866318805"
  - title: "Merged version: PP transport tests"
    url: "https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/tests/distributed/test_pp_transport.py"
translated_on: "2026-12-03"
source_sha256: 77cf079f6e6a28a5a796de68e7048c96ce8673a1eabe8e07c2165b1c5dd566ed
layout: post
lang: en
version_of: /en/2026/11/16/vllm-rocm-pp-sdma-transport/
alternate: /2026/11/16/vllm-rocm-pp-sdma-transport/v1/
---

## The point is to keep data movement from crowding out computation

Pipeline parallelism (PP) places different model layers on different GPUs. After the first GPU finishes, the next needs the intermediate result before it can continue.

This looks like an ordinary inter-GPU copy. The complication is that **the copy may use compute units and compete with matrix multiplication already in progress**. Bandwidth can look reasonable while computation slows.

vLLM [PR #65658](https://github.com/vllm-project/vllm/pull/65658) merged at 15:56 Beijing time on November 15, 2026. It integrates the SDMA copy engine into the ROCm gfx950 path, with public experiments targeting MI355X. It moves inter-GPU transfers onto dedicated hardware where possible, reducing interference with compute units without changing what the model computes.

One point matters more than the headline number. **The PR description still presents an early design. The final merged implementation has a different structure. End-to-end gains in the description cannot be assigned directly to the new implementation.** We use merge commit `4244a09e` for the implementation and identify the scope of the experiments separately. We reviewed material through 05:39 Beijing time on November 16, covering publicly merged updates in the preceding 24 hours. We did not rerun tests on MI355X.

## 1. Why fast copies do not automatically make inference fast

Consider three questions separately.

1. How long does a block take to move? This measures transfer bandwidth.
2. How much does concurrent computation slow down? This measures resource interference.
3. How much do throughput and time to first token improve in a complete service? This measures system benefit.

The same inter-GPU communication can use a kernel running on compute units or a separate copy engine. A kernel uses interconnect and device-memory bandwidth and may also compete for CUs needed by the model. SDMA seeks to reduce that compute contention.

The PR author illustrates the motivation with a microbenchmark. A large BF16 GEMM runs on the sender while an approximately 201 MiB tensor is repeatedly copied to another GPU. The description reports a substantial increase in GEMM time with ordinary peer copy and little impact with explicit SDMA.

A 5.1× slowdown in GEMM does not imply a 5.1× speedup for the whole model. It describes one computation alongside a particular copy workload. Real inference includes other layers, scheduling, waits, and local memory accesses.

Another detail matters. The ordinary control in the microbenchmark is a `torch` peer copy. The table alone cannot establish equivalent measurements for every NCCL/RCCL version or algorithm. The full-service NCCL comparison is a separate experiment.

## 2. How the merged code differs from the PR description

A [review comment](https://github.com/vllm-project/vllm/pull/65658#pullrequestreview-5866318805) explicitly identifies the mismatch. The standalone CLI switch, send thread, shared-memory counters, and old test file in the description belong to the early design. The end-to-end and GSM8K results come from that version as well.

| Item | Early design in the PR description | Merged code |
|---|---|---|
| Activation | `--pp-sdma-handoff` | `VLLM_PP_TRANSPORT=copy_engine` |
| Transfer organization | Three receive slots and a send thread | Reuses the common `CopyEngineTransport` |
| Readiness and reuse | `/dev/shm` counters | GPU memory markers, stream waits, and HSA signals |
| Input/output protection | Description consequently limited the design to eager and PP2 | Separate send and receive staging buffers, with a copy into persistent input tensors |
| Test file | `test_pp_sdma.py` | `test_pp_transport.py` |

The old three-slot mechanism and the new signal ring therefore cannot be combined into one architecture. The old switch has no place in a current deployment guide.

On ROCm, the default `auto` still takes the existing NCCL path. The new transport requires an explicit choice. The [mode selection code](https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/__init__.py) contains the branch.

## 3. Follow one tensor through the actual design

The final code does more than hand an output pointer to SDMA. It puts controlled staging buffers between the model and inter-GPU transfers.

One transfer step follows this path:

```text
Sender model output
  → local send staging buffer
  → inter-GPU transfer by SDMA
  → shared receive buffer at destination
  → receiver’s persistent input tensor
  → receiver model computation
```

The two additional local copies cost something. They buy explicit ownership. The design defines when the model may modify its output and when communication may overwrite a buffer.

### First boundary: the next step must not overwrite the send buffer early

The sender’s main stream first waits for the previous `peer_done` event, then puts new output in the send staging area. It records `packed` after packing finishes.

The transport-side stream waits for `packed` so SDMA cannot read a partially written result. Conversely, the next packing operation cannot overwrite old data while SDMA is reading it.

This is the sender’s lifetime rule: **finish producing data before transferring it, and keep the source buffer reserved until transfer completes.**

### Second boundary: only the receiver can say the receive buffer is free

Each round has an increasing sequence number N. The send-side stream waits for `empty >= N-1`, confirming the receiver released the previous round, before overwriting it.

The receiver waits for `full >= N` to confirm completion of this round’s cross-device copy. It copies the receive buffer into a persistent input tensor and writes `empty = N`.

The release point matters. The new design need not wait for the receiver’s entire model segment. **Once the data is safely in an independent persistent input tensor, the shared receive buffer is available for the next round.** This gives it a different lifetime from a shared slot the model reads directly.

With `AsyncIntermediateTensors`, the receive wait and local copy are queued only when `.tensors` is actually accessed. Earlier input preparation may then overlap with transfer. The dependency remains, but the wait moves to the point of use. [Send and receive implementation](https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/copy_engine.py)

### Third boundary: proving completion across runtimes

SDMA submission uses ROCr’s HSA interface while the model runs on HIP/PyTorch streams. A CPU call returning does not establish ordering between those queueing systems.

The [SDMA implementation](https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/rocm_sdma.py) connects them as follows.

1. The CPU queues data copies on SDMA with a dependency signal that has yet to be released.
2. Once the HIP-side stream has waited for packing and receive-buffer availability, it writes 0 to the dependency signal, releasing the transfers.
3. After both engines finish their data copies, two 8-byte sequence numbers are written: remote `full` and local `sent`.
4. The side stream waits for `sent >= N`, so the subsequent `peer_done` event covers the actual transfer.

This gives checkable dependencies both between model production and SDMA transfer and between SDMA completion and the receiver’s read.

Signals use a 16-entry ring. Before reusing an entry, the code waits for its preceding `sent` copy to finish. Resetting a signal too early could invalidate a condition for a queued operation. **Sixteen is the number of reusable signal entries, not the number of model activation buffers.**

## 4. Why not call a HIP asynchronous copy function?

This is where a single API call can conceal the hardest part of adapting to hardware.

In HIP 7.16, the PR description reports that a batch API option preferring the copy engine did not route device-to-device peer copies to the expected engine. Another NoCU path reportedly returned success without completing the data copy.

The merged implementation calls `hsa_amd_memory_async_copy_on_engine` directly, explicitly chooses engines 2 and 4, and divides each tensor between them in 256-byte-aligned chunks. It first checks that the engines are available for the target GPU.

These choices apply to this hardware, software version, and implementation. They do not establish a general prescription for every AMD GPU. An API labeled asynchronous or NoCU cannot prove its hardware path. Data correctness, engine selection, and the impact on concurrent computation must also be checked.

SDMA leaves compute CUs free, but memory and interconnect resources are still consumed, and the local packing and copying remain. The change alters the form of resource contention. Data movement still costs time and energy.

## 5. How fast is it? Three kinds of evidence

**First, code facts.** The merged code integrates explicit SDMA on gfx950 with the corresponding signal and stream synchronization. The pinned commit can verify this directly.

**Second, the author’s earlier experiment.** The microbenchmark in the PR description reports 64.5 GB/s for SDMA and 59.3 GB/s for ordinary peer copy. Concurrent sender-side GEMM time rose by 1.4% and 411% respectively. The result chiefly supports reduced compute interference, with a much smaller change in raw bandwidth.

The same description reports that the early design increased mean request throughput by 3.6% and reduced mean TTFT by 3.4% across four alternating comparisons on MiniMax-M3.1-Flash with TP1×PP2, eager execution, 16K input, and just 1 generated token. This experiment emphasizes long-input prefill. It does not represent long-output decoding or every service workload.

**Third, the final implementation’s benefit.** Review explicitly requested rerunning the measurements on the current code. In the public PR description, comments, and reviews examined, we found no follow-up tying the same full set of measurements to the final merge commit. We therefore cannot assign the 3.6% gain to the final version or use the small early GSM8K sample as comprehensive proof of final-version correctness.

A plausible mechanism, positive early data, and verification of the final implementation are three distinct claims. Distinguishing them leaves the optimization’s rationale intact.

## 6. What do the tests verify and what remains?

The final [test code](https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/tests/distributed/test_pp_transport.py) includes PP2 and PP4 transfer chains and a case checking whether all ranks make a consistent choice when initialization fails on one rank.

The chain test runs 40 steps, alternating row counts and deliberately slowing the sender or receiver. The final stage checks tensor shape and values. It specifically stresses early reads and premature overwrites, beyond confirming an ordinary successful copy.

Having these tests in the repository does not establish that all scenarios passed on MI355X. The four recorded passes in the description refer to the old test file. The final diff also adds the common tests to an NVIDIA L4 CI configuration. That cannot replace a physical MI355X result for the final revision.

For deployment, the merged implementation requires TP=1, PCP=1, a single node, and peer access between adjacent PP devices. The ROCm path requires gfx950 and checks that the specified SDMA engines are available. The final transport itself drops the old description’s PP2 and eager restrictions. That does not establish comprehensive performance and correctness validation at arbitrary pipeline depth or in every CUDA graph mode. Check code support, test coverage, and production readiness separately.

## 7. Lessons for inference system design

In our view, the contribution goes beyond a few percentage points. It shows how to break communication optimization down into concrete engineering questions.

- **Measure interference alongside bandwidth.** A fast isolated communication path may be an expensive choice when run alongside GEMM.
- **The synchronization protocol matters as much as the transfer API.** Without protecting the source buffer and establishing receive completion, even a fast engine can deliver incorrect results.
- **An extra copy can make correct overlap easier.** Staging adds local cost while decoupling model input/output lifetimes from communication. End-to-end measurement determines whether it pays.
- **Tie evaluations to the code revision.** Refactoring can change buffers, dependencies, and critical paths. Earlier results do not transfer automatically. In an asynchronous system, similar logic need not yield similar performance or timing.

In short, **assigning copies to SDMA is only the first step. System optimization requires each block of data to be produced, moved, consumed, and reused at the right time, and evidence that these choices improve the service.**
