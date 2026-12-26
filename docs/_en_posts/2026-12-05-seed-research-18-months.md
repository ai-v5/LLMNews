---
title: "ByteDance Seed research: What got built, and who used it?"
date: 2026-12-05T17:10:00+08:00
last_modified_at: '2026-12-26'
summary: "An 18-month audit of model design, KACoBench, VeOmni and FP8 rollout parity, with downstream sources separating measured gains from adoption."
section: explainer
label: "Research map"
tags: [ByteDance Seed, Foundation models, Reinforcement learning, Training systems]
demo: false
permalink: /en/2026/12/05/seed-research-18-months/
translated_on: '2026-12-26'
source_sha256: 53acbcac30730f262a1900f936c097a02de3d8e959565c7b1fd19ceb1f7bbae7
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
editorial_version: v2
---

## Three lines of evidence stand out

Architecture, end-to-end engineering and downstream uptake are the best measures of Seed’s work over these 18 months. By December 10, 2026, Beijing time, we had verified no next-generation general foundation-model report after Seed2.1.

1. DeepSeek and Qwen take widened residuals in different directions: constrained branch mixing and lighter read/write gates. Their ancestor Hyper-Connections first appeared in 2024, outside our window; UltraMemV2 and Virtual Width Networks have explicit in-window citations, with use requiring separate proof.
2. KACoBench compares algorithm and kernel choices at matched quality. VeOmni's recent DeepSeek-V4 sparse indexer went 5.35× faster on MI308X, while a separate training proxy's step time fell about 1%. Capacity planning needs critical-path share and bottleneck migration.
3. Cognition documents masking extreme importance ratios, as discussed by Seed, in SWE-grep training; Shanghai AI Laboratory documents a thousand-device VeOmni training job. Seed porting DeepSeek weights or benchmarking GPT points the other way. Public evidence still falls short of establishing use of in-window Seed work in GPT/o-series or gpt-oss training, architecture or deployment.

