---
title: "Did anyone solve JEPA? What changed for robot planning and compute"
date: 2026-12-15T08:07:00+08:00
summary: "A claim is not a release. We examine SADL, INTACT and where world models may shift training and inference compute."
section: explainer
label: "World models"
tags: [JEPA, Robotics, Compute]
demo: false
last_modified_at: '2026-12-26'
permalink: /en/2026/12/15/jepa-breakthrough-world-model-compute/
translated_on: '2026-12-26'
source_sha256: d9b928d64a013e4b227b638da3fe9b1136d9106e52c3fd7aab4b85d6c5cf6f76
sources:
  - title: "Public mirror of Junhan Sun's X post"
    url: "https://teapawt.org/DavidSunok47/status/2132123317746499813"
  - title: "Junhan Sun's research homepage"
    url: "https://davidsunok.github.io/"
  - title: "INTACT v2: method, controls and appendices"
    url: "https://arxiv.org/html/2607.26056v2"
  - title: "INTACT official code"
    url: "https://github.com/zju3dv/INTACT-JEPA"
  - title: "SADL v1: collapse, ablations and training controls"
    url: "https://arxiv.org/html/2611.21596v1"
  - title: "SADL official code"
    url: "https://github.com/zju3dv/SADL"
  - title: "Original I-JEPA paper"
    url: "https://arxiv.org/abs/2301.08243"
  - title: "LeJEPA: stable self-supervised embeddings"
    url: "https://arxiv.org/abs/2511.08544"
  - title: "LeWorldModel: end-to-end world models from pixels"
    url: "https://arxiv.org/abs/2603.19312v3"
  - title: "V-JEPA 2: video and robot training data"
    url: "https://ai.meta.com/research/publications/v-jepa-2-self-supervised-video-models-enable-understanding-prediction-and-planning/"
  - title: "RoboJEPA: predictor scaling and compute"
    url: "https://arxiv.org/html/2610.10515"
  - title: "Short Hops, Long Plans: long-horizon failures and waypoints"
    url: "https://arxiv.org/abs/2612.11606v1"
  - title: "VL-JEPA v2: vision-language and selective decoding"
    url: "https://arxiv.org/abs/2512.10942v2"
  - title: "Cross-modal representation alignment: assumptions and results"
    url: "https://arxiv.org/abs/2610.39302"
  - title: "WARP-JEPA: amortized planning and failure modes"
    url: "https://arxiv.org/html/2611.10806v1"
  - title: "Junhan Sun's December 13 reply on X"
    url: "https://x.com/DavidSunok47/status/2132133109256913271"
  - title: "LeCun's 2022 position paper on autonomous machine intelligence"
    url: "https://openreview.net/forum?id=BZ5a1r-kVsf"
  - title: "Google DeepMind: RT-2 represents actions as tokens"
    url: "https://deepmind.google/blog/rt-2-new-model-translates-vision-and-language-into-action/"
  - title: "DreamerV3: latent world model and action policy"
    url: "https://www.nature.com/articles/s41586-025-08744-2"
editorial_version: v2
---


Sources were checked at **08:07 Beijing time (UTC+8) on December 15, 2026**. We distinguish author-reported experiments, conclusions drawn from papers, and our illustrative calculations.

**The meaningful JEPA result is that a robot may substitute one or a few forward passes for much of its online action search.** In INTACT's public comparison, its direct action head cuts planning time from **1,480 ms to 3.9–4.8 ms**. That is a particular planner benchmark, not a 300× robot speedup or a reason to buy 300× fewer pretraining accelerators.

## 1. The news is a claim, not a new paper

