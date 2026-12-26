---
title: "ByteDance Seed research: from architecture to systems, who actually used it?"
date: 2026-12-05T17:10:00+08:00
last_modified_at: "2026-12-22"
summary: "An 18-month review of foundation models and algorithms, using KACoBench, VeOmni, FP8 train-rollout tests, and downstream sources to separate paper metrics, step-level gains, and real adoption."
section: explainer
label: "Research map"
tags: [ByteDance Seed, Foundation models, Reinforcement learning, Training systems]
demo: false
permalink: /en/2026/12/05/seed-research-18-months/
translated_on: "2026-12-22"
source_sha256: "0587dd134d5c9ed36b6948bd968e05becc2986b927134d2b4c3415170957e4fb"
sources:
  - title: "Seed publications index"
    url: "https://seed.bytedance.com/en/public_papers/"
  - title: "Seed model portfolio and model cards"
    url: "https://seed.bytedance.com/en/seed_model_portfolio"
  - title: "Seed organization paper index"
    url: "https://huggingface.co/ByteDance-Seed/papers"
  - title: "DeepSeek V4 technical report"
    url: "https://arxiv.org/html/2606.19348v1"
  - title: "DeepSeek Engram technical report"
    url: "https://arxiv.org/html/2601.07372v1"
  - title: "Cognition SWE-grep training report"
    url: "https://cognition.com/blog/swe-grep"
  - title: "OpenAI gpt-oss model card"
    url: "https://arxiv.org/html/2508.10925v1"
  - title: "DeepSeek V4.1 technical report"
    url: "https://arxiv.org/html/2609.19969"
  - title: "ByteRobust production training"
    url: "https://arxiv.org/abs/2509.16293"
  - title: "Seed study of KV phase in DeepSeek"
    url: "https://arxiv.org/abs/2609.36322"
  - title: "Qwen3.8-Next architecture report §2.2"
    url: "https://arxiv.org/html/2608.30320v1#S2.SS2"
  - title: "Qwen4 release repository"
    url: "https://github.com/QwenLM/Qwen4"
  - title: "Qwen4-35B-A3B model configuration"
    url: "https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json"
  - title: "Seed Virtual Width Networks v2"
    url: "https://arxiv.org/html/2511.11238v2"
  - title: "SeeDNorm ICLR paper"
    url: "https://arxiv.org/pdf/2510.22777v3"
  - title: "KACoBench v1: algorithm and kernel controls"
    url: "https://arxiv.org/pdf/2612.05286v1"
  - title: "VeOmni v0.1.15 release"
    url: "https://github.com/ByteDance-Seed/VeOmni/releases/tag/v0.1.15"
  - title: "VeOmni ROCm indexer training comparison"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1442"
  - title: "VeOmni FP8 training and rollout comparison"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1543"
  - title: "Pacta v1: ByteDance data agent"
    url: "https://arxiv.org/html/2612.10222v1"
  - title: "SAE Interprets MoE v2"
    url: "https://arxiv.org/abs/2611.08089v2"
---

## Three core findings

Through December 10, 2026 (Beijing time), Seed2.1 remains Seed's latest public general foundation model, with no technical report yet for a successor. Even so, the past 18 months show clearly which work holds up. The strongest evidence clusters along three lines:

1. **Architectural lineage.** DeepSeek and Qwen split the same widened-residual idea in two directions: constrained branch mixing versus lighter read and write gates. Their common ancestor, Hyper-Connections, first appeared in 2024, before this 18-month window. In-window UltraMemV2 and Virtual Width Networks earned explicit citations; verifying deployment requires separate code or model-report evidence.
2. **Engineering at step level.** KACoBench splits algorithm changes from kernel changes under a shared quality gate. A recent VeOmni comparison makes the gap stark: a DeepSeek-V4 sparse indexer sped up 5.35× on MI308X, while a separate training proxy's step latency dropped by only about 1%. For capacity planning, track how long an operator sits on the critical path and where the bottleneck moves next.
3. **Downstream evidence.** Cognition explicitly reports masking extreme importance-ratio trajectories while training SWE-grep, citing Seed's mismatch study. Shanghai AI Laboratory reports a 1,024-device training run on VeOmni. Going the other way, Seed adapting DeepSeek weights in VeOmni or benchmarking GPT is concrete work too, with the arrow pointing toward Seed. Public sources currently contain no record of GPT/o-series or gpt-oss adopting Seed's in-window work in training, architecture, or deployment.

