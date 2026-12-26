---
title: "vLLM Hands Pipeline Transfers to SDMA: Beyond Copy Speed, Avoiding Compute Interference"
permalink: /en/2026/11/16/vllm-rocm-pp-sdma-transport/
date: 2026-11-16T05:39:00+08:00
summary: "MI355X pipeline transfers gain an SDMA path. Walking through the merged commit unpacks its buffers, signals, and lifetimes, and shows why the PR description’s 3.6% throughput gain belongs to the pre-refactor design."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: ["vLLM", "ROCm", "Pipeline parallelism", "Inference systems"]
demo: false
sources:
  - title: "vLLM PR #65658: ROCm PP SDMA hand-off"
    url: "https://github.com/vllm-project/vllm/pull/65658"
  - title: "Merged version: CopyEngineTransport"
    url: "https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/copy_engine.py"
  - title: "Merged version: ROCm SDMA implementation"
    url: "https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/rocm_sdma.py"
  - title: "Review noting that earlier results refer to a different implementation"
    url: "https://github.com/vllm-project/vllm/pull/65658#pullrequestreview-5866318805"
  - title: "Merged version: PP transport tests"
    url: "https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/tests/distributed/test_pp_transport.py"
translated_on: "2026-12-22"
source_sha256: "9a1524709c670143d31e4639a5f2d82b1561f63ddef846b631fe2442d4cde6de"
---

## Keep Data Movement Off the Compute Path

Pipeline parallelism (PP) splits a model's layers across GPUs. Once one card finishes, it hands the intermediate result to the next card so the next stage can start.

On paper, that looks like a simple cross-GPU copy. The real problem is that the copy itself can occupy compute units (CUs) and contend with running matrix multiplications. Bandwidth numbers look fine while compute latency quietly creeps up.

