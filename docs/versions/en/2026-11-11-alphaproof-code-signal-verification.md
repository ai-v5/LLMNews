---
permalink: /en/2026/11/11/alphaproof-code-signal-verification/v1/
title: "AlphaProof Code takes a protocol security proof down to machine code. What must engineers still trust?"
date: 2026-11-11T05:39:00+08:00
summary: "AlphaProof Code connects protocol security claims to compiled libsignal and releases Lean proof artifacts. It demonstrates an independently checkable AI engineering deliverable and exposes the assumptions linking specifications, machine semantics and cryptography to a deployed application."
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
translated_on: "2026-12-03"
source_sha256: 424767850ca7deb038291bd75bda96ac31ad18a418ec02cd5597c997bed14d5c
layout: post
lang: en
version_of: /en/2026/11/11/alphaproof-code-signal-verification/
alternate: /2026/11/11/alphaproof-code-signal-verification/v1/
---

## Why this development matters

When AI writes code, engineers often turn to tests and review to judge its reliability. AlphaProof Code demonstrates another deliverable. AI generates a proof about existing code that an independent checker can verify, connecting a security claim all the way to the compiled program.

On November 10, Google DeepMind published research and Lean verification artifacts for an implementation of the Signal protocol. The official RSS feed dates the announcement to **12:02:28 UTC, or 20:02:28 Beijing time**, within this edition’s 24-hour window. We checked sources through **05:39 Beijing time on November 11, 2026** and pinned the code to `808b4b7ffef198e6a91f71ed776d641a1c236882`. We compared the paper and source statically. **We did not run the Lean build, Comparator or Signal binary.**

The important change is the object at which the proof ends. The public result connects an abstract protocol security property to a specific machine-code execution target. Its engineering value depends both on the validity of the proof and on how well the object, environment and threat model cover the real requirement.

## Identify the object first, down to the binary

The [repository description](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/README.md) identifies libsignal v0.105.4 and spqr v1.6.0. The project connects the existing Rust implementation to a command-line wrapper and compiles an AArch64 Linux executable. The core entry points initialize sessions, send and receive. The proof excludes key generation. Its coverage does not extend to the full mobile app.

The machine-code object is bound through [`cliElfBytes`](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/LibsignalBinary/Specifications/SignalSession/CliElf.lean) to an ELF file pinned by its SHA-256 digest. The main theorem also checks how the code layout, addresses and relocations map onto that file. A reviewer can establish precisely which program was proved, beyond knowing its version name.

This narrows the gap between design and implementation. Even a sound protocol on paper can diverge from its design in serialization, session state updates, memory handling or the compiled output. Proving properties of the target machine code brings those possible deviations into scope. Changing compiler options, linkage or the runtime environment requires establishing the correspondence again.

## How the proof fits together

The public [computational security entry point](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Computational/Theorems/Main.lean) and [symbolic security entry point](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Theorems/Security.lean) follow three broad steps.

1. Specify the security goal. For example, identify which messages should remain confidential after which state disclosures, and which interactions an attacker can arrange.
2. Prove that the machine code implements the state changes described by the Lean model in the given environment.
3. Transfer the model-level security result to execution traces of the binary.

The second step is critical. A secure model alone says little about whether an application implements it. Refinement proofs in the public code establish that connection. The main theorem combines the model’s security with the correspondence to the implementation.

The two security approaches serve different purposes. The symbolic approach treats cryptographic operations as abstract operations with prescribed properties, making it easier to analyze states and interactions. The computational approach relates attack success probability to underlying cryptographic assumptions, query budgets and statistical terms. These provide complementary evidence. Benefits of one approach do not automatically extend to the other.

## AI can write proofs. People still own the acceptance criteria

Lean checks a formal proposition and its proof. If the premises exclude the hard cases, even a long proof cannot recover them. For example, a service reliability claim restricted to “inputs that never fail” may hold formally while saying little that matters for engineering acceptance.

The AlphaProof Code workflow therefore separates specification review from proof generation. The public [Comparator configuration and instructions](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/comparator/README.md) call for checking propositions, the definitions on which they recursively depend and the allowed axioms, then replaying the exported proof in a fresh Lean kernel environment. Comparing only the outer theorem statement would miss dependencies whose definitions change its meaning.