## 1. Scope rests on disclosure dates and downstream checks
{: #method}

- Window: June 5, 2025 through December 10, 2026. Use arXiv v1 or the first identifiable official technical artifact; meetings, reports, model cards and releases furnish their own evidence, while republications count once. Index dates never override v1.
- Attribution: official Seed index, cards, bylines, repositories and project pages establish membership; generic ByteDance, AML and Doubao affiliation alone is insufficient. Mark joint work.
- Scope: language, reasoning, code, general multimodal foundation models; attention, routing, memory, optimization, diffusion and data; RL/agents; training, serving and reliability. Review method-relevant media, speech and world models separately, and retain routine vision, robotics hardware, biology and narrow applications in the discovery ledger.
- Two downloads: official discovery records (including exclusions and reprints) and a thematic index with off-index additions. The 15 pages yielded 271 unique accessible records out of 299 reported by the API; the December 5 snapshot had 157 in-window index dates. Still 299 on recheck, with OpGuard (November 14) newest. The revised index counts 168 artifacts including history, revisions and software, not 168 fresh papers. Checks covered official pages, Hugging Face organization, official cards/repositories and paper indexes; language filtering, self-submission and publication delays may hide collaborations or unindexed preprints.

![Seed research lineage and evidence map]({{ '/assets/en/seed-research-evidence.svg' | relative_url }})

The map separates descent/deployment, benchmarking/citation and being studied. Internal usage and external adoption occupy independent axes; neither venue prestige, stars nor viral interest establishes use.

| Grade | What qualifies | What it does not imply |
| --- | --- | --- |
| **A: External use** | The consuming team explicitly uses the method in a model, product or implementation | Full reuse, an enabled default, or Seed base weights |
| **B: Independent implementation, baseline, or tooling** | External code, reproduction, ablation or evaluation integration | The original model team's adoption |
| **C: Citation or lineage** | A retrievable reference or stated lineage. A deployed derivative can also qualify for A | An implementation follows from a citation alone |
| **D: Seed studies someone else's system** | Seed evaluates or adapts DeepSeek, Qwen, GPT, Claude, Gemini or another model | Influence flows in the reverse direction |
| **I: Internal adoption or author experiment** | Seed's production data, author tests or product card | Independent external use |

## 2. Capabilities do not disclose the entire foundation architecture
{: #models}

| First disclosure | Model or report | What is available | What that actually shows |
| --- | --- | --- | --- |
| 2025-06-25 | [Seed1.6 techniques](https://seed.bytedance.com/en/blog/introduction-to-techniques-used-in-seed1-6) | **230B total/23B active** pretraining backbone, multimodal continued pretraining, adaptive AdaCoT RL | Reported CoT triggers of roughly 37% on MMLU, 70% on MMLU-Pro and 90–100% on AIME/BeyondAIME characterize the tested policy, not every API variant's parameter count |
| 2025-06-28 | [Seed1.6-Embedding](https://seed.bytedance.com/en/blog/built-on-seed1-6-flash-seed-1-6-embedding-launched) | Flash-derived embeddings; a separate branch from generation APIs | [MTEB has an external adapter](https://github.com/embeddings-benchmark/mteb/blob/main/mteb/models/model_implementations/seed_1_6_embedding_models.py), not an external base model trained with it |
| 2025-07 to 12 | [Seed-Prover](https://arxiv.org/abs/2507.23726), [BFS-Prover-V2](https://arxiv.org/abs/2509.06493), [Seed-Prover1.5](https://arxiv.org/abs/2512.17260) | Lean verification, feedback and search; 1.5 reports **11/12 Putnam problems in nine hours** | Count search budgets, formalized statements and any geometry or Lean tools as part of the system, not proof of common model ancestry |
| 2025-07/08 | [Seed Diffusion](https://arxiv.org/abs/2508.02193) | A code diffusion preview, **2,146 tok/s** in the reported H20 setup | Updating multiple positions in parallel is not the same as a generic autoregressive endpoint's wall-clock output rate; Mercury and Gemini Diffusion are comparisons |
| 2025-08-20 | [Seed-OSS](https://github.com/ByteDance-Seed/seed-oss) | Apache-2.0, 36B-class Base in two data variants and Instruct, [12T training tokens reported](https://seed.bytedance.com/en/blog/seed-oss-open-source-models-release), native 512K context | [Transformers has implemented the architecture](https://huggingface.co/docs/transformers/model_doc/seed_oss). Retrainable weights, not the release of Seed1.6/1.8 closed weights; a configured context ceiling is not a concurrency SLO |
| 2025-12 | [Seed1.8 model card](https://github.com/ByteDance-Seed/Seed-1.8/blob/main/Seed-1.8-Modelcard.pdf) | Search, code and GUI agent capabilities; portfolio date December 17 | This does not reconstruct the entire backbone, compute budget or training recipe |
| 2026-02 / 06 | [Seed2.0 launch](https://seed.bytedance.com/en/blog/seed-2-0-official-launch), [model card](https://arxiv.org/abs/2607.00248) | Pro, Lite, Mini and Code; interactive multimodal and agent evaluation | Launch and later card are not two new architectures. Do not infer HiRes, ConceptMoE or an undisclosed parameter count |
| 2026-06-23 | [Seed2.1 launch](https://seed.bytedance.com/en/blog/seed2-1-officially-released-advancing-ai-productivity), [portfolio and cards](https://seed.bytedance.com/en/seed_model_portfolio) | Pro/Turbo, research, systems coding and agents | Benchmark and product scope, not a reproducible pretraining recipe or evidence of architecture transfer |

Read releases separately from research. The [official portfolio](https://seed.bytedance.com/en/seed_model_portfolio) lists Seed2.1 on its general-model line; December’s Pacta calls existing Seed 2.1 Pro. Audio and visual releases follow separate tracks, and a checkpoint-specific report or implementation must confirm the attention, expert or residual design.

## 3. Seed targets distinct parts of the computation
{: #algorithms}

### Decouple capacity from per-token work

| Work | Mechanism and result | What needs validation |
| --- | --- | --- |
| [UltraMemV2](https://arxiv.org/abs/2508.18756) | Sparse key-value memory across transformer blocks; value projection and memory/FFN balance redesigned. Up to **120B total/2.5B active**. Author tests find parity with an eight-expert MoE at matched parameters/compute, and +1.6/+6.2/+7.9 points on three memory/ICL measures | Count lookup, locality and candidate growth at batch. The Engram citation is related work |
| [Cortex](https://arxiv.org/abs/2610.20399) | Consolidates information or skills into parametric memory. In 50 edits on 14B, authors report recovery of 88.9% of edit gains while retaining 99.8% of prior performance | Check order, overwrite and rollback; this is not lossless removal of a production KV cache |
| [ConceptMoE](https://proceedings.mlr.press/v306/huang26cl.html) → [Multi-Ratio](https://arxiv.org/abs/2610.14074) | Compresses tokens into concepts before expensive processing; later supports several ratios in one model. On specific CodeChat/CoSQL setups, authors report 41.1%/12.3% fewer FLOPs and +5.87/+2.68 points versus Large MoE | Savings are task- and configuration-specific. Validate dispatch imbalance and mixed lengths, not just nominal compression |
| [Post-LayerNorm / SEED](https://arxiv.org/abs/2601.19895), [HiRes](https://arxiv.org/abs/2610.41711) | Revisit deep normalization and decouple residual width D across block boundaries from compute width d inside them. HiRes reports −0.0208 loss and +1.14 downstream points on OLMoE-1B-7B/500B tokens | mHC and AttnRes are comparisons, not DeepSeek adopting HiRes. Include activations, layout conversion and checkpoint cost |
| [Spectral condition for μP](https://arxiv.org/abs/2603.00541), [SPARKLING](https://arxiv.org/abs/2602.02472), [Nexus](https://arxiv.org/abs/2604.09258) | How to transfer scaling across width/depth; preserve signals while widening without symmetry; and why solutions with equal pretraining loss can generalize differently | Control data order, optimization, FLOPs and evaluation; loss alone is insufficient |
| [Token-adaptive FFN](https://arxiv.org/abs/2605.26647) and [LLMs as Noisy Channels](https://arxiv.org/abs/2605.23901) | Token-specific mixtures of activations, and an information-theoretic view of capacity/scaling | Design and analytical ideas, not estimates of closed or frontier model sizes |

### Less KV traffic and deeper reuse need matched denominators

| Work | Dataflow | Limitation |
| --- | --- | --- |
| [MoDA](https://arxiv.org/abs/2603.15619) | Sequence KV in the current layer plus depth KV from earlier layers. Authors report 97.3% of FA2 kernel efficiency at 64K, a 62.28 to 64.39 downstream mean (+2.11 points) with 3.7% extra FLOPs for a 1.5B model | Kernel result is not end-to-end; depth KV is not free |
| [PISA / Block Sparse Attention](https://arxiv.org/abs/2609.31093) | Pyramid search avoids scoring every block pair, targeting log-linear selection | Selection and execution costs still matter. Not evidence of lineage to DeepSeek DSA/CSA/HCA |
| [Mixed-Dimension KV](https://arxiv.org/abs/2603.20616), [Periodic Weak Spots](https://arxiv.org/abs/2609.36322) | Budget allocation across compression dimensions, and tests of position phase under chunked compression | Average scores can miss phase-specific failure; sweep positions, tasks and cache layouts |
| [Virtual Width Networks](https://arxiv.org/html/2511.11238v2#S5.SS2.SSS2) (v1 Nov 14, 2025) | A wider residual and embedding state than the backbone; each layer reads down to a narrow input, runs attention or the FFN, and writes back to the wider state | On the authors' 3.3B-active MoE at 8× virtual width, reaching the same next-token and next-two-token training losses required 1/2.5 and 1/3.5 of the baseline tokens, respectively; not a wall-clock or inference gain |
| [SeeDNorm](https://arxiv.org/abs/2510.22777) (v1 Oct 26, 2025; ICLR 2026) | Seed and Beihang make the normalization rescaling depend on the current input to retain input-norm information | At 1T tokens, the authors' adapted OLMoE-7B (1B active) moves C4 English validation loss from 2.644 to 2.631 and ARC-Challenge from 40.8 to 44.5 in [Table 1](https://arxiv.org/pdf/2510.22777v3#page=7); not evidence of Ai2 adoption |
| [SMELT](https://arxiv.org/abs/2609.01343), [MoLT](https://arxiv.org/abs/2611.34923) | Match per-token FLOPs, non-embedding parameters and KV before testing loops; MoLT learns cross-loop KV selection and reports 1.7× validation-CE token efficiency at 700M in one comparison | Count physical weights once but all executed passes. Token efficiency is not decode speed; continuing Qwen3.5-0.8B is Seed adapting Qwen |
| [Ouro / Scaling Latent Reasoning](https://arxiv.org/abs/2510.25741) | Open 1.4B/2.6B physical-parameter language models that repeat shared blocks and can spend extra compute on depth | Additional loops change arithmetic and latency but do not add independent weights. Separate teams have retrained this architecture and studied speculative decoding on its checkpoints |
| [FlashMorph2](https://arxiv.org/abs/2611.24809) | Selects full versus linear attention by executing discrete sampled architectures and recovering weights jointly | Qwen conversion at 0.6B–8B, not adoption by the Qwen team |
| [Recycler](https://seed.bytedance.com/en/public_papers/1792932657675) | A lightweight adapter passes a previous continuous hidden state alongside the next discrete token; author MTP experiments motivate what the discrete path loses. Its two-pass training approximation costs about 2× standard training | Changes the target model computation. Not improved speculative acceptance for unchanged weights; test serving and parallel semantics separately |

[In-Place TTT](https://arxiv.org/abs/2604.06169) and [Modular TTT](https://arxiv.org/abs/2608.07110) replace continuous state transfer with adaptable layers. In-Place TTT updates part of the request’s own FFN, leaving global serving weights intact; test isolation, reset and long-sequence cost.

### Diffusion and multimodality share testable design choices

- Seed Diffusion, [Stable-DiffCoder](https://arxiv.org/abs/2601.15892), [Improved Large Language Diffusion Models](https://arxiv.org/abs/2606.25331), and [Multi-Mask DLM](https://arxiv.org/abs/2607.19686) address parallel positions, fill steps and equal-budget baselines; Stable-DiffCoder uses Seed-Coder architecture/data/training as a control and starting point, an internal or joint reuse.
- [Cola-DLM](https://arxiv.org/abs/2605.06548) → [Cola2](https://arxiv.org/abs/2610.31305): diffuse in semantic space, then decode into words; Cola2 co-adapts span encoding, flow latent prior and block-causal diffusion token decoder. Reported source tokens total 346.03B; initialized components and an unconverged checkpoint limit comparison with scratch-training budgets.
- [Context Unrolling](https://arxiv.org/abs/2604.21921), [Representation Forcing](https://arxiv.org/abs/2605.31604), [UniDDT](https://arxiv.org/abs/2606.16255), [Long-Context VLM](https://arxiv.org/abs/2605.13831) target context organization, representation bottlenecks, joint understanding/generation and long-context training; each can be ablated separately, and their combined deployment in Seed2.1 remains unconfirmed.

### Expert specialization emerges in feature space

[SAE Interprets MoE v2](https://arxiv.org/abs/2611.08089v2) (revised December 2) trains a sparse autoencoder to identify MoE output features in layers 4, 30 and 46 of Qwen3-30B-A3B, then splits feature pre-activations across router-weighted expert contributions using the affine encoder. Selection frequency and feature contribution diverge; most features depend on one or two experts, and at layer 30, 19 of 20 pairs with Jaccard overlap above 0.05 share a broad domain. Corpus, threshold and model matter, so choosing 1K or 2K experts still requires measuring specialization, load balance and cross-device traffic together.

## 4. RL and systems make the workload sustainable
{: #systems}

| Layer | Primary work | What it changes |
| --- | --- | --- |
| Train/serve numeric consistency | [When Speed Kills Stability](https://yingru.notion.site/When-Speed-Kills-Stability-Demystifying-RL-Collapse-from-the-Training-Inference-Mismatch-271211a558b7808d8b12d403fd15edda), [Full-Pipeline FP8 RL](https://arxiv.org/abs/2609.22870) | Identical weight labels need not imply identical rollout/update probabilities under different kernels and precision. The first studies mismatch and extreme ratios. The second calibrates clipping bias in 8–32B GRPO/DAPO tests, not measured production speedup |
| Update and controllability | [UP](https://arxiv.org/abs/2607.06987), [RLEC](https://arxiv.org/abs/2610.35059), [Reference Guided RL](https://arxiv.org/abs/2603.01223), [PAG](https://arxiv.org/abs/2506.10406) | Asymmetric constraints by advantage sign, confidence/abstention targets, guidance for hard problems, and multi-turn self-verification; four different choices for producing a learning signal |
| Agent and trajectory pipeline | [Laminar](https://github.com/verl-project/laminar), [DistRS](https://www.usenix.org/conference/nsdi26/presentation/zhu-ruidong), [TensorHub](https://arxiv.org/abs/2604.09107), [ObsSpec](https://arxiv.org/abs/2610.15246), [Multi-turn context summarization](https://arxiv.org/abs/2510.06727), [AgentGym-RL](https://arxiv.org/abs/2509.08755) | Decoupled rollout/updates, elastic reward service, object-style weight distribution and tool-observation speculation. TensorHub reports up to 6.7× improvement to standby stalls, 4.8× weight-transfer improvement, and 19× less cross-DC rollout stall in separate settings. ObsSpec reports 9.3%/14.2% lower agent latency at 8B/32B, not total iteration time |
| Effective training time | [ByteRobust](https://arxiv.org/abs/2509.16293), [Reflex](https://doi.org/10.1145/3803437.3805245), [OpGuard](https://www.usenix.org/conference/osdi26/presentation/zhou-ziming), [SDCHunter](https://www.usenix.org/conference/osdi26/presentation/zheng) | ByteRobust reports 97% ETTR for a **single 9,600-GPU, three-month job** on a roughly 200,000-GPU platform. Reflex localizes failures, OpGuard uses bitwise boundaries/fingerprints and reports finding over 20 production bugs, and SDCHunter investigates silent corruption. Fleet size is not job size; ETTR is not MFU |
| Data, parallelism, planning | [OSDI data pipeline](https://www.usenix.org/conference/osdi26/presentation/chen-luofan), [MegaScale-Omni](https://arxiv.org/abs/2605.08962), [Charon](https://arxiv.org/abs/2605.17164), [NSP](https://arxiv.org/abs/2609.22755), [veScale-FSDP](https://arxiv.org/abs/2602.22437), [FlexTrain](https://openreview.net/forum?id=h2yhNcbwSL), [FastCI](https://arxiv.org/abs/2610.01967) | The data system reports 16,800→4,000 wasted GPU-hours per evaluation. Omni separates visual and LLM parallelism. Charon simulates. Its tested NVIDIA configurations show <5.35% error and its near-10,000-GPU training case <3.74%, not an error bound for other platforms; NSP handles variable lengths; FSDP and FlexTrain handle distributed state and elasticity; FastCI accelerates engineering validation, not training throughput |
| Fast inference and communication | [SwiftSpec](https://arxiv.org/abs/2506.11309), [Split-KV](https://arxiv.org/abs/2611.05926), [CoCoQuant](https://openreview.net/forum?id=Bxyc3JZtAB) | SwiftSpec's public Llama3.3-70B int4-AWQ example reports **369 tok/s on eight H800s**. Split-KV keeps K/V local during drafter training and reports 85–91% weak scaling at CP64 or up to 3.67× versus the fastest CP baseline; not serving speed. CoCoQuant co-optimizes communication and compute precision |

In the Seed/university [POLARIS](https://seed.bytedance.com/en/blog/seed-s-open-source-rl-recipe-makes-4b-model-rival-235b-on-math-reasoning) recipe, filtering data per model and tuning rollout diversity narrows the 4B–235B gap on AIME; general parity remains untested.

![Agentic RL modules and dataflow]({{ '/assets/en/seed-research-rl-flow.svg' | relative_url }})

The chain runs environment/rollout → trajectories and weight versions → aligned logprobs → optimizer → recovery → next rollouts. Measure useful training tokens and successful tasks per time, alignment error, P95 weight wait, environment tails, dropped samples/steps and quality after recovery. Faster kernels may simply shift the bottleneck.

[VeOmni](https://arxiv.org/abs/2508.02317) unifies multimodal training recipes, parallelism and sharding. Its August 2025 preprint is separate from initial code release and proceedings; unlike the standalone Omni paper, VeOmni has explicit adoption evidence in a downstream model report.

### Inference gains need separate algorithm and kernel controls
{: #kacobench}

[Seed's joint KACoBench paper](https://arxiv.org/pdf/2612.05286v1) (December 3 v1, Tables 2–4 and 9–10) has 67 local-operation, 92 module and 44 model-level cases. Local and module tests constrain error, most model tests check task quality; agents can alter algorithms and kernels. Failures score 1 (keep baseline), and hierarchical geometric means aggregate the results—deployment throughput awaits measurement.

| Stable Diffusion arm | Algorithm | UNet execution | Speed vs. original baseline |
| --- | --- | --- | ---: |
| Baseline | 50 PNDM steps | Original compile and fallback path | 1.00× |
| Algorithm only | 20 DPM-Solver++ / Karras steps | Original path | 1.64× |
| Implementation only | 50 PNDM steps | Compilation, channels-last and cuDNN autotune | 0.89× |
| Both | 20 DPM-Solver++ / Karras steps | Same candidate UNet path | 2.26× |

The four-arm comparison exposes interaction: multiplying individual changes predicts 1.46× (1.64×0.89) against 2.26× measured, with the specific low-level driver unisolated. Of 159 default-qualified Seed-Evolving submissions, 78 ran faster but failed stricter quality checks; re-optimization on a second unnamed GPU raised the score 2.53→3.47 while pass rate stayed 78.3%. Fix the gate, hardware and request shape; compare startup, steady state and qualified end-to-end throughput.

Scores: Claude Opus 5 5.43, Kimi K3 4.78, GPT-6.1 Sol 4.74, Seed-Evolving 2.53, DeepSeek-V4.1-Flash 2.42. One run per model/case/setting, capped at two hours and 100 turns; GPT used Codex CLI, others Claude Code. This ranks settings and their optimization outcomes; general model capability needs its own evaluation.

### Training gains must reach the critical path
{: #veomni-systems}

[VeOmni v0.1.15](https://github.com/ByteDance-Seed/VeOmni/releases/tag/v0.1.15) shipped December 9; distinguish the tagged changes from later main merges:

| Mechanism | Public validation | First question for acceptance |
| --- | --- | --- |
| **DSpark draft training**, in release. [#1502](https://github.com/ByteDance-Seed/VeOmni/pull/1502) / [#1554](https://github.com/ByteDance-Seed/VeOmni/pull/1554) | DeepSeek-V4.1-Flash training, conversion and export. By default, MTP loss does not send gradients to the backbone, token embeddings or shared output head | The backbone can still update from its own loss. For a genuinely frozen target, verify optimizer parameter groups and weights before and after. Measure accepted length and serving speed separately |
| **Ascend CANN DSA context parallelism**, in release. [#1477](https://github.com/ByteDance-Seed/VeOmni/pull/1477) | The kernel infers position from KV length minus Q length. The adapter narrows KV to a shard's query end; packed shards handle intersecting samples separately. Train comparison: two layers, 4K, 99 steps; CP1→2 also changes EP4→8 | Fix device count and EP before isolating CP. Measure correctness, replicated KV and actual communication. This does not establish full-model long-context scaling |
| **AMD ROCm Triton sparse indexer**, post-tag main. [#1442](https://github.com/ByteDance-Seed/VeOmni/pull/1442) | MI308X indexer forward and backward **25.18→4.71 ms**; eight-device, three-layer BF16 SFT proxy **1036.88→1026.34 ms/step**. Chunked long-context scoring retains exact Top-k. The indexer-loss path requires CP and Ulysses SP both at 1 | **5.35× at operator level, about −1.02% step latency.** Different tests cannot reveal the operator's step-time share. Profile computation, overlap and blocking in one run |
| **EP reduction and Muon memory**, in release. [#1548](https://github.com/ByteDance-Seed/VeOmni/pull/1548) / [#1532](https://github.com/ByteDance-Seed/VeOmni/pull/1532) / [#1567](https://github.com/ByteDance-Seed/VeOmni/pull/1567) | Stable sort and FP32 accumulation for repeated expert tokens. A100 combined permute/unpermute sped up 1.29–4.11×; the smallest unpermute alone slowed. Muon batches CPU momentum transfers; a separate change released all-to-all temporaries sooner (−14.3% in two local H20 configurations) | Check operator values, global clipping/updates, end-to-end working set and restart. Temporary-buffer savings are not total device-memory savings |

### FP8 training and rollout can diverge
{: #rollout-parity}

After release, [VeOmni #1543](https://github.com/ByteDance-Seed/VeOmni/pull/1543) evaluates floating-point training export with online rollout quantization. Rowwise training uses power-of-two weight scales, vLLM amax/448, and even tensorwise/per-tensor pairing differs in kernels and rounding. The author reports on Qwen3-0.6B/1.7B, 64 prompts and 7,615 response tokens: paired mean full-vocabulary KL 0.0233 / 0.0248 nats/token from fixed-version forward passes; RL convergence remains to be measured.

![Weight and probability alignment between FP8 training and rollout]({{ '/assets/en/seed-research-fp8-parity.svg' | relative_url }})

Pin weights and prefixes, keep a BF16 reference and inspect both encodings, same-token log probabilities and full-vocabulary KL before varying async weights; this isolates numerical drift from stale policy. Cognition’s adoption establishes a particular stability component, leaving thresholds model-specific.

### A correct agent result carries its own cost
{: #agent-contracts}

The Rutgers–ByteDance [Ouroboros](https://arxiv.org/html/2612.08291v1) revises, writes and retires reusable experience assets (unrelated to looped Ouro); reported SkillsBench rises 70.3% to 77.4%, with other tasks untested here. [Pacta](https://arxiv.org/html/2612.10222v1) (December 7, ByteDance) prompts existing Seed 2.1 Pro for checkable evidence, plans and outcomes, using validated DSL data plans. Spider achieved 88.03% against 75.36% for same-model direct SQL, spending 14.47M vs. 4.28M tokens (~3.38×, unequal budgets). Production resolution 93.9% covers 462/492 trackable outcomes within 500 cases; compare application quality and cost under matched budgets, distinguishing human review, unexecuted and unresolved states.

## 5. Trace adoption from the downstream source
{: #impact}

Read downstream reports and code for architectural descent, training use, framework support, benchmarking and distribution. VeOmni porting DeepSeek and Intern Lumina U2 using VeOmni run in opposite directions.

| Downstream or subject | Direct evidence | Assessment |
| --- | --- | --- |
| **DeepSeek mHC → V4** | [mHC](https://arxiv.org/html/2512.24880v2) names HC as its predecessor; [V4 §2.2](https://arxiv.org/html/2606.19348v1#S2.SS2) discloses its constrained residual design | **A/C, modified adoption.** Seed [Hyper-Connections](https://arxiv.org/abs/2409.19606) v1 is from September 2024. V4 uses DeepSeek's variant, not in-window HiRes |
| **Qwen3.8-Flash-Next → Qwen4-35B-A3B** | [Qwen's own §2.2](https://arxiv.org/html/2608.30320v1#S2.SS2) cites Seed HC; the [release repo](https://github.com/QwenLM/Qwen4) identifies Flash-Next as an architecture preview; the [released checkpoint config](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json) specifies four branches | **A/C, architectural derivative; C for the in-window VWN related-work citation.** Qwen retains the widened state, with channel-wise read gates and a scalar write gate per branch, without a separate cross-branch mixing matrix. Not direct adoption of DeepSeek mHC or Seed VWN |
| **DeepSeek Engram** | [Engram §3.2 and §7](https://arxiv.org/html/2601.07372v1#S3.SS2) benchmark [Over-Tokenized Transformer](https://arxiv.org/abs/2501.16975)'s input hash n-gram approach and cite UltraMemV2 | **B/C, baseline and citation.** Locations and mechanisms differ; OTT's January 2025 v1 is outside, ICML publication inside; UltraMemV2 is inside |
| **DeepSeek-V3.2 mask** | [§3.1 Eq. 9](https://arxiv.org/html/2512.02556v1#S3.SS1) screens on mean sequence log-ratio, with a negative-advantage condition. Seed studies related geometric ratios/masking | **Similarity established; direct attribution not established.** Different rules and no explicit reference to the Seed report in this section |
| **Cognition/Windsurf SWE-grep** | [Cognition's training report](https://cognition.com/blog/swe-grep) links Seed's mismatch study while describing masking extreme-ratio trajectories; SWE-grep powers Fast Context | **A, explicit adoption of a training component.** Not reuse of the base weights or the whole RL stack |
| **Shanghai AI Laboratory / Intern Lumina U2** | [Report §§5.2–5.3](https://arxiv.org/html/2610.20818v1#S5) names VeOmni, CANN and HCCL. The 16.9B-total/~1.4B-active model used 1,024 Ascend 910B NPUs in all five stages; Table 3 sums to about 1.05T tokens including SFT. The [public code](https://github.com/InternLM/InternLumina-U2/tree/ascend-npu-support) also includes a VeOmni derivative | **A, external use of a training framework.** The 192-GPU reference totals 650B tokens, with different hardware, parallelism and budget. This does not measure VeOmni's speedup or establish use of a Seed base model |
| **Ant/Robbyant LingBot-VLA** | [Report §4.2](https://arxiv.org/html/2601.18692v1) adapts VeOmni's HSDP idea into sharding groups for action experts | **A/C, a modified method used in training.** Not evidence that the complete framework was deployed |
| **DAIMLD / Closing the Loop** | The [report](https://arxiv.org/html/2610.00673v2) retains Ouro's recurrent architecture and trains a 1.4B model from scratch on 310B tokens. It trails the same-size Ouro on most benchmarks | **B, independent architecture reuse.** No released Ouro weights or matched-budget quality comparison |
| **SJTU and Tongji / LoopAhead** | The [report](https://arxiv.org/html/2610.21594v2) uses three frozen Ouro checkpoints, fixes four loops per token and evaluates draft networks on A40 | **B, external inference research using released weights.** One request per GPU, not production throughput or a direct comparison with DSpark/MTP |
| **vLLM/NVIDIA AFD** | [vLLM RFC #22799](https://github.com/vllm-project/vllm/issues/22799) and [NCCL #2111](https://github.com/NVIDIA/nccl/issues/2111) discuss attention/FFN separation with ByteDance and other precedents | **C, design reference.** [MegaScale-Infer](https://arxiv.org/abs/2504.02263) v1 precedes the window, SIGCOMM publication falls inside; not proof of unchanged M2N deployment |
| **RobustRL/ByteRobust** | [OSDI 2026 RobustRL](https://www.usenix.org/conference/osdi26/presentation/chen-zhenqian) implements it as a fault recovery baseline on 256 GPUs with Qwen3-8B-Math and injected faults | **B, independent baseline.** Different workloads and fault injection do not contradict the original production ETTR |
| **TRL/verl ecosystem** | [TRL DAPO documentation](https://huggingface.co/docs/trl/main/en/paper_index#dapo-an-open-source-llm-reinforcement-learning-system-at-scale) and [verl's public examples](https://github.com/verl-project/verl) | **A/B at tooling level.** [DAPO](https://arxiv.org/abs/2503.14476) v1 predates the window. Support for DeepSeek/Qwen weights is not upstream adoption |
| **OpenAI, Google and Anthropic as subjects** | [HarnessDev](https://arxiv.org/html/2609.01437v1) studies agents across GPT/Claude/Gemini/DeepSeek/Qwen. [Chain-of-Experience](https://arxiv.org/html/2608.18027v1) uses APIs including GPT-5 and o3 to test weight-free experience reuse. [OpenAI gpt-oss](https://arxiv.org/html/2508.10925v1) does not establish the reverse relationship | **D, evaluated by Seed.** Built-in and shared harnesses can change rankings. gpt-oss released before Seed-OSS |
| **Qwen analysis** | [SAE Interprets MoE](https://arxiv.org/abs/2611.08089v2) decomposes expert contributions in Qwen3-30B-A3B; [Cross-Layer TopK](https://arxiv.org/abs/2611.09233) studies sparse cross-layer interpretation. MoLT and FlashMorph2 use Qwen as a starting point | **D, study or adaptation.** Not Alibaba adopting Seed's architectures |
| **MTEB/Seed1.6-Embedding** | A third-party benchmark implements the API | **B, integration.** Enables testing, not training adoption |
| **MiniMax M1 and Meituan LongCat-Flash-Thinking** | [MiniMax §2](https://arxiv.org/html/2506.13585v1) explicitly uses DAPO dynamic sampling and length penalty. [LongCat §3.2.2](https://arxiv.org/html/2509.18883v2#S3.SS2.SSS2) credits DAPO among clipping antecedents and changes the dynamic sampling to sampling with replacement | **A, component adoption with modifications.** Downstream reports are inside; original DAPO is outside. Neither CISPO nor LongCat is unmodified DAPO |
| **Kimi K2.5 / MiniMax M2** | [Kimi 2.5](https://arxiv.org/html/2602.02276v1) uses Seed-led FinSearchComp T2/T3. [MiniMax M2](https://huggingface.co/MiniMaxAI/MiniMax-M2) reports 65.5 on the global slice and identifies its own evaluations versus third-party official scores | **B, external benchmark adoption.** The two slices are not interchangeable, and this is not training adoption |
| **Adobe, Vercel and Runway** | [Adobe Firefly](https://www.adobe.com/uk/products/firefly/partner-models/seedance.html), [Vercel AI Gateway](https://vercel.com/changelog/seedance-2.0-video-now-available-on-ai-gateway) and [Runway API](https://dev.runwayml.com/learn/seedance-2-0-api) offer Seedance 2.0 | **A, product distribution.** Not third-party use of its training algorithm |

### Qwen keeps four residual streams with lighter gates
{: #qwen-gated-residual}

Each token carries four streams. Qwen weights channels per branch and combines them into one attention or FFN input; the output adds back to each branch’s prior residual using a scalar gate. Dropping the separate prior-residual mixing matrix still connects the four streams via shared reads/writes. DeepSeek mHC retains and constrains it. [Qwen §2.2](https://arxiv.org/html/2608.30320v1#S2.SS2) · [DeepSeek mHC](https://arxiv.org/html/2512.24880v2)

| Qwen ablation, 25B-A3B / 560B tokens | Training loss | Mean across nine downstream tests |
|---|---:|---:|
| Pre-norm | 1.617 | 50.91 |
| Static mHC | 1.596 | 52.49 |
| Dynamic mHC | 1.594 | 54.47 |
| Gated Residual | 1.590 | 54.66 |

The last three have four branches. Static-to-dynamic mHC cuts loss 0.002 for a downstream gain of 1.98 points, versus pre-norm to static mHC at 0.021 and 1.58 points; track both. Qwen’s controlled ablation leaves component-level effects for released Qwen4 undetermined. VWN receives a related-work citation, and GatedNorm is credited to [Qiu et al.](https://arxiv.org/abs/2601.22966), leaving SeeDNorm adoption unsubstantiated.

Two studies run in the opposite direction:

- DeepSeek V4 retrieval varies by phase: at 128K, [Periodic Weak Spots Fig. 2](https://arxiv.org/pdf/2609.36322) reports best–worst position-phase gaps of about 40.2→19.1 points for V4-Flash base→post-trained, 34.8→14.8 for V4-Pro, and 6.1 for V4.1-Flash-0910. The 40-point gap concerns phases; average performance needs its own estimate, making this a more diagnostic KV test than pooled scores.
- [EdgeBench](https://arxiv.org/html/2607.05155) fits experience improvement over long interaction on 134 realistic tasks, with Codex, Claude Code and context budgets differing. These environmental curves confound backbone and executor, leaving pretraining scaling untested. [WideSeek](https://wideseek-ai.github.io/) and [FinSearchComp](https://arxiv.org/abs/2509.13160) study GPT/DeepSeek systems’ search breadth and financial retrieval, leaving training adoption unestablished.

[DeepSeek V4.1 §2.4](https://arxiv.org/html/2609.19969) confirms its Single-Pass mHC and Engram. Traceable ancestry leads to a distinct descendant; wholesale use needs separate evidence. Original DAPO, [MegaScale-MoE](https://arxiv.org/abs/2505.11432), [MegaScale-Data](https://arxiv.org/abs/2504.09844), [Triton-distributed](https://arxiv.org/abs/2504.19442) and ShadowKV belong to earlier history despite later revisions, indexing and conference publication.

## 6. Adjacent modalities expose visible distribution

[Seedance 1.0](https://arxiv.org/abs/2506.09113), [1.5 pro](https://arxiv.org/abs/2512.13507) and [2.0](https://arxiv.org/abs/2604.14148) progress from video through native audio/video to richer controls; the [2.5 release](https://seed.bytedance.com/en/research/) is a product milestone distinct from a full paper. [SeedVR2](https://arxiv.org/abs/2506.05301) has a [ComfyUI workflow](https://github.com/Comfy-Org/docs/blob/main/tutorials/utility/seedvr2.mdx). [Seedream 4.0](https://arxiv.org/abs/2509.20427) unifies generation, editing and image composition; [Seedream 5.5](https://seed.bytedance.com/en/seedream5_5) marks another product release.

External distribution and workflows are verifiable; inherited training methodology requires separate evidence.

[Seed LiveInterpret 2.0](https://arxiv.org/abs/2507.17527), [SeedRealtime](https://seed.bytedance.com/en/seedrealtime), [full-duplex speech/expression/gesture research](https://arxiv.org/abs/2610.21452), [Seed3D 1.0](https://arxiv.org/abs/2510.19944)/[2.0](https://arxiv.org/abs/2605.13862), and [GR-3](https://arxiv.org/abs/2507.15493) cover interaction latency/temporality, unified conditioning, world models and action; keep their native-modality scores separate from language boards. November 2026 [VaRL](https://arxiv.org/abs/2611.40610) studies diffusion post-training, with Seedream or Seedance uptake unconfirmed.

For unified understanding/generation, distinguish artifacts from papers. The August [GenFirst paper](https://arxiv.org/abs/2608.29335) shapes latents using generation before increasing reconstruction pressure; December 2 brought [EAR training and sampling code](https://github.com/ByteDance-Seed/GenFirst/commit/138509545c) and [model artifacts](https://huggingface.co/ByteDance-Seed/GenFirst), with distinct code and noncommercial weight terms. [UniFlux](https://arxiv.org/html/2612.06439v1) uses shared cross-modal rewards for image understanding and generation in joint ByteDance work, with FLUX creator adoption unsupported. [NativeFOA](https://arxiv.org/abs/2612.03408) is adjacent spatial audio collaboration.

## 7. Test at matched quality before planning capacity
{: #takeaways}

1. Architecture: compare HiRes, ConceptMoE and MoLT on real token distributions at equal quality, measuring FLOPs, tokens, activation memory, HBM traffic and communication before sizing hardware; verify online latency separately from validation-loss token savings.
2. Inference: cross old/new algorithms and kernels in at least four arms at fixed load, gate and hardware; report operator/step time and qualified throughput together.
3. RL: pin policy; test encodings, log probabilities, draft gradients and backbone updates separately, then change parallelism or asynchronous refresh one boundary at a time. Count agent tool wait, rewards and verification; track useful samples and task completion at fixed quality.
4. Adoption: trace downstream sources for lineage, training implementation, serving, benchmark integration and distribution; strongest evidence covers specific techniques and open tooling—undisclosed base architecture still requires proof.

## Appendix: discovery and thematic ledgers
{: #catalog}

- [Official discovery records (CSV)]({{ '/assets/seed-publications-window.csv' | relative_url }}): December 5 snapshot of in-window official index dates, including neighboring areas/exclusions for audit; off-index additions are separate, and index dates may follow publication.
- [Thematic research index (CSV)]({{ '/assets/seed-research-core-index.csv' | relative_url }}): core and extended reading organized by topic, date basis, artifact class and primary URL, distinguishing in-window first disclosures, prior history and product cards.
- [Hugging Face papers](https://huggingface.co/ByteDance-Seed/papers), [GitHub organization](https://github.com/ByteDance-Seed), and [official publications](https://seed.bytedance.com/en/public_papers/) cover different slices.

Reproduce by traversing the 15 newest-first official pages, deduplicating language responses via ArticleID, converting dates to China Standard Time, and checking core v1 or original artifacts. Cross-lab citation totals would mix arXiv/venue duplicates, mentions, code and adoption; the review confines claims to located evidence.
