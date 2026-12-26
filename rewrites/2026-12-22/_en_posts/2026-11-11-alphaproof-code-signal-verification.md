---
permalink: /en/2026/11/11/alphaproof-code-signal-verification/
title: "AlphaProof Code: taking a protocol proof to machine code, and what engineers still have to trust"
date: 2026-11-11T05:39:00+08:00
summary: "AlphaProof Code ties Signal protocol security claims to compiled libsignal and releases the Lean proof artifacts. It lets an independent kernel check AI output while putting the spec, machine semantics, crypto assumptions, and app boundaries in plain sight."
last_modified_at: "2026-12-22"
section: explainer
label: "AI and formal verification"
tags: [AlphaProof Code, Lean, Signal, formal verification, agents, software security]
demo: false
sources:
  - title: "Google DeepMind, Introducing AlphaProof Code, 2026-11-10"
    url: "https://deepmind.google/blog/introducing-alphaproof-code/"
  - title: "Google DeepMind official RSS announcement timestamp"
    url: "https://deepmind.google/blog/rss.xml"
  - title: "AlphaProof Code: Verifying Signal’s Security at the Machine-Code Level, 2026-11-10"
    url: "https://deepmind.google/documents/36/Formal_Verification_of_Signal_4.pdf"
  - title: "Public verification artifacts at snapshot 808b4b7"
    url: "https://github.com/google-deepmind/code-verification/tree/808b4b7ffef198e6a91f71ed776d641a1c236882"
  - title: "Main computational security theorem"
    url: "https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Computational/Theorems/Main.lean"
  - title: "Main symbolic security theorem"
    url: "https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Theorems/Security.lean"
  - title: "Comparator checks and limitations"
    url: "https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/comparator/README.md"
translated_on: "2026-12-22"
source_sha256: "77583923f8f7151ce4e678641a4fbabcf8495e80b1ae7078296406e05ce7e2de"
---

## A proof that ends at an identifiable binary

AlphaProof Code ties an abstract protocol security property straight to a compiled machine-code binary. When AI writes code, engineers usually fall back on tests and code review; this project tries a different deliverable: have AI generate a proof about existing code, then let an independent Lean kernel check it.

On November 10, Google DeepMind published this research and its Lean proof artifacts for an implementation of the Signal protocol. The official RSS feed timestamps the post at 12:02:28 UTC (20:02:28 Beijing time), and the source snapshot is pinned at `808b4b7ffef198e6a91f71ed776d641a1c236882`. Judging its engineering value takes two checks: whether the proof goes through, and whether the target, runtime environment, and threat model cover what you actually care about.

## Pinning the target to one ELF file

According to the [repository README](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/README.md), the verified target is libsignal v0.105.4 and spqr v1.6.0. The project wraps the existing Rust implementation in a CLI binary compiled for AArch64 Linux. Its core entry points are session initialization, send, and receive; key generation and the full mobile app sit outside the proof scope.

The exact program is pinned via [`cliElfBytes`](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/LibsignalBinary/Specifications/SignalSession/CliElf.lean) to an ELF file identified by its SHA-256 digest. The main theorem also checks how code layout, addresses, and relocations land in that file. Reviewers can ask about one exact sequence of bytes instead of taking a version tag at face value.

That narrows the gap between design and implementation. A protocol can hold up on paper and still drift in serialization, session state updates, memory handling, or compiled output. Proving the target machine code pulls those deviations inside the boundary of what has to pass. The trade-off is just as plain: change compiler flags, linkage, or the runtime environment, and you have to re-establish the correspondence.

## Three steps from model to binary

The public [computational security entry point](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Computational/Theorems/Main.lean) and [symbolic security entry point](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Theorems/Security.lean) follow the same three-step chain:

1. State the security goal: which messages stay confidential after which state leaks, and which interactions an attacker can schedule.
2. Prove that the machine code, under the specified environment, implements the state transitions of the Lean model.
3. Transfer the model-level security result onto the execution traces of that binary.

Step two carries the most weight. A rock-solid model needs a refinement proof to bridge the gap to real execution; the main theorem then stitches model security and implementation correspondence together.

The two security tracks cover different ground. The symbolic track treats cryptographic primitives as abstract operations with specified laws, which fits state-machine and interaction analysis. The computational track ties attacker success rates to underlying cryptographic assumptions, query budgets, and statistical terms. They give complementary evidence, each standing on its own assumptions.

## AI writes the proof; humans hold the spec

Lean checks whether a formal statement follows from its proof, not whether the statement is worth proving. Rule out the hard cases in the premises, and no amount of proof length brings them back. A reliability theorem restricted to "inputs that never fail" checks out formally and helps nobody ship.