**Our analysis.** AI engineering teams can borrow this acceptance method. Give the task objective a traceable version. The party carrying out the task should not be able to declare success by changing the objective itself. Specifications need to evolve, but each revision should receive a separate review.

A public checking script still needs a secure execution environment. Comparator’s documentation explicitly says specification dependencies remain trusted during checks. A workflow that builds an untrusted solution before preparing the challenge target cannot directly address a threat model involving malicious code tampering. External submissions, software supply chains and automatic merge systems would need build isolation and target protection.

## What remains in the trusted base

Formal verification reduces the need to take individual proof steps on trust. Several assumptions still require review.

- **The Lean checking kernel.** Accepting its verdict depends on the reliability of the checker itself.
- **The specification.** Does it express the security users actually need, or a weaker property that is easier to prove?
- **Machine and process semantics.** Lean’s instruction, memory, loader and system-call models must correspond to the real execution environment. The project places these in an explicit [directory of trusted definitions](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/arm64-semantics/Arm64/Trusted/README.md), separate from derivations the kernel can check.
- **Contracts for external routines.** Hooks provide prescribed behavior for some low-level cryptographic primitives, library functions and output operations instead of executing each instruction of their real implementations. Those contracts and the cryptographic security assumptions still need to hold.
- **Correspondence between the object and its environment.** The pinned binary, symbol extraction, build process and deployment environment all require checking when applying the result.

That gives auditors a clearer focus. They can investigate what the proof establishes, what it assumes and exactly which artifact it covers without reading every line of AI-generated proof.

## Read the security conclusions in context

The [public theorem definitions](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Specifications/Security/Binary.lean) include conditions on contracts, initialization, randomness and collision branches. The [execution trace definitions](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Specifications/Refinement/Statement.lean) explicitly constrain calls and session state. The word “secure” in a theorem name has meaning only under those conditions.

Section 5 adds practical limits. The computational result covers classical adversaries. The symbolic approach allows collision exceptions without quantifying their probability, and the ratchet result does not prove post-quantum post-compromise recovery from SPQR. Side channels, group chats, multiple devices and the complete application environment remain outside the verified scope. The probability bound depends on session size, and a sufficiently loose upper bound can lose its practical value. [Original paper, Section 5](https://deepmind.google/documents/36/Formal_Verification_of_Signal_4.pdf)

These limits determine how teams can reuse the machine-code result. A safety-critical system should compare its own threat model, state lifecycle and deployment differences against the assumptions, identifying the conditions already supported by evidence and those requiring new tests or proofs.

## What the open artifacts deliver and what remains to be demonstrated

The authors report about 6.5 million lines of Lean proof and a four-week project involving five researchers. The four weeks included specification, review and continuously running agents. They do not establish autonomous operation or a fixed labor-saving factor. [Original paper, Section 7](https://deepmind.google/documents/36/Formal_Verification_of_Signal_4.pdf)

The public materials give readers specific checks to perform. The [README](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/README.md) pins tools including Lean and Rust and gives procedures for building, verifying the binary and replaying Comparator. The code generally uses Apache 2.0, while third-party material such as libsignal retains its own licenses. The repository cannot be treated as a single uniformly licensed package.

Our static checks also exposed a familiar issue. Documentation can lag code. For example, the paper mapping table retains older wording about the migration of counterexamples for historical vulnerabilities, while the [specific counterexample declarations](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/BugInjection/Disproofs/Cheval26WeakStateCli.lean) already use the current placed security predicates. Some auxiliary synthetic counterexamples have unfinished parts in a [non-default build target](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/lakefile.lean#L664-L675). That does not imply the main theorem depends on them. We did not treat a documented CI workflow as a verified public build result.

**Our assessment.** AlphaProof Code shows how large volumes of AI-generated work can have an identifiable target, a clear specification and an independent acceptance procedure. Practical value now depends on whether external teams can replay the checks, whether specifications remain auditable and how much it costs to maintain proofs as software changes. As proof generation speeds up, defining the goal, managing the trusted boundary and keeping versions aligned take a greater share of the engineering effort.
