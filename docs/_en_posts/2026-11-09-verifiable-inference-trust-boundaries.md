---
title: "Weekly Feature | Can an AI Answer Prove Its Origin? Four Boundaries of Verifiable Inference in FlashProve"
date: 2026-11-09T04:40:00+08:00
summary: "FlashProve brings proofs of large-model inference within reach of engineering research. Throughput, model identity, acceptance policy and formal verification each provide different guarantees. Understanding them reveals what an inference proof establishes."
section: weekly
label: "Verifiable inference"
tags: [Verifiable inference, Zero-knowledge proofs, Formal verification, MoE, FlashProve]
demo: false
sources:
  - title: "Anthropic: Progress on provable inference for large language models, 2026-11-02"
    url: "https://www.anthropic.com/research/provable-inference"
  - title: "FlashProve technical report, November 2026"
    url: "https://www.anthropic.com/document/flashprove-technical-report"
  - title: "FlashProve v0.16.0 pinned source snapshot"
    url: "https://github.com/anthropics/FlashProve/tree/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c"
  - title: "How it works: proof statements and acceptance policies"
    url: "https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/how-it-works.md"
  - title: "Performance: measurement conditions, costs and reproduction limits"
    url: "https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/performance.md"
  - title: "What is proved: scope of formal guarantees"
    url: "https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/what-is-proved.md"
  - title: "Known limits: deployment and security boundaries"
    url: "https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/known-limits.md"
permalink: /en/2026/11/09/verifiable-inference-trust-boundaries/
translated_on: '2026-12-26'
source_sha256: ab74a53533ca9834bb7bada57dec0f6b7137b4b911e9a5993bf666365fbd25c7
editorial_version: v2
last_modified_at: '2026-12-26'
---


## Why this matters this week

Once LLMs enter workflows through platforms, routers, and agents, callers usually see only a block of text and a model name. A good answer cannot establish that the model they bought produced it. Complete logs cannot establish that every recorded step occurred. Inference services have to answer a question more basic than model intelligence: **did this computation follow the model and rules agreed in advance?**