On December 13, Zhejiang University PhD student Junhan Sun posted on X that he had solved JEPA and would open-source the work. A [public mirror of the post](https://teapawt.org/DavidSunok47/status/2132123317746499813) confirms the wording, not the method. His [research homepage](https://davidsunok.github.io/), public lab code, and arXiv list **SADL, posted November 16**, and **INTACT, first posted July 28 and revised to v2 on December 3**, with corresponding code. At our cutoff, we did not find a new paper, weights, or reproducible experiment clearly tied to the announcement. Social reactions and unaffiliated repositories do not constitute an author release.

Solving JEPA can mean at least four different things: **preventing collapse, retaining action-relevant information, reliably solving long tasks in new environments, or learning useful shared states across modalities**. Progress on one does not establish the next. The strongest current evidence covers the first two, on specified tasks.

## 2. What is being predicted?

Take a robot arm pushing a cup. A generative video model could try to draw the next frame. An action-conditioned JEPA encodes the current scene as a state and predicts how that state changes if an action is taken. A useful representation keeps the cup's position, contact and occlusion, without reproducing the tablecloth. If it also drops the handle orientation or whether the gripper is slipping, a small prediction error is worthless.

In training, the target encoder sees an actual future observation; the predictor gets only the inputs available at deployment. The original [I-JEPA](https://arxiv.org/abs/2301.08243) predicts **features of masked regions of the same image**; the target is not necessarily the next time step, and there is no action input. Action-conditioned variants learn how an intervention changes the world. JEPA is an objective and an architecture family compatible with ViTs, Transformers and autoregressive latent rollouts. A product that needs text or video can still use a decoder.

![JEPA's prediction and target training branches, search and direct control at deployment, and the sensor feedback loop]({{ '/assets/en/diagrams/jepa-breakthrough-world-model-compute.svg' | relative_url }})

### SADL: why the projector can hide collapse

If the encoder maps every input to the same vector, the predictor can hit the target easily, and the system has learned nothing. A subtler case is an encoder dominated by a shared component. Projector normalization removes that component, so projector statistics may look healthy even while useful input differences shrink. SADL measures a gap between the variation demanded by the target space and the variation the encoder supplies. If there is a shortfall, it penalizes the encoder directly without adding a trainable network. This is distinct from [LeJEPA's SIGReg](https://arxiv.org/abs/2511.08544), which regularizes the embedding distribution; SADL asks where that signal actually reaches.

In the ten-seed LeWM audit reported in [SADL v1](https://arxiv.org/html/2611.21596v1), the specified Flash + SIGReg control collapsed in **5/10** seeds; with SADL added, **0/10**. In the corresponding settings, the authors report effective rank at **3.4–6.4×** baseline after one epoch and latent prediction error down to **1/20–1/303** of baseline. These are training diagnostics, not multiples of success rate or throughput. The appendix has a more sobering data point: on CIFAR-10, reaching **80%** of the baseline's final accuracy took about **17%** fewer updates, yet in the five-seed comparison it did not reach the baseline's final accuracy any sooner. That is narrower than a universal training speedup.

### INTACT: learning the inverse of search, with an optional check

Action-labeled trajectories provide two training signals. An observed local transition gives inverse-dynamics supervision; a future goal supplies the kind of condition available at deployment. Both train the same action operator, which maps the current state and intent straight to an action chunk. Deployment can use that output directly or verify nearby alternatives. The robot executes a chunk, observes again and replans. This requires **trajectories with recorded actions**, not just unlabelled internet video.

[INTACT v2's matched comparison and appendices](https://arxiv.org/html/2607.26056v2) use the same family of one-epoch task-specific checkpoints. Success is a four-task macro average; latency comes from a separate planner measurement, so the two columns come from different measurements.

| Planner | Candidate slots per plan | Planner latency | Four-task macro success |
| --- | ---: | ---: | ---: |
| Pure CEM search | 9,000 | 1,650 ms | 80.86% |
| Actor-assisted CEM | 9,000 | 1,480 ms | 94.61% |
| Direct action | 0 | 3.9–4.8 ms | 95.61% |
| Guarded A local verification | 384 | 203 ms | 96.58% |

Using actor-assisted CEM as the baseline, Direct improves planner latency by about **308–379×**. Guarded A improves it by about **7.3×**, despite using **1/23.4** as many candidate slots. Forward-pass structure, fixed overhead, parallel utilization, and verification all matter. One training epoch is not learning the world from scratch, and it is not a training-FLOP ratio.

**Watch the evaluation denominator.** Under the older official protocol, **38.38%** of valid Cube samples already met the success threshold at the start, and a random controller scored **49.00%**. The authors switched to a corrected CLEAR-LeWM Moderate protocol that drops those starts and changes sampling: random control falls to **15.67%**, while task-specific Direct still scores **100%**. The same table did not run Direct under Strict, so it does not establish stricter pose or hold-time performance. A separate shared four-task encoder scored **91.22%** in Direct mode and **90.53%** with Guarded A. Verification can make control worse, and neither number is the task-specific 95.61%. The real-robot bell experiment scored **24/40**, after training on **16,000 simulated episodes** with no real-robot fine-tuning. Its **15–16 ms** on an RTX 5060 is still planner-side. Transfer to hardware is encouraging but narrow.

<h2 id="llm-architecture-debate">3. When someone says “LLMs are the wrong path,” which layer do they mean?</h2>

Junhan Sun wrote **“LLMs really are the wrong path”** in a [follow-up on X](https://x.com/DavidSunok47/status/2132133109256913271) at **23:18 Beijing time on December 13**. He was not saying that Transformers had been proved wrong. It was a judgment about the research direction, with no specified task, compute budget, or replacement model. [LeCun's 2022 position paper](https://openreview.net/forum?id=BZ5a1r-kVsf) had proposed an architecture for autonomous systems in which perception, memory, prediction, cost assessment, and action can be separate modules. It is a research proposal, with no experiment overturning LLMs.

![Three different layers: Transformer backbone, predictive training objective, and closed-loop control]({{ '/assets/en/diagrams/jepa-llm-architecture-layers.svg' | relative_url }})

**First, the backbone: this is not an indictment of attention.** A Transformer describes how sequence elements exchange information. JEPA describes what to predict and where the target comes from. I-JEPA uses a ViT, so a Transformer can implement a JEPA. Autoregression only says that predictions are made sequentially. A JEPA world model can feed each predicted **latent state** into the next step without generating text.

**Second, the training objective: continuing text does not guarantee prediction under intervention.** Language pretraining mainly fits the probability of the next token given the preceding ones. Writing code or natural language requires emitting the right symbols, so this objective is well suited to it. A robot needs something different: if it pushes the cup left instead of right, will the cup fall? That requires conditioning on possible actions, retaining contact and risk information, and checking predictions against outcomes. Text statistics alone cannot **guarantee** learning dynamics that usable, but that does not imply LLMs cannot reason. Give an autoregressive model real observations, action data and feedback, and it can learn control too: [RT-2](https://deepmind.google/blog/rt-2-new-model-translates-vision-and-language-into-action/) encodes robot actions as tokens and emits them. Conversely, JEPA embeddings cannot guarantee causal accuracy without appropriate action coverage.

**The third layer is system design: writing a plan is one thing; executing and correcting it is another.** Having one language model output actions directly and having it hand intent to state-prediction and control modules are two different designs. When asked to move a cup to the table edge without dropping it, a language module can interpret the goal, vision and history can identify slip and occlusion, a predictor can try possible actions, a cost or constraints module can reject unsafe outcomes, and a controller can execute a short chunk and observe again. Familiar cases need not trigger search; uncertain or out-of-distribution cases can use verification, fallback or a stop. This division of labor is not unique to JEPA either; [DreamerV3](https://www.nature.com/articles/s41586-025-08744-2) uses a different latent world model, trained with reconstruction, alongside policy and value networks.

### What do “109M beats 72B” and “42× fewer samples” establish?

[Balestriero and LeCun's paper, Section 2 and the vision-language experiments](https://arxiv.org/html/2610.39302v1) studies **whether representations align up to a rotation**, not general intelligence. The theorem is idealized: for example, positive pairs in different modalities relate the same world states, and a whitened JEPA satisfies a spectral-gap condition. It is not a guarantee for arbitrary real-world text-image pairs.

One comparison uses **109M** encoders and texts from the same corpus. Good views are multiple descriptions of the same scene. The JEPA reaches a WIT alignment score of **0.109** with **21.6 million samples**; the next-token baseline gets **0.111** with **900 million samples**. That is about **42×** by samples; since each JEPA sample reads three text passages, it is about **14×** by text tokens. The training recipes differ, and the paper did not score an earlier checkpoint of that next-token baseline. Comparisons with language models up to 72B are about that particular image-text alignment test, not 109M parameters achieving 72B-level coding, reasoning, or control.

**A better formulation: next-token prediction is a useful objective for generating content, but it does not guarantee a world state suited to closed-loop decisions.** To show that today's route is wrong, compare **an autoregressive action model, an action-conditioned JEPA controller, and a language planner paired with a world model** on the same unseen tasks, with the same sensory inputs and action-data budget. Measure success, retries, P99, training FLOPs, and energy per successful task. Public results justify the comparison, not a blanket winner.

## 4. What would change first?

**Robotics is the most plausible first beneficiary.** A fast local policy handles common actions, slower verification or planning takes over when confidence drops, and a language model interprets instructions and decomposes goals. The useful test is closed-loop control under new objects, cameras, lighting and recovery conditions, not simply replaying a demonstration.

**Long horizons and multiple valid futures remain difficult.** A robot can go left or right; their mean can be an infeasible action. A point forecast in latent space can also average away low-probability contact failures. [Short Hops, Long Plans](https://arxiv.org/abs/2612.11606v1) reproduces a *different* model, HamJEPA: on PushT, extending the goal distance from 25 to 50 and 75 steps cuts success from **92% to 31% and 17%**. A separate test with 200 paired episodes used offline waypoints plus short-range planning and raised the 75-step result from **15% to 63%**. This is not an INTACT experiment. It illustrates why good local prediction does not guarantee long-horizon control.

[WARP-JEPA](https://arxiv.org/html/2611.10806v1) freezes H-JEPA and trains a separate proposal network to replace online gradient search. Default proposer training takes **0.2–3.6 hours on one H200**. The simulator end-to-end episode speedup is **9.6–18.8×** on long-horizon settings; timing includes encoding and simulation but uses one H200, one seed and ten tasks per timed setting. On four-level Push-T, a 40-step high-level stride loses contact dynamics; **all planners scored at most 1.2%**. Cheaper search cannot restore information absent from the representation.

**For multimodality, the opportunity is alignment and decoding on demand.** [VL-JEPA](https://arxiv.org/abs/2512.10942v2) reports **50% fewer trainable parameters** in its specified matched-encoder/data comparison, and about **1/2.85** as many decode operations with selective decoding in the corresponding experiment, not a 2.85× system speedup. A separate [cross-modal alignment study](https://arxiv.org/abs/2610.39302) reports **42× sample efficiency** on its corpus and alignment metric. Its theorem depends on assumptions such as good views. Better alignment is not better general QA, coding or execution, and is not 42× fewer FLOPs. Right now there is no evidence of comparable quality that JEPA can replace general generative models such as GPT, Claude or Gemini.

## 5. Separate training, online planning, and hardware

**Foundation training.** [LeWorldModel v3](https://arxiv.org/abs/2603.19312v3) reports about **15M parameters** and single-GPU training in hours, a small-task reference rather than a general recipe. [V-JEPA 2](https://ai.meta.com/research/publications/v-jepa-2-self-supervised-video-models-enable-understanding-prediction-and-planning/) pretrains on **over one million hours** of web video, then fits its action model on **under 62 hours** of DROID robot video. The second number is not the foundation-training bill. [RoboJEPA](https://arxiv.org/html/2610.10515) freezes its visual encoder and scales predictors from **22M to 8B** across data from **12 robot embodiments**. It reports **2×10¹⁹ to 9.5×10²² FLOPs**, counting per-size compute per step times steps, not a universal 6ND estimate. At 256 GPUs, 1 PFLOP/s peak per GPU and 40% average effective utilization, the upper figure works out to about **10.7 days**. This is not the authors' measured fleet, wall-clock, or full visual-foundation cost.

For the same **8B** RoboJEPA predictor, [Appendix J.4](https://arxiv.org/html/2610.10515v1#A10.SS4) gives full-job compute per optimizer step of roughly **305 → 1,003 → 18,900 PFLOPs** across three recipes: short K=2 prediction at 240×320 (TP1); K=10 at mixed resolutions with a KV cache (TP2); and three views at 720×1280 (TP4). The last is about **62×** the first. This is a recipe comparison, not step latency, total stage cost, or the isolated effect of TP. The middle figure uses a cache-based estimate. Size alone would miss much of this workload change.

**Online planning.** Search work scales roughly with candidates per round × rounds × predicted horizon per candidate. Candidate scoring can batch; time steps may remain sequential. A direct policy amortizes some online work into training, with the option to verify difficult cases. If planning is a fraction p of the old path and improves by S while everything else stays fixed, overall speedup is **1 / (1 − p + p/S)**. At S=300, p=30% gives only **1.43×**; p=90% gives **9.71×**. This is neither a measurement nor a P99 estimate. Measure the complete path per request.

**Hardware and deployment.** For video pretraining, first measure disk reads, decode/augmentation, H2D, visual tokens and cross-GPU sync one by one. RoboJEPA groups GPUs by view count and resolution and adjusts batch size to balance step times. Doubling both spatial dimensions with fixed patches and frame count makes roughly **4×** as many tokens; only the dense global attention-score term grows by about **16×**, not necessarily total training FLOPs. On-device priorities include resident weights, peak activations, camera ingest, low-batch bandwidth, and power. **8B × 2 B ≈ 16 GB** counts BF16 predictor weights only, excluding the encoder and working memory. Multiply deployment cost by fleet size and replanning frequency: cheaper individual calls need not lower total demand.

## 6. What evidence should change hardware plans?

With the same vision backbone, data, action frequency and arrival load, run three arms: **full search / direct control / direct control + capped verification**. Stratify held-out objects, locations, embodiments, longer tasks and recovery. Freeze scoring and report stops and timeouts separately. Report three denominators:

1. **Effective GPU-hours, energy and real trajectories to matched success.** Separate pretraining, action post-training and failed reruns.
2. **Closed-loop camera-to-action P50/P95/P99.** Time image availability, encoding, planning and actuation scheduling separately; report slow-path fallback. Do not sum the marginal P99s.
3. **Joules and cost per task that meets both quality and deadline.** Include failures, replanning and retries in the cost numerator and keep the test population fixed. Tokens/s and TOPS do not replace this result.

**Run the on-device three-arm test now; do not shrink a training supernode on this evidence.** If direct control with bounded verification preserves success and P99 in new settings, the savings will be deployable. A later paper should specify whether its claim is about collapse, control, multimodal alignment or scalable training, then supply matching falsification tests and artifacts.