## 1. Scope and evidence grades
{: #method}

- **Window: June 5, 2025 through December 10, 2026.** Dates track arXiv v1 or the first identifiable official technical release; the site index date serves only as a discovery log. Conferences, technical reports, and model cards each carry distinct value, while reposts and revisions of the same paper count once. Product launch, preprint, conference, and archival dates are logged separately.
- **Attribution:** Scope rests on Seed's official index, website and model cards, Seed bylines, official organization repos, and project pages. Generic ByteDance or AML affiliation, the Doubao product name, and other divisions are logged separately as supporting context. Joint work stays explicitly labeled as joint.
- **Topic boundary:** The main text covers language, reasoning, code, and general multimodal foundation models; attention, routing, memory, optimization, diffusion, and data; RL and agents; and training, serving, reliability, and kernels. Method-relevant media, speech, and world models sit in their own section. Routine vision, robotics hardware, biology, and narrow application benchmarks remain in the discovery ledger apart from general foundation models.
- **Ledgers stay separate from the curated list:** Two appendix CSVs split official discovery records (including exclusions, older reposts, and sync errors) from the thematic index (including verified off-index additions). Paging through all 15 pages of the official site and deduplicating yielded 271 accessible records out of 299 reported by the API; the December 5 snapshot held 157 index dates inside the window. On recheck, the API total was still 299, led by OpGuard on November 14. The revised thematic index holds 168 artifacts, spanning prior history, revisions, and software. Searches crossed the official pagination, Hugging Face organization, official repos/model cards, and paper indexes; language filtering, external uploads, and publication lags can still leave collaborations or unindexed preprints out of view.

![Seed research lineage and evidence map]({{ '/assets/en/seed-research-evidence.svg' | relative_url }})

Arrows in the map separate three relationships: descent or deployment, active benchmarking or citation, and being studied. Internal production use and external uptake run along independent axes based on real usage rather than venue prestige, repo stars, or social chatter.

| Grade | Qualifying criteria | Practical meaning and scope |
| --- | --- | --- |
| **A: External use** | A downstream team explicitly states the method runs in its model training, inference, or product, or its open-source code implements it | Confirms concrete adoption of a component or framework; full reuse, default status, or Seed base weights require separate confirmation |
| **B: Independent implementation, baseline, or tooling** | External code, ablations, reproductions, or framework/benchmark adapters implement the public interface | Confirms reproducibility or integration; adoption by the original model team is tracked separately |
| **C: Citation or lineage** | A traceable reference or stated lineage in body text or bibliography; deployed derivatives also carry A | Maps academic lineage and reference; actual code execution needs engineering evidence |
| **D: Seed studies another team** | Seed uses DeepSeek, Qwen, GPT, Claude, Gemini, or another model as a research subject, starting checkpoint, or baseline | Shows Seed studying or adapting an external model, with influence flowing toward Seed |
| **I: Internal production or author experiment** | Seed production statistics, author experiments, or product system cards | High engineering signal, reflecting ByteDance's internal state |

## 2. Foundation models: architecture disclosures versus capability reports
{: #models}

| First disclosure | Model or report | What is public | Engineering reading |
| --- | --- | --- | --- |
| 2025-06-25 | [Seed1.6 techniques](https://seed.bytedance.com/en/blog/introduction-to-techniques-used-in-seed1-6) | Discloses a 230B-total / 23B-active pretrained backbone with multimodal continued pretraining and AdaCoT RL switching explicit thinking by difficulty | Thinking trigger rates of roughly 37% on MMLU, 70% on MMLU-Pro, and 90–100% on AIME/BeyondAIME reflect sampled policy behavior; parameter counts for individual production API variants stay undisclosed |
| 2025-06-28 | [Seed1.6-Embedding](https://seed.bytedance.com/en/blog/built-on-seed1-6-flash-seed-1-6-embedding-launched) | Embedding model built on the Flash backbone; its text/vision branch runs separately from generation APIs | [MTEB added an external adapter](https://github.com/embeddings-benchmark/mteb/blob/main/mteb/models/model_implementations/seed_1_6_embedding_models.py), functioning as a third-party benchmark integration |
| 2025-07 to 12 | [Seed-Prover](https://arxiv.org/abs/2507.23726), [BFS-Prover-V2](https://arxiv.org/abs/2509.06493), [Seed-Prover1.5](https://arxiv.org/abs/2512.17260) | Lean prover, verifier feedback, and multi-round search; 1.5 reports 11/12 Putnam problems solved in nine hours | Scores bundle the search budget, formalized statements, and Lean/geometry solvers into one system; overlap with OpenAI problems reflects shared benchmarks |
| 2025-07/08 | [Seed Diffusion](https://arxiv.org/abs/2508.02193) | Code diffusion preview reporting 2,146 tok/s in a specific H20 setup | Parallel multi-position updates under that H20 setup need matching throughput and latency definitions before comparing against single-stream autoregressive decode or API wall-clock time; Mercury and Gemini Diffusion serve as comparisons |
| 2025-08-20 | [Seed-OSS](https://github.com/ByteDance-Seed/seed-oss) | Apache-2.0, 36B-class Base (two data variants) and Instruct, [12T reported training tokens](https://seed.bytedance.com/en/blog/seed-oss-open-source-models-release), native 512K context | [Transformers added the implementation](https://huggingface.co/docs/transformers/model_doc/seed_oss), giving inspectable, retrainable weights. Closed Seed1.6/1.8 weights stay private; 512K is the max configured context length, and high-concurrency SLOs require separate load testing |
| 2025-12 | [Seed1.8 model card](https://github.com/ByteDance-Seed/Seed-1.8/blob/main/Seed-1.8-Modelcard.pdf) | Search, code, and GUI agent capabilities and evaluations; listed December 17 in the official catalog | Explains how capabilities are packaged; full backbone design, compute budget, and training recipe remain undisclosed |
| 2026-02 / 2026-06 | [Seed2.0 launch](https://seed.bytedance.com/en/blog/seed-2-0-official-launch), [model card](https://arxiv.org/abs/2607.00248) | Pro, Lite, Mini, and Code; multimodal, tool, memory, and long-horizon agent benchmarks | Launch post and model card cover the same generation. Useful for capability positioning; whether the backbone uses HiRes, ConceptMoE, or a given parameter count remains undisclosed |
| 2026-06-23 | [Seed2.1 launch](https://seed.bytedance.com/en/blog/seed2-1-officially-released-advancing-ai-productivity), [portfolio and cards](https://seed.bytedance.com/en/seed_model_portfolio) | Pro/Turbo, targeting research, systems coding, and general agents | Product positioning and capability reporting; pretraining recipes remain closed, and head-to-head scores reflect external benchmarking |

Keep the model timeline separate from the paper index. The [official Seed model portfolio](https://seed.bytedance.com/en/seed_model_portfolio) lists Seed2.1 as the general foundation-model line; ByteDance's December Pacta paper calls the existing Seed 2.1 Pro. Recent audio and visual launches follow separate tracks. Confirming which attention, expert, or residual block sits inside a live checkpoint still requires that release's own technical report or code.

## 3. Core algorithms: which part of computation changes
{: #algorithms}

### 1. Decoupling parameter and residual capacity from per-token compute

| Work | Change and key result | Engineering checklist |
| --- | --- | --- |
| [UltraMemV2](https://arxiv.org/abs/2508.18756) | Replaces pure expert scaling with sparse key-value memory in every block, retuning value projections and memory/FFN ratios. Largest run: 120B total / 2.5B active; matches an 8-expert MoE at equal compute and parameters, gaining +1.6, +6.2, and +7.9 points on three memory/ICL metrics | Fewer weight reads are only step one; online latency depends on key lookup, memory locality, and candidate count under batching. DeepSeek cites it as related memory work |
| [Cortex](https://arxiv.org/abs/2610.20399) | Writes in-context knowledge or skills into parametric memory; on 14B, 50 edits recover 88.9% of edit gains while keeping 99.8% of prior performance (authors' numbers) | Targets parametric memory editing. Production checks should test order sensitivity, destructive overwrites, and cross-domain regression separately from KV cache compression |
| [ConceptMoE](https://proceedings.mlr.press/v306/huang26cl.html) → [Multi-Ratio](https://arxiv.org/abs/2610.14074) | Merges tokens into concepts before heavy blocks; the follow-up supports multiple compression ratios in one model. On specific CodeChat/CoSQL setups, saves 41.1% and 12.3% FLOPs versus the authors' Large MoE baseline while scoring +5.87 and +2.68 points | Savings reflect arithmetic in those specific setups. Concept boundaries shift workload shapes, so check routing skew, dispatch overhead, and mixed request lengths before sizing GPUs |
| [Post-LayerNorm / SEED](https://arxiv.org/abs/2601.19895), [HiRes](https://arxiv.org/abs/2610.41711) | Revisits deep normalization and depth stability; HiRes decouples cross-layer residual width D from in-layer compute width d, touching the wide state only at layer boundaries. On OLMoE-1B-7B / 500B tokens, HiRes reports −0.0208 loss and +1.14 downstream points | Benchmarks mHC and AttnRes as comparison arms. Count activations, residual reshuffles, collective traffic, and checkpointing alongside FLOPs |
| [Spectral condition for μP](https://arxiv.org/abs/2603.00541), [SPARKLING](https://arxiv.org/abs/2602.02472), [Nexus](https://arxiv.org/abs/2604.09258) | Covers scaling transfer across width/depth, preserving old signals while breaking symmetry during progressive widening, and why equal-pretraining-loss solutions generalize differently | Lock data order, learning rate, FLOPs, and downstream evaluation when comparing runs; loss alone misses generalization gaps |
| [Token-adaptive FFN](https://arxiv.org/abs/2605.26647) / [LLMs as Noisy Channels](https://arxiv.org/abs/2605.23901) | Token-dependent activation mixtures, and an information-theoretic view of capacity and scaling | Useful analytical and mechanism references, independent of closed Doubao sizing or frontier parameter estimates |

### 2. Moving less KV and reusing depth

| Work | Dataflow change | Reading and engineering notes |
| --- | --- | --- |
| [MoDA](https://arxiv.org/abs/2603.15619) | Runs sequence attention plus cross-depth reads of earlier-layer KV. Authors report 97.3% of FA2 kernel efficiency at 64K; on 1.5B, downstream average climbs from 62.28 to 64.39 (+2.11 points) with +3.7% FLOPs | That 97.3% measures 64K kernel efficiency; behavior past 128K and end-to-end speed need separate runs. Cross-depth KV reads also add memory and traffic |
| [PISA / Block Sparse Attention](https://arxiv.org/abs/2609.31093) | Uses pyramid candidate search to find important blocks without enumerating all pairs, targeting log-linear selection | Price selection overhead and kernel utilization into evaluations. It runs parallel to DeepSeek's DSA/CSA/HCA with no public lineage link |
| [Mixed-Dimension KV](https://arxiv.org/abs/2603.20616), [Periodic Weak Spots](https://arxiv.org/abs/2609.36322) | Allocates cache budgets across granularities, and tests position-phase sensitivity under chunked compression | Averages hide phase-specific dips; long-context suites should sweep positions, tasks, windows, and cache layouts |
| [Virtual Width Networks](https://arxiv.org/html/2511.11238v2#S5.SS2.SSS2) (v1 Nov 14, 2025) | Keeps residual and embedding states wider than the backbone; each layer reads down to a narrow input, runs Attention/FFN, and writes back | On a 3.3B-active MoE at 8× virtual width, matching next-token and next-two-token training losses took 1/2.5 and 1/3.5 of baseline tokens; that is token efficiency, while wall-clock training and inference speed require separate measurements |
| [SeeDNorm](https://arxiv.org/abs/2510.22777) (v1 Oct 26, 2025; ICLR 2026) | Seed and Beihang make normalization scaling input-dependent to preserve input-norm information | In [Table 1](https://arxiv.org/pdf/2510.22777v3#page=7) on 1T tokens with a modified OLMoE-7B (1B active), C4 English validation loss moves from 2.644 to 2.631 and ARC-Challenge from 40.8 to 44.5; this is an author-side modification experiment |
| [SMELT](https://arxiv.org/abs/2609.01343), [MoLT](https://arxiv.org/abs/2611.34923) | SMELT matches per-token FLOPs, non-embedding parameters, and KV before scoring loops; MoLT learns cross-loop KV selection, reporting 1.7× validation-CE token efficiency at 700M | Count physical weights once and compute across every executed loop. That 1.7× measures tokens to reach the same loss; online decode latency is separate. MoLT's continued pretraining on Qwen3.5-0.8B is a Seed-led adaptation of Qwen |
| [Ouro / Scaling Latent Reasoning](https://arxiv.org/abs/2510.25741) | Open 1.4B/2.6B physical-parameter looped language models that reuse shared blocks and can scale inference depth | Extra loops add compute and latency without adding unique weights. External teams have both retrained the design and tested speculative decoding on it (Section 5) |
| [FlashMorph2](https://arxiv.org/abs/2611.24809) | Moves full- versus linear-attention layer choice from soft mixing to executing discrete sampled architectures, then jointly recovers weights | A Seed-team conversion study on 0.6B–8B Qwen checkpoints |
| [Recycler](https://seed.bytedance.com/en/public_papers/1792932657675) | Feeds the previous continuous hidden state alongside the sampled token via a light adapter; MTP-head experiments motivate what discrete tokens drop. Two-pass training costs roughly 2× standard training | Changes the target model's forward path rather than boosting acceptance of MTP/DSpark drafts on unchanged weights. Validate parallelism, numerical parity, and serving schedules separately |

[In-Place TTT](https://arxiv.org/abs/2604.06169) and [Modular TTT](https://arxiv.org/abs/2608.07110) take a different angle: instead of forwarding continuous states, they put adaptability inside designated layers. In-Place TTT updates part of an FFN within a single request, scoped to that request; production tests should cover request isolation, state reset, and long-sequence cost.

### 3. Diffusion language models and unified multimodality

- **Seed Diffusion, [Stable-DiffCoder](https://arxiv.org/abs/2601.15892), [Improved Large Language Diffusion Models](https://arxiv.org/abs/2606.25331), and [Multi-Mask DLM](https://arxiv.org/abs/2607.19686)** target three practical questions: how many tokens to predict in parallel, how many steps to fill them, and how to set equal-budget baselines. Stable-DiffCoder starts from Seed-Coder's architecture, data, and training as a controlled internal/joint reuse.
- **[Cola-DLM](https://arxiv.org/abs/2605.06548) → [Cola2](https://arxiv.org/abs/2610.31305):** diffuses in continuous semantic space before decoding to tokens. Cola2 jointly adapts span encoding, a flow latent prior, and a block-causal diffusion decoder. The reported 346.03B figure counts source tokens; the run starts from initialized components and the reported checkpoint had not yet converged, so keep it distinct from scratch-pretraining budgets.
- **[Context Unrolling](https://arxiv.org/abs/2604.21921), [Representation Forcing](https://arxiv.org/abs/2605.31604), [UniDDT](https://arxiv.org/abs/2606.16255), and [Long-Context VLM](https://arxiv.org/abs/2605.13831)** touch context layout, cross-modal representation bottlenecks, unified understanding/generation, and long-context training. Treat them as independently ablatable design choices; public disclosures do not show them combined inside Seed2.1.

### 4. Reading expert specialization in feature space

[SAE Interprets MoE v2](https://arxiv.org/abs/2611.08089v2) (revised December 2) inspects layers 4, 30, and 46 of Qwen3-30B-A3B. The authors train a sparse autoencoder (SAE) on MoE outputs, then use its linear encoder to split each feature's pre-activation across router-weighted expert outputs. That separates routing selection count from actual feature contribution: most features are driven mainly by one or two experts, and among the 20 closest expert pairs at layer 30 (Jaccard > 0.05), 19 sit in the same broad domain. Those observations reflect the chosen corpus, threshold, and model. For sizing 1K/2K-expert MoEs, I would put feature-contribution specialization, load balance, and cross-device communication on the same measurement sheet.

## 4. RL and systems: turning experiments into durable pipelines
{: #systems}

| Layer | Work and primary evidence | Problem solved and measurement scope |
| --- | --- | --- |
| Train/serve numeric parity | [When Speed Kills Stability](https://yingru.notion.site/When-Speed-Kills-Stability-Demystifying-RL-Collapse-from-the-Training-Inference-Mismatch-271211a558b7808d8b12d403fd15edda), [Full-Pipeline FP8 RL](https://arxiv.org/abs/2609.22870) | Even under the same weight label, differing precision and kernels yield different token probabilities across rollout and update. The first dissects mismatch and extreme ratios; the second applies Calibrated Clipping to counter low-precision bias across the authors' 8–32B GRPO/DAPO runs |
| Update objectives and control | [UP](https://arxiv.org/abs/2607.06987), [RLEC](https://arxiv.org/abs/2610.35059), [Reference Guided RL](https://arxiv.org/abs/2603.01223), [PAG](https://arxiv.org/abs/2506.10406) | Asymmetric constraints by advantage sign, explicit confidence and abstention targets, reference guidance for hard prompts, and multi-turn self-verification—all decomposing how learning signals are constructed |
| Agent throughput and trajectories | [Laminar](https://github.com/verl-project/laminar), [DistRS](https://www.usenix.org/conference/nsdi26/presentation/zhu-ruidong), [TensorHub](https://arxiv.org/abs/2604.09107), [ObsSpec](https://arxiv.org/abs/2610.15246), [Multi-turn context summarization](https://arxiv.org/abs/2510.06727), [AgentGym-RL](https://arxiv.org/abs/2509.08755) | Laminar decouples generation, training, versioning, and buffering; DistRS moves verifiable rewards to an elastic pool; TensorHub ships immutable object-style weights, with separate tests showing up to 6.7× lower standby stall, 4.8× faster transfer, and 19× less cross-DC rollout wait; ObsSpec predicts tool observations and steps ahead speculatively, cutting agent latency by 9.3%/14.2% at 8B/32B (agent leg; full RL iteration timing is separate) |
| Effective training time | [ByteRobust](https://arxiv.org/abs/2509.16293), [Reflex](https://doi.org/10.1145/3803437.3805245), [OpGuard](https://www.usenix.org/conference/osdi26/presentation/zhou-ziming), [SDCHunter](https://www.usenix.org/conference/osdi26/presentation/zheng) | ByteRobust reports 97% ETTR on a single 9,600-GPU, three-month job inside a ~200,000-GPU fleet; ETTR tracks effective training time share, while compute utilization belongs to MFU. Reflex performs event-driven fault localization; OpGuard uses bitwise operator boundaries and fingerprints and reports catching 20+ production bugs; SDCHunter separates silent-data-corruption replay from hardware fault localization |
| Data, parallelism, and planning | [OSDI data pipeline](https://www.usenix.org/conference/osdi26/presentation/chen-luofan), [MegaScale-Omni](https://arxiv.org/abs/2605.08962), [Charon](https://arxiv.org/abs/2605.17164), [NSP](https://arxiv.org/abs/2609.22755), [veScale-FSDP](https://arxiv.org/abs/2602.22437), [FlexTrain](https://openreview.net/forum?id=h2yhNcbwSL), [FastCI](https://arxiv.org/abs/2610.01967) | The data pipeline tackles hotspots, replicas, and preprocessing, cutting wasted GPU-hours per evaluation from 16,800 to 4,000. Omni assigns separate parallelism to vision encoders and language models. Charon simulates jobs with <5.35% error on its NVIDIA validation set and <3.74% on a near-10,000-GPU case (recalibrate when moving platforms). NSP handles variable lengths; FSDP and FlexTrain target sharding and elasticity; FastCI speeds up engineering CI |
| Fast inference and communication | [SwiftSpec](https://arxiv.org/abs/2506.11309), [Split-KV](https://arxiv.org/abs/2611.05926), [CoCoQuant](https://openreview.net/forum?id=Bxyc3JZtAB) | SwiftSpec overlaps cross-device drafting and verification, reporting 369 tok/s average for Llama3.3-70B int4-AWQ on 8×H800 in its public artifact. Split-KV keeps K/V local while training diffusion drafters, hitting 85–91% weak scaling at CP64 and up to 3.67× over the fastest CP baseline (training path). CoCoQuant co-tunes communication and compute quantization |

An earlier joint recipe, [POLARIS](https://seed.bytedance.com/en/blog/seed-s-open-source-rl-recipe-makes-4b-model-rival-235b-on-math-reasoning), filters data per target model and tunes rollout diversity so a 4B model approaches a 235B model on the target AIME math benchmark. That gain is scoped to math reasoning.

![Agentic RL modules and dataflow]({{ '/assets/en/seed-research-rl-flow.svg' | relative_url }})

Read top to bottom, the table forms one job chain: **environment and rollout → trajectory/weight transfer → logprob alignment → parameter update → fault recovery → next rollout batch**. ByteDance has a piece at every link. To decide what is worth porting, I would measure effective training tokens and completed tasks per unit time alongside alignment error, P95 weight-wait latency, environment tails, dropped samples/steps, and post-restart quality. Chasing peak tok/s inside one kernel usually just shoves the bottleneck next door.

[VeOmni](https://arxiv.org/abs/2508.02317) consolidates multimodal training recipes, parallelism, and sharding in one framework. Its August 2025 preprint sits on a separate timeline from the initial code drop and later venue publication. Unlike the standalone Omni training paper, VeOmni already carries explicit adoption in an external team's model report.

### Inference optimization: separate controls for algorithm and kernel
{: #kacobench}

[Seed's joint KACoBench paper](https://arxiv.org/pdf/2612.05286v1) (December 3 v1, Tables 2–4 and 9–10) splits optimization into 67 local-operator, 92 module, and 44 model-level cases. The first two enforce numerical error bounds; most model-level cases check downstream quality. Agents may alter both algorithm and kernel. Failed attempts fall back to baseline and score 1; the overall score takes hierarchical geometric means across the suite, while real deployment throughput needs measurement under live traffic.

| Stable Diffusion arm | Algorithm | UNet execution path | Speed vs. baseline |
| --- | --- | --- | ---: |
| Baseline | PNDM, 50 steps | Original compile and fallback path | 1.00× |
| Algorithm only | DPM-Solver++ / Karras, 20 steps | Original path | 1.64× |
| Implementation only | PNDM, 50 steps | Compile, channels-last, cuDNN autotune | 0.89× |
| Both | DPM-Solver++ / Karras, 20 steps | Same candidate UNet path | 2.26× |

Putting all four arms side by side reveals the interaction: multiplying the standalone changes predicts 1.64×0.89≈1.46×, well below the measured 2.26× (the paper leaves the exact low-level driver unisolated). Quality gating tells an even sharper story: among 159 Seed-Evolving submissions clearing the default gate, 78 ran faster yet failed stricter quality checks. Re-optimizing on a second unnamed GPU lifted the overall score from 2.53 to 3.47 while keeping pass rate at 78.3%. For acceptance testing, I would freeze the quality gate, hardware, and real request shapes first, then compare cold start, steady state, and quality-qualified end-to-end throughput together.

Single-run scores across the five tested systems were Claude Opus 5 at 5.43, Kimi K3 at 4.78, GPT-6.1 Sol at 4.74, Seed-Evolving at 2.53, and DeepSeek-V4.1-Flash at 2.42. Each model/case/setting ran once, capped at two hours and 100 turns; GPT used Codex CLI and the other four used Claude Code. Those numbers reflect optimization performance under each harness and budget.

### Training optimization: locate the change in the execution path
{: #veomni-systems}

[VeOmni v0.1.15](https://github.com/ByteDance-Seed/VeOmni/releases/tag/v0.1.15) shipped December 9. Below, tagged release changes sit alongside post-tag merges to main:

| Mechanism | Public validation | First acceptance check |
| --- | --- | --- |
| **DSpark draft training**, in release. [#1502](https://github.com/ByteDance-Seed/VeOmni/pull/1502) / [#1554](https://github.com/ByteDance-Seed/VeOmni/pull/1554) | Covers DeepSeek-V4.1-Flash training, conversion, and export; by default cuts MTP loss gradients to the backbone, token embeddings, and shared output head | The backbone still updates via its own primary loss. To freeze the target model and train only the draft, inspect optimizer parameter groups plus before/after backbone weights; test accepted length and serving speed separately |
| **Ascend CANN DSA context parallelism**, in release. [#1477](https://github.com/ByteDance-Seed/VeOmni/pull/1477) | The kernel infers positions from KV length minus Q length; the adapter truncates KV to each shard's query end, and packed shards handle intersecting samples. Public run: two layers, 4K, 99 steps; moving CP1→2 also moved EP4→8 | To evaluate full-model long-context scaling, pin device count and EP before changing CP, then measure correctness, replicated KV size, and actual communication time |
| **AMD ROCm Triton sparse indexer**, post-tag main. [#1442](https://github.com/ByteDance-Seed/VeOmni/pull/1442) | MI308X indexer forward+backward drops from 25.18 ms to 4.71 ms; an 8-device, 3-layer BF16 SFT proxy drops from 1036.88 to 1026.34 ms/step. Chunked long sequences preserve exact Top-k; the indexer-loss path requires CP and Ulysses SP both set to 1 | The kernel sped up 5.35× while step time fell ~1.02%. Because those two figures come from different setups, profile compute, overlap, and blocking in a single run to capture the real operator share |
| **EP reduction and Muon memory**, in release. [#1548](https://github.com/ByteDance-Seed/VeOmni/pull/1548) / [#1532](https://github.com/ByteDance-Seed/VeOmni/pull/1532) / [#1567](https://github.com/ByteDance-Seed/VeOmni/pull/1567) | Repeated expert tokens switch to stable sort plus FP32 accumulation; combined A100 permute/unpermute gains 1.29–4.11×, while small-shape unpermute slows alone. Muon batches CPU momentum transfers, and another change frees all-to-all temporaries early (−14.3% in two local H20 tests) | Verify operator numerics, global gradient clipping/updates, end-to-end working set, and restart continuity; that −14.3% H20 reduction applies to temporary buffers, so measure full-GPU memory end to end |

### Reinforcement learning: two FP8 paths produce different probabilities
{: #rollout-parity}

[VeOmni #1543](https://github.com/ByteDance-Seed/VeOmni/pull/1543) merged after the release tag. Training exports floating-point weights and the rollout engine quantizes them online. VeOmni's rowwise training path chooses power-of-two weight scales, whereas the vLLM comparison uses amax/448; even closer tensorwise/per-tensor pairings take different kernels and rounding paths. On Qwen3-0.6B/1.7B across 64 prompts and 7,615 response tokens, the author measured paired full-vocabulary mean KL of 0.0233 and 0.0248 nats/token. That captures single-step forward divergence under fixed weight versions.

![Weight and probability alignment between FP8 training and rollout]({{ '/assets/en/seed-research-fp8-parity.svg' | relative_url }})

Run acceptance in order: pin weights and token prefixes alongside a BF16 reference, check quantization encodings on both paths first, then inspect same-token logprobs and full-vocabulary KL, and only then introduce asynchronous weight refreshes. That separates intrinsic numerical drift from stale policies. Cognition adopted the masking component, while concrete thresholds need recalibrating for your own model and quantization path.

### Agents: what does a correct answer cost
{: #agent-contracts}

[Ouroboros](https://arxiv.org/html/2612.08291v1), a Rutgers–ByteDance collaboration, maintains writable, revisable, and retirable experience assets (unrelated to the looped model Ouro) and lifts SkillsBench from 70.3% to 77.4%. [Pacta](https://arxiv.org/html/2612.10222v1) (December 7 submission, ByteDance affiliation) prompts the existing Seed 2.1 Pro to emit checkable evidence, plans, and outcomes, orchestrating data tasks through a validated DSL. Spider rises from 75.36% (direct SQL on the same model) to 88.03%, while token spend climbs from 4.28M to 14.47M (~3.38×). Its 93.9% production figure covers 462/492 trackable outcomes out of 500 tasks. Both show concrete application wins; for a fair cost-quality comparison, rerun under matched token or call budgets and break out human-reviewed, unexecuted, and unresolved states separately.

## 5. Impact audit: who actually used what
{: #impact}

Here we trace four relationships backwards from downstream reports and code: architectural descent, training use, framework adaptation, and benchmark or product integration. VeOmni porting DeepSeek (above) and Intern Lumina U2 training on VeOmni (below) point in opposite directions.

| Downstream or subject | Direct evidence | Assessment and scope |
| --- | --- | --- |
| **DeepSeek mHC → V4** | [mHC](https://arxiv.org/html/2512.24880v2) builds explicitly on HC; [V4 §2.2](https://arxiv.org/html/2606.19348v1#S2.SS2) discloses its own constrained residual implementation | **A/C, modified adoption.** Root paper [Seed Hyper-Connections](https://arxiv.org/abs/2409.19606) v1 shipped September 2024 (pre-window); V4 deploys DeepSeek's constrained variant, distinct from in-window HiRes |
| **Qwen3.8-Flash-Next → Qwen4-35B-A3B** | [Qwen §2.2](https://arxiv.org/html/2608.30320v1#S2.SS2) explicitly cites Seed HC; the [release repo](https://github.com/QwenLM/Qwen4) names Flash-Next the architecture preview; the [released checkpoint config](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json) confirms four branches | **A/C, architectural derivative; C for in-window VWN (related-work citation).** Qwen retains widened residuals with channel-wise read gates and per-branch scalar write gates, dropping the separate cross-branch mixing matrix to create its own branch of the design |
| **DeepSeek Engram** | [§3.2 OverEncoding comparison and §7 related work](https://arxiv.org/html/2601.07372v1#S3.SS2) benchmark [Over-Tokenized Transformer](https://arxiv.org/abs/2501.16975)'s input-side hash n-grams and list UltraMemV2 | **B/C, baseline and citation.** Vocabulary, memory placement, and read/write mechanics differ across designs. OTT's arXiv v1 is January 2025 (ICML 2025 publication falls inside, counted once at v1); UltraMemV2 is in-window |
| **DeepSeek-V3.2 off-policy mask** | [§3.1 Eq. 9](https://arxiv.org/html/2512.02556v1#S3.SS1) filters negative-advantage samples by mean sequence log-ratio; Seed's report studies related geometric ratios and masking | **Similar mechanism; no direct citation.** Thresholds and mask roles differ, and this DeepSeek section names no Seed source |
| **Cognition / Windsurf SWE-grep** | [Cognition's training report](https://cognition.com/blog/swe-grep) links Seed's mismatch study in its RL-instability section and documents masking extreme importance-ratio trajectories; SWE-grep powers Fast Context | **A, training component adoption.** Covers that stability component; base weights and the rest of the RL stack are built independently |
| **Shanghai AI Laboratory / Intern Lumina U2** | [Report §§5.2–5.3](https://arxiv.org/html/2610.20818v1#S5) names VeOmni, CANN, and HCCL; 16.9B total / ~1.4B active trained across five stages on 1,024 Ascend 910B NPUs, with Table 3 summing to ~1.05T tokens (including SFT); [public code](https://github.com/InternLM/InternLumina-U2/tree/ascend-npu-support) keeps a VeOmni derivative | **A, training framework adoption.** The reference 192-GPU run totals 650B tokens across different hardware, parallelism, and budget; this evidences external engineering uptake, while speedups need matched-hardware benchmarks |
| **Ant / Robbyant LingBot-VLA** | [Report §4.2](https://arxiv.org/html/2601.18692v1) adapts VeOmni's HSDP pattern into dedicated sharding groups for action experts | **A/C, modified method in training.** Adopts the sharding pattern rather than the full framework |
| **DAIMLD / Closing the Loop** | [Report](https://arxiv.org/html/2610.00673v2) keeps Ouro's recurrent architecture and trains a 1.4B model from scratch on 310B tokens; trails equal-size Ouro on most benchmarks | **B, independent architecture retraining.** Trained from scratch under a different budget and recipe |
| **SJTU and Tongji / LoopAhead** | [Report](https://arxiv.org/html/2610.21594v2) freezes three Ouro checkpoints at four fixed loops per token and evaluates companion draft networks on A40 | **B, inference research on released weights.** Single-GPU, single-request setup; production throughput and DSpark/MTP comparisons need separate runs |
| **vLLM / NVIDIA AFD** | [vLLM RFC #22799](https://github.com/vllm-project/vllm/issues/22799) and [NCCL #2111](https://github.com/NVIDIA/nccl/issues/2111) cite ByteDance and peer precedents when debating attention/FFN disaggregation | **C, design reference.** [MegaScale-Infer](https://arxiv.org/abs/2504.02263) v1 precedes the window (SIGCOMM publication falls inside); public records show no verbatim M2N deployment |
| **RobustRL / ByteRobust** | [OSDI 2026 RobustRL](https://www.usenix.org/conference/osdi26/presentation/chen-zhenqian) implements it as a fault-recovery baseline on 256 GPUs with Qwen3-8B-Math under injected faults | **B, independent baseline.** Differing workloads, fault models, and recovery boundaries explain their own scenarios; ByteRobust's 97% production ETTR stands separately |
| **Hugging Face TRL / verl ecosystem** | [TRL's DAPO docs](https://huggingface.co/docs/trl/main/en/paper_index#dapo-an-open-source-llm-reinforcement-learning-system-at-scale) and [verl](https://github.com/verl-project/verl)'s public recipes and support matrix | **A/B, tooling-level adoption.** [DAPO](https://arxiv.org/abs/2503.14476) v1 precedes the window with ongoing ecosystem uptake; matrix support for DeepSeek/Qwen weights indicates framework compatibility |
| **OpenAI / Google / Anthropic studied by Seed** | [HarnessDev](https://arxiv.org/html/2609.01437v1) evaluates agent harnesses across GPT, Claude, Gemini, DeepSeek, and Qwen; [Chain-of-Experience](https://arxiv.org/html/2608.18027v1) calls GPT-5 and o3 APIs to study weight-free experience reuse; [OpenAI gpt-oss](https://arxiv.org/html/2508.10925v1) shows no Seed adoption record | **D, Seed studying external models.** Built-in versus shared harnesses shift rankings; gpt-oss shipped before Seed-OSS, fixing the direction of influence |
| **Qwen deep dives** | [SAE Interprets MoE](https://arxiv.org/abs/2611.08089v2) decomposes expert activations in Qwen3-30B-A3B; [Cross-Layer TopK](https://arxiv.org/abs/2611.09233) studies sparse cross-layer features; MoLT and FlashMorph2 start from Qwen weights | **D, Qwen as subject or starting checkpoint.** Seed-led analyses and adaptations built on open Qwen weights |
| **MTEB / Seed1.6-Embedding** | External benchmark repo integrates Seed's embedding interface | **B, benchmark integration.** Enables standardized third-party evaluation |
| **MiniMax M1 / Meituan LongCat-Flash-Thinking** | [MiniMax M1 §2](https://arxiv.org/html/2506.13585v1) explicitly uses DAPO dynamic sampling and length penalty; [LongCat §3.2.2](https://arxiv.org/html/2509.18883v2#S3.SS2.SSS2) credits DAPO among three-threshold clipping sources and switches dynamic sampling to sampling with replacement | **A, modified component adoption.** Both model reports fall inside the window while original DAPO precedes it; both CISPO and LongCat modify the original design |
| **Kimi K2.5 / MiniMax M2** | [Kimi 2.5](https://arxiv.org/html/2602.02276v1) runs Seed-led FinSearchComp T2/T3; [MiniMax M2](https://huggingface.co/MiniMaxAI/MiniMax-M2) reports 65.5 on the global slice, separating in-house runs from official numbers | **B, external benchmark adoption.** T2/T3 and global are distinct slices read separately |
| **Adobe / Vercel / Runway** | [Adobe Firefly](https://www.adobe.com/uk/products/firefly/partner-models/seedance.html), [Vercel AI Gateway](https://vercel.com/changelog/seedance-2.0-video-now-available-on-ai-gateway), and [Runway API](https://dev.runwayml.com/learn/seedance-2-0-api) serve Seedance 2.0 | **A, product and API distribution.** Confirms commercial API availability while training recipes remain closed |

### How Qwen reworked Seed's four residual streams
{: #qwen-gated-residual}

Picture the four residual branches as four parallel channels per token. Qwen's read gate weights each channel in each branch and merges them into one input for attention or the FFN; one scalar write gate per branch then adds the output back onto that branch's prior residual. It drops the standalone matrix that mixes prior residuals across branches, while the shared read and write still couple all four streams. DeepSeek mHC keeps that cross-branch mixing matrix and constrains it. [Qwen §2.2](https://arxiv.org/html/2608.30320v1#S2.SS2) · [DeepSeek mHC](https://arxiv.org/html/2512.24880v2)

| Qwen ablation (25B-A3B / 560B tokens) | Training loss | Mean of 9 downstream tests |
| --- | ---: | ---: |
| Pre-norm | 1.617 | 50.91 |
| Static mHC | 1.596 | 52.49 |
| Dynamic mHC | 1.594 | 54.47 |
| Gated Residual | 1.590 | 54.66 |

All three variants below Pre-norm use four branches. The gap between loss and benchmark sensitivity stands out: moving from static to dynamic mHC trims loss by only 0.002 yet lifts the 9-test average by 1.98 points, whereas moving from Pre-norm to static mHC drops loss by 0.021 for a 1.58-point gain. Track both metrics together when choosing a design. These figures come from Qwen's controlled 25B-A3B ablation; component-level breakdowns for the shipped Qwen4 checkpoint remain unpublished. In the same section, Qwen cites VWN as related work and attributes GatedNorm explicitly to [Qiu et al.](https://arxiv.org/abs/2601.22966).

Two reverse-direction analyses are worth reading closely too:

- **DeepSeek V4 long context exhibits position-phase swings.** In 128K retrieval aligned by content position, [Periodic Weak Spots Fig. 2](https://arxiv.org/pdf/2609.36322) measures best-minus-worst phase gaps: V4-Flash narrows from ~40.2 points (base) to ~19.1 (post-trained), V4-Pro from 34.8 to 14.8, and V4.1-Flash-0910 down to ~6.1. That exposes structural dips tied to chunked-compression stride (distinct from average accuracy), making it a sharper probe for new KV algorithms than pooled leaderboards.
- **Agent scores couple tightly to their harness.** [EdgeBench](https://arxiv.org/html/2607.05155) runs 134 realistic tasks over extended interactions to fit experience-learning curves; Codex, Claude Code, and context budgets vary across entries, so the curves characterize the full environment loop. Nearby benchmarks [WideSeek](https://wideseek-ai.github.io/) and [FinSearchComp](https://arxiv.org/abs/2509.13160) probe breadth search and financial retrieval on GPT/DeepSeek systems.

[DeepSeek V4.1 §2.4](https://arxiv.org/html/2609.19969) also confirms downstream Single-Pass mHC and Engram. Following the causal chain, the tightest statement is shared, traceable ancestry yielding distinct modified descendants. Likewise, original DAPO, [MegaScale-MoE](https://arxiv.org/abs/2505.11432), [MegaScale-Data](https://arxiv.org/abs/2504.09844), [Triton-distributed](https://arxiv.org/abs/2504.19442), and ShadowKV stay grounded as pre-window prior work by first publication date.

## 6. Generative and adjacent modalities: clearer external integration

[Seedance 1.0](https://arxiv.org/abs/2506.09113), [1.5 pro](https://arxiv.org/abs/2512.13507), and [2.0](https://arxiv.org/abs/2604.14148) trace a report line from video generation to native audio-video and richer multimodal controls; the [2.5 release](https://seed.bytedance.com/en/research/) stands as a product launch pending a full technical report. [SeedVR2](https://arxiv.org/abs/2506.05301) already ships with a [ComfyUI workflow](https://github.com/Comfy-Org/docs/blob/main/tutorials/utility/seedvr2.mdx). [Seedream 4.0](https://arxiv.org/abs/2509.20427) unifies image generation, editing, and multi-image composition, and [Seedream 5.5](https://seed.bytedance.com/en/seedream5_5) marks a later product milestone.

Compared with closed language backbones, external evidence here is direct: commercial distribution and community workflows are visible in public, while training recipes remain proprietary.

In adjacent modalities, [Seed LiveInterpret 2.0](https://arxiv.org/abs/2507.17527), [SeedRealtime](https://seed.bytedance.com/en/seedrealtime), [full-duplex speech/expression/gesture research](https://arxiv.org/abs/2610.21452), [Seed3D 1.0](https://arxiv.org/abs/2510.19944)/[2.0](https://arxiv.org/abs/2605.13862), and [GR-3](https://arxiv.org/abs/2507.15493) cover low-latency temporal interaction, unified conditioning, world modeling, and action, each evaluated in its native modality. November 2026 [VaRL](https://arxiv.org/abs/2611.40610) studies diffusion post-training; any rollout into Seedream or Seedance remains unconfirmed publicly.

For unified understanding and generation, separate paper dates from artifact drops. [GenFirst](https://arxiv.org/abs/2608.29335) published in August (shaping latents with a generative loss before raising reconstruction weight); the December 2 update shipped [EAR training and sampling code](https://github.com/ByteDance-Seed/GenFirst/commit/138509545c) and [model artifacts](https://huggingface.co/ByteDance-Seed/GenFirst) under distinct code and noncommercial weight licenses. [UniFlux](https://arxiv.org/html/2612.06439v1) is joint work with ByteDance authors coordinating understanding and generation through a shared cross-modal reward built on FLUX. [NativeFOA](https://arxiv.org/abs/2612.03408), a joint ByteDance spatial-audio paper, sits alongside as adjacent work.

## 7. An acceptance order for architecture and systems teams
{: #takeaways}

1. **Architecture: compare cost at matched quality before sizing GPUs.** Measure FLOPs, tokens, activation memory, HBM traffic, and communication on real token distributions for HiRes, ConceptMoE, and MoLT; translate validation-loss token savings into online latency only after direct measurement.
2. **Inference: run at least a 2×2 control matrix.** Pair original/new algorithm against original/new kernel with hardware, quality gate, and load pinned. Report operator time, step time, and quality-qualified throughput in one table so bottlenecks stay visible.
3. **RL systems: pin policy version for numeric parity and cross one boundary at a time.** Qualify weight encodings, logprobs, draft gradients, and backbone updates in sequence before changing parallelism or async refresh. For agents, include tool wait, rewards, and verification budgets, optimizing for effective samples and task completion at fixed quality.
4. **Industry impact: trace backwards from downstream originals.** Log architectural lineage, training use, serving support, benchmark integration, and commercial distribution in separate columns. The strongest public evidence clusters on selective Seed components and open-source tooling; internal structures of undisclosed base models await official technical reports.

## Appendix: downloadable research tables
{: #catalog}

- [Official discovery records (CSV)]({{ '/assets/seed-publications-window.csv' | relative_url }}): the December 5 snapshot of official index dates falling inside the window (retaining excluded fields such as AI for Science and robotics for auditability; off-index checks live in the next file).
- [Thematic research index (CSV)]({{ '/assets/seed-research-core-index.csv' | relative_url }}): main-text items and extended reading grouped by technical area, date basis, artifact class, and primary URL, separating in-window first disclosures, pre-window history, and product/model cards.
- [Hugging Face Seed papers](https://huggingface.co/ByteDance-Seed/papers), [GitHub Seed organization](https://github.com/ByteDance-Seed), and [official Seed publications](https://seed.bytedance.com/en/public_papers/): each covers a different slice, so cross-check all three when auditing.

To reproduce the collection, page through the 15 newest-first official Publications pages, merge Chinese and English responses by ArticleID, convert dates to China Standard Time (keeping UTC submission, Beijing calendar, and launch dates distinct), and verify each core item's v1 or original artifact. No cross-lab citation leaderboard appears here: arXiv-to-venue duplicates double-count, and mentions, code ports, and live training adoption cannot be folded into a single citation number.