On November 2, Anthropic introduced FlashProve, a research prototype for verifying large mixture-of-experts inference with succinct zero-knowledge proofs, and published the code and Lean formalization. That makes checkable evidence of computation delivered by the provider worth examining this week. [Announcement](https://www.anthropic.com/research/provable-inference)

This article reviews public material accessed by early November 9, Beijing time. We did not reproduce performance or conduct a security audit. The source is pinned to commit `9e2bdd8ff5bf9c62f18263d7dac189b0400b260c`, whose README identifies version **0.16.0**. The commit dates to October 30 and the article was released November 2. The project describes itself as an unmaintained research artifact that does not accept contributions. It makes no production-support commitment. [Project snapshot](https://github.com/anthropics/FlashProve/tree/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c)

The advance deserves attention, provided that **identity anchors, mathematical statements, program implementations and deployed services** stay distinct. Saying that AI outputs can now be proved true both misrepresents the work and claims guarantees beyond its scope.

## Background: rerunning the model is too expensive for clients

The most direct check would grab the weights, feed in the same input, rerun inference, and diff the outputs. The weights may be private and the model very large. Requiring each customer to maintain an inference cluster would defeat much of the point of a cloud service.

Verifiable inference redistributes the work. The server generates an expensive proof and the client checks a comparatively small object. Zero knowledge aims to protect undisclosed weights, while succinctness makes verification cheaper than redoing the computation. “Zero knowledge” has a specific object. Inputs, outputs, model architecture and all runtime side channels do not disappear. [Technical report, §§1–3](https://www.anthropic.com/document/flashprove-technical-report)

**Our interpretation.** Think of a receipt for a computation. It does not certify the truth of the answer. Even a correctly executed model may calculate incorrectly, cite bad material or faithfully carry out an unreasonable request. Verifying execution and assessing answers both require investment.

## How it works: commit, prove, verify

FlashProve divides the work into three stages.

1. **Commit.** The server commits to a set of weights and publishes a commitment identifier alongside public configuration. Subsequent proofs use this anchor, preventing arbitrary changes of weights on each request.
2. **Prove.** For a request and specified output positions, the prover shows that computation satisfies the acceptance rule. The rule can require an exact match or allow some deviation.
3. **Verify.** The client checks the proof using the agreed commitment, configuration, inputs, and outputs, without holding the original weights.

Under the hood, hashes, Merkle trees, and the Fiat–Shamir transform turn an interactive oracle proof into a noninteractive proof. Sumcheck, lookup arguments, and related tools compress the massive execution relation into checkable constraints. Verification does not ask another language model to read the answer and vote on its truth. [Implementation guide](https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/how-it-works.md)

The design fits MoE well because each token activates only a subset of experts. The technical report also discusses streaming weights layer by layer and batching. “Proving a large model on one GPU” therefore does not imply that all weights fit on one accelerator, let alone that an ordinary single GPU can economically run the entire service. [Technical report, §§5–6](https://www.anthropic.com/document/flashprove-technical-report)

## Boundary 1: proofs bind to weights, not to brands

Suppose a server commits to weights and hands back a valid proof. What passes verification is narrow and concrete: for the model defined by that commitment, the checked statement satisfies the agreed rule.

Who guarantees that commitment matches an official model version? If the server under audit supplies both the commitment identifier and the proof on the fly, it can pick a different model and honestly prove it ran that one. Cryptography does not perform identity registration for the user.

The project states explicitly that you must fetch the commitment identifier from a trusted party and safeguard the public configuration with equal care. Proofs cover selected token positions only. They do not automatically establish that the reply is complete or bind it to a client identity or time. [Known limits](https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/known-limits.md)

For a working acceptance pipeline, a model publisher or independent auditor needs to maintain a verifiable mapping of version, configuration, and commitment, including updates and revocations. Proofs reduce reliance on honest server execution, yet the identity anchor still needs an independent root.

Likewise, an auditor checking only some requests must define sampling and coverage separately. Compliant proved requests cannot establish compliance across all traffic.

## Boundary 2: YES and WITHIN LIMITS mean different things

This detail is easy to miss in the project documentation and especially important.

The **exact-match policy** requires each checked token to be the committed integer model's top choice at that position. The **clipped-gap policy** scores the logit gap between a candidate token and the top token, bounding both the clipped mean cost and the outlier count. Acceptance under this rule means deviation is within the agreed limits. It does not require token-by-token equality with the model’s top choices. Both outcomes can return process exit code 0, but the last line reads `YES` or `WITHIN LIMITS`, respectively. [How it works](https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/how-it-works.md)

Why allow tolerance? The proof uses exact integer computation, while ordinary serving uses floating point and may sample. Two honest computations may still produce different tokens. The project treats how closely they align as a measurement question outside the automatic guarantees of cryptographic proof.

A relaxed rule improves compatibility and changes what acceptance means. Wide thresholds or nearly tied model scores can allow many different outputs. The project recommends no universal thresholds. The project recommends no universal thresholds; when callers cannot evaluate thresholds, it advises accepting exact matches only. [Known limits](https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/known-limits.md)

**Our interpretation.** Integrators should give a successful check more context than a green icon. Show the configuration, positions and acceptance policy used. The tolerance range is a product and security decision. The server should not silently select it for the user.

## Boundary 3: what 110 tokens/s actually counts

The performance guide reports steady-state prefill of about **111.23 ± 0.92 tokens/s** with batches of 24 requests on one 80 GB H100, a specified CPU configuration and a public 4-bit weight conversion. All 1024 context positions per request count toward the rate. The measurement generates no new text. The associated proof statement checks the next token. It does not generate and fully prove 110 answer tokens per second. [Performance guide](https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/performance.md)

Batching also changes experienced latency. In this configuration a batch proof takes roughly 221–226 seconds from start to production. Amortized time per request differs from real-time response latency. Startup, commitment generation, and front-end verification add separate costs. The average proof is about 18.78 MB, increasing storage and network demand.

The vLLM comparison is a GPU-normalized compute-cost comparison under specific conditions. The baseline uses different precision and multiple GPUs. The ratio cannot predict bills for all online workloads. The repository also says original run logs and some measurement materials were not released. Readers can repeat similar measurements but cannot replay each original result from the repository alone. [Conditions and reproduction notes](https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/performance.md#reproduce-the-numbers)

**Our interpretation.** Retrospective audits, retained evidence for important requests and deliberately designed sampling may be natural near-term uses. Attaching a real-time proof to every chat request requires an evaluation including queueing, context length, verification and network overhead. This is a deployment judgment awaiting online experimental evidence.

## Boundary 4: Lean proofs do not cover the live service

Formal verification states guarantees as precise propositions and lets a machine check their derivations. The project gives soundness, completeness and zero-knowledge results for the Lean verifier and protocol under explicitly documented assumptions and scopes.

These results do not formally verify all of the user-facing C++ verifier, CUDA prover or weight-commitment program. Tests provide the main link between these programs and the formal protocol. End-to-end equivalence has not been proved. Statements about exact matching and tolerant acceptance are also distinct. [What is proved](https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/what-is-proved.md)

Two further distinctions matter:

- **Protocol zero knowledge differs from live-service confidentiality.** Random masks, public files, error handling, side channels, and front-end behavior all affect real deployments. The mathematical claim has a specified number of requests, configuration and protocol model. It cannot establish that every deployment protects weights.
- **Tests finding no counterexample differ from an independent security audit.** The project says no independent security audit has taken place. Some experiments used programs different from the released code. Disclosing those limits helps readers assess evidence strength. [Scope notes](https://github.com/anthropics/FlashProve/blob/9e2bdd8ff5bf9c62f18263d7dac189b0400b260c/guide/known-limits.md)

I view the formal proof as a starting point, with engineering focused on closing the gap between math statements, implementation code, build artifacts, and live configuration. Especially when AI helps write both code and proofs, an independent review of whether the formal statement captures the intended claim stays essential.

## Implications and debate: trust gets factored, not eliminated

For model customers this approach might make model-version substitution a checkable requirement. For evaluators it could connect the benchmarked model to the deployed model. For service providers it offers execution evidence without disclosing weights directly.

These are directions for development, beyond FlashProve’s current service commitments. The main question is **how much cost buys a statement of what strength, over which coverage**.

Passing a check cannot establish that a model is safe, its answer is correct, the entire task was completed or the provider ran no other system elsewhere. In particular, proving that a computation occurred cannot prove that no other computation took place.

The most compelling research contribution here is pairing a checkable prototype with unusually candid limits. It takes a broad claim about trustworthy AI and turns it into a contract whose clauses can be questioned individually. An explicit account of what remains unproved can be more valuable to engineers than a sweeping promotional claim.

## Five questions worth testing next

1. **Independent reproduction.** Once source, compiler, configuration, and weight provenance are pinned, can third parties reproduce headline throughput, verification results, and resource usage?
2. **Live serving.** When longer contexts, mixed request lengths, sustained queues, and fault recovery enter the picture, how do end-to-end latency and cost move?
3. **Tolerance policy.** For a specific use, can thresholds accommodate honest implementation differences while detecting malicious substitution? Acceptance rates on normal samples alone are insufficient.
4. **Trusted identity.** Who publishes commitment identifiers, how are model versions checked, and how do providers explain continuity of guarantees after updates?
5. **Implementation-to-proof parity.** Can the fast verifier and prover actually used in production get independent audits and stronger program-equivalence evidence?

We ran no GPU performance experiments, did not rebuild the Lean library and did not independently verify every security claim. These are unverified items. They do not constitute confirmed defects.

Our conclusion this week is specific: **FlashProve deserves close reading as a research advance in verifiable inference. Start with the object of the guarantee and its limits before interpreting throughput.** The value of a proof depends on exactly what it commits to and whether the service delivers that complete commitment to the user.