vLLM [PR #65658](https://github.com/vllm-project/vllm/pull/65658) merged at 15:56 Beijing time on November 15, 2026. It wires the SDMA copy engine into the ROCm `gfx950` path, with public experiments targeting MI355X. The idea is straightforward: offload cross-GPU movement to dedicated hardware so CUs stay focused on model math.

After reading the code, one point stands out more than any headline number: **the PR description still reflects an early design, while the merged commit `4244a09e` refactored the entire structure.** The end-to-end gains cited in the description belong to that older version. Below, the implementation walkthrough follows `4244a09e`, and each experiment is tied strictly to its own revision and workload.

## 1. Bandwidth, Compute Interference, and System Gain Are Three Separate Bills

When evaluating a change like this, I recommend separating three questions:

1. How long does moving one block of data take? That is transfer bandwidth.
2. How much does concurrent compute slow down while it moves? That is resource interference.
3. Once inside a full serving stack, how much do throughput and time to first token (TTFT) improve? That is system gain.

Cross-GPU communication can run as a kernel on CUs or on a standalone copy engine. A kernel draws from interconnect and memory bandwidth while competing for CUs meant for the model. SDMA's value lies in cutting that CU contention.

The PR author framed the issue with a pointed microbenchmark: run a large BF16 GEMM on the sender while continuously copying an approximately 201 MiB tensor to another GPU. Ordinary `torch` peer copy slows the concurrent GEMM by 5.1×, starving compute of CU capacity; explicit SDMA barely moves the needle.

That 5.1× figure captures the latency blowup of one GEMM sitting next to that specific copy workload. Inside full-model inference, other layers, scheduling, waits, and local memory traffic dilute the end-to-end gain compared with the microbenchmark. The microbenchmark's baseline is `torch` peer copy, distinct from any specific NCCL/RCCL algorithm; the full-service NCCL numbers come from a separate experiment.

## 2. The PR Description Describes the Old Draft; the Merged Code Changed Shape

A [review comment](https://github.com/vllm-project/vllm/pull/65658#pullrequestreview-5866318805) called this out explicitly: the standalone CLI flag, send thread, shared-memory counters, and old test file in the PR description belong to the early draft, as do the end-to-end and GSM8K results.

| Item | Early design in the PR description | Merged code |
|---|---|---|
| Activation | `--pp-sdma-handoff` | `VLLM_PP_TRANSPORT=copy_engine` |
| Transfer organization | Three receive slots and a send thread | Reuses the unified `CopyEngineTransport` |
| Readiness and reuse | `/dev/shm` counters | GPU memory markers, stream waits, and HSA signals |
| Input/output protection | Description consequently restricted to eager and PP2 | Separate send and receive staging buffers, copied into persistent input tensors |
| Test file | `test_pp_sdma.py` | `test_pp_transport.py` |

Keep the two designs separate: the old three-slot layout and the new signal ring belong to different architectures, and deployment guides should point to `VLLM_PP_TRANSPORT=copy_engine` instead of the obsolete `--pp-sdma-handoff` flag.

On ROCm, the default `auto` mode stays on the existing NCCL path, so SDMA is opt-in. The [mode selection code](https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/__init__.py) contains that branch directly.

## 3. Follow One Tensor Across Three Boundaries

Rather than tossing a raw model output pointer at SDMA, the merged code puts controlled staging buffers between the model and cross-GPU transport. Each transfer step travels this path:

```text
Sender model output
  → local send staging buffer
  → SDMA cross-GPU transfer
  → receiver shared receive buffer
  → receiver persistent input tensor
  → receiver model computation
```

The two extra local copies carry real overhead. What they buy is crisp ownership: hard boundaries on when the model can modify its output and when transport can overwrite a buffer.

### First boundary: Never overwrite the send buffer mid-transfer

The sender's main stream waits for the previous `peer_done` event before writing new output into the send staging buffer, then records `packed` when packing finishes.

The transport side stream waits on `packed` so SDMA never reads half-written data, while the next pack waits on `peer_done` so it never overwrites data SDMA is still reading. The rule is plain: produce everything before moving it, and keep the source buffer locked until the move completes.

### Second boundary: Only the receiver frees the receive buffer

Each transfer step carries an incrementing sequence number N. The send side stream waits for `empty >= N-1`, confirming the receiver has freed the prior round's buffer, before writing again.

The receiver waits for `full >= N` to confirm the cross-GPU copy has landed, copies the payload into its persistent input tensor, and writes `empty = N`.

That release point is the key design choice. Compared with having the model read straight out of a shared slot, the new code hands the shared receive buffer back as soon as the data is safely in an independent persistent input tensor, without waiting for the receiver's entire model segment to finish.

`AsyncIntermediateTensors` defers enqueueing the receive wait and local copy until `.tensors` is actually accessed, letting earlier input prep overlap with transfer. Every dependency stays intact; the wait simply moves to the point of use. See the [send and receive implementation](https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/copy_engine.py) for details.

### Third boundary: Proving completion across runtimes

SDMA submissions go through ROCr's HSA interface while the model runs on HIP/PyTorch streams. The two queue systems run independently, so a returning CPU call establishes no ordering between them.

The [SDMA implementation](https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/vllm/distributed/pp_transport/rocm_sdma.py) ties both sides together in four steps:

1. The CPU enqueues data copies onto SDMA queues behind an unreleased dependency signal.
2. Once the HIP side stream clears the packing and receive-buffer waits, it writes 0 to the dependency signal to release the transfer.
3. After both engines finish their data copies, two 8-byte sequence numbers are written: remote `full` and local `sent`.
4. The side stream waits for `sent >= N`, so the `peer_done` event recorded afterward covers the actual cross-GPU transfer.

That puts a checkable dependency chain between production and transfer, and between transfer and consumption.

Signals live in a 16-entry ring. Before reusing an entry, the code waits for its previous `sent` copy to complete so an early reset never clears a condition for an operation still in flight. Those 16 entries size the rotating signal pool; model activation buffers are allocated separately.

## 4. Why Skip HIP Async Copy and Call HSA Directly

Hardware-adaptation traps tend to hide behind a single convenient API call.

The PR description logs two issues under HIP 7.16: a batch API option preferring the copy engine failed to route device-to-device peer copies to the expected engine, and another NoCU path returned success before data actually finished copying.

The merged code therefore calls `hsa_amd_memory_async_copy_on_engine` directly, explicitly selects engines 2 and 4, splits each tensor into 256-byte-aligned chunks across the two engines, and verifies engine availability on the target GPU beforehand.

Those parameters were tuned for this hardware (MI355X, `gfx950`) and HIP 7.16. On any other AMD GPU or software stack, I would check three things first: data correctness, actual engine selection, and impact on concurrent compute. API labels like "async" or "NoCU" settle nothing on their own; those three measurements decide.

The cost is still plain to see: SDMA frees compute CUs, yet memory and interconnect bandwidth are still consumed, and the two local staging copies remain. It shifts how resources contend; data movement still carries a cost.

## 5. How Fast Is It? Three Layers of Evidence

Splitting the current evidence into three layers keeps everything clear.

First, code facts. Pinned commit `4244a09e` genuinely enables the explicit `gfx950` SDMA path along with its signal and stream synchronization.

Second, the author's early experiments. The PR's microbenchmark reports 64.5 GB/s for SDMA versus 59.3 GB/s for ordinary peer copy—a raw bandwidth edge of just 5.2 GB/s. The real gap shows up on the concurrent GEMM, where latency overhead drops from 411% to 1.4%. That data demonstrates reduced compute interference rather than a jump in raw bandwidth.

End to end, the early design ran MiniMax-M3.1-Flash at TP1×PP2, eager mode, 16K input, and 1 generated token. Across four alternating rounds, mean request throughput rose 3.6% and mean TTFT fell 3.4%. That workload is heavy on long-input prefill, measuring gains in a prefill-intensive regime.

Third, measured gains on the refactored code. Review explicitly asked to rerun benchmarks on the current revision, and the public PR description, comments, and reviews contain no follow-up binding full performance numbers or the small early GSM8K sample back to `4244a09e`. Before picking the new path for deployment, rerun both the benchmark suite and GSM8K on `4244a09e` and decide on its own numbers.

Keeping "sound mechanism," "positive early results," and "merged revision pending fresh measurements" separate takes nothing away from the engineering work.

## 6. Test Coverage and Deployment Boundaries

The [test code](https://github.com/vllm-project/vllm/blob/4244a09e4d403d688c43dad19b895ec95ee2fa18/tests/distributed/test_pp_transport.py) covers PP2 and PP4 transfer chains plus a case verifying that ranks reach a consistent choice when initialization fails on one rank.

The chain test runs 40 steps, alternates row counts, intentionally slows the sender or receiver, and validates tensor shapes and values at the final stage. That specifically flushes out timing bugs like early reads and premature overwrites, doing far more work than a single happy-path copy test.

Execution records need matching revisions too: the four passing runs listed in the PR description targeted the old `test_pp_sdma.py`, while the final diff added the common transport tests to an NVIDIA L4 CI job. Shipping on MI355X calls for an MI355X hardware test run against commit `4244a09e`.

For deployment constraints, the merged code requires TP=1, PCP=1, a single node, and peer access between adjacent PP devices; the ROCm path additionally requires `gfx950` and availability of the selected SDMA engines. The code itself removes the old draft's PP2 and eager limits, though before rolling deeper PP or CUDA graph modes into production, I recommend adding dedicated performance and correctness runs for each configuration.

## 7. Takeaways for Inference Systems Engineering

More than any single-digit percentage gain, I think the lasting value of this PR is how it breaks communication optimization down:

- **Measure interference, not just bandwidth.** A path that looks fast in isolation can pay off alongside GEMM—or stall compute badly.
- **The sync protocol counts as much as the copy API.** Source-buffer protection and receive-completion signals are mandatory; a fast engine happily copies wrong data without them.
- **An extra local copy can simplify safe overlap.** Staging spends local copy bandwidth to decouple model I/O from transport lifetimes; end-to-end numbers settle whether the trade pays off.
- **Pin every benchmark to a code revision.** In async systems, refactors that alter buffers, dependencies, or critical paths shift timing and performance, so old experiments need rerunning with the code.

Handing copies to SDMA is only the opening move. Getting the timing right for producing, moving, consuming, and reusing every block of data—and then measuring it cleanly on the target hardware—is what turns it into real systems engineering.