AlphaProof Code separates spec review from proof generation for that reason. Per the public [Comparator config and README](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/comparator/README.md), the checker inspects the theorem statement, every definition it recursively depends on, and the allowed axioms, then replays the exported proof in a fresh Lean kernel. Diffing only the top-level theorem line misses changes to underlying definitions that quietly shift its meaning.

I would lift this acceptance pattern straight into AI engineering workflows. Track the task objective by version, and strip the worker of any right to rewrite the goal and call itself done. Specs still need to evolve, but every edit belongs in its own review.

Watch the checker's own assumptions before deploying it. Comparator's README says spec dependencies stay trusted during checking, and the pipeline builds the untrusted solution before preparing the challenge target—it assumes a cooperative review setting, outside a malicious-tampering threat model. For external submissions, software supply chains, or auto-merge gates, build isolation and target protection are on you.

## Five layers left in the trusted base

Formal verification removes the need to trust proof steps line by line. What remains sits in five places:

- **The Lean kernel.** You accept the verdict because you trust the checker itself.
- **The specification.** Does it capture the security users actually need, or a weaker version that proves more easily?
- **Machine and process semantics.** Lean's instruction, memory, loader, and syscall models have to match the real runtime. The repo puts these in a separate [trusted definitions directory](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/arm64-semantics/Arm64/Trusted/README.md), split off from kernel-checked derivations.
- **External routine contracts.** Hooks stand in for some low-level cryptographic primitives, library calls, and output operations, modeling prescribed behavior instead of stepping through every real instruction. Those contracts and the underlying cryptographic assumptions still have to hold.
- **Artifact-to-environment mapping.** The pinned binary, symbol extraction, build process, and deployment environment all need verification when the result goes live.

Audit time gets a clear target: check what was proved, what was assumed, and which artifact it covers, instead of wading through every line of AI-generated proof.

## Read the verdict with its preconditions

The [public theorem definitions](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Specifications/Security/Binary.lean) bake in conditions on contracts, initialization, randomness, and collision branches; the [execution trace definitions](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Specifications/Refinement/Statement.lean) constrain calls and session state as well. Open those preconditions before reading too much into the word "secure" in a theorem name.

[Section 5 of the paper](https://deepmind.google/documents/36/Formal_Verification_of_Signal_4.pdf) sets out the practical boundaries:

- The computational result targets classical adversaries.
- The symbolic track allows collision exceptions without bounding their probability.
- The ratchet result excludes post-quantum post-compromise recovery from SPQR.
- Side channels, group chats, multi-device setups, and the full application environment sit outside scope.
- Probability bounds scale with session size; once a bound grows too loose, it stops carrying practical signal.

Those limits tell teams how to reuse the work. If you run a safety-critical system, I recommend lining up your own threat model, state lifecycle, and deployment differences item by item—separate what already has machine-code evidence from what still needs new proofs or tests.

## Open artifacts, unproven maintenance cost

Per [Section 7 of the paper](https://deepmind.google/documents/36/Formal_Verification_of_Signal_4.pdf), the project produced roughly 6.5 million lines of Lean proof over four weeks with five researchers. Those four weeks fold in spec writing, review, and continuously running agents—the full cost of a human-agent loop. Reading that number as unattended wall time or a fixed labor-saving multiplier will mislead you.

The public release gives readers a concrete starting point. The [README](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/README.md) pins Lean, Rust, and other tool versions, along with instructions for building, checking the binary, and replaying Comparator. The repo's own code is generally Apache 2.0 while third-party material like libsignal keeps its own licenses, so audit the two separately before pulling it in.

Comparing the paper and the source statically surfaces a familiar drift: docs lag code. The paper's mapping table still uses older phrasing on the migration status of historical vulnerability counterexamples, while the [actual counterexample declarations](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/BugInjection/Disproofs/Cheval26WeakStateCli.lean) already use the current placed security predicates. Some auxiliary synthetic counterexamples also retain unfinished parts, tucked into a [non-default build target](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/lakefile.lean#L664-L675) separate from the default build. The docs also mention a CI workflow; real build outcomes still depend on external replay.

The direction worth watching in AlphaProof Code is pairing large-scale AI output with a pinned target, a clear spec, and an independent acceptance path. How far this goes next comes down to three questions: whether outside teams can replay the build cleanly, whether specs stay auditable over time, and what proof maintenance costs when the software changes. As proof generation speeds up, engineering effort shifts squarely toward writing the target, guarding the trusted boundary, and keeping versions aligned.
