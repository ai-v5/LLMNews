---
title: "Has JEPA really been solved? World-model progress and the compute bill"
date: 2026-12-15T08:07:00+08:00
summary: "We check the new claim, unpack SADL and INTACT, then work out where JEPA could change the resource bill in training, online planning and on-device deployment."
section: explainer
label: "World models"
tags: [JEPA, Robotics, Compute]
demo: false
last_modified_at: "2026-12-22"
permalink: /en/2026/12/15/jepa-breakthrough-world-model-compute/
translated_on: "2026-12-22"
source_sha256: "a10e5e197d1696701db6c2247c3a607e4ea76f2907b841d1ac8f9a6875637b05"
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
---

Sources were checked at **08:07 Beijing time (UTC+8) on December 15, 2026**. Below, author experiments, conclusions drawn from papers, and our own worked examples are kept apart; social-media posts are treated as claims.

**The most interesting JEPA progress this round is replacing much of a robot's pre-action search with one or a few forward passes.** In INTACT's public comparison, the direct action head cuts planner latency from **1,480 ms to 3.9–4.8 ms**. That figure covers the planner stage on a specific benchmark: the whole robot does not get 300× faster, and pretraining a large model does not suddenly need 300× fewer GPUs.

## 1. The news is a claim; there is no new paper yet

On December 13, Zhejiang University PhD student Junhan Sun posted on X that he had solved JEPA and would open-source the work. The [public mirror of the post](https://teapawt.org/DavidSunok47/status/2132123317746499813) lets you check the wording; the algorithm has to be judged from papers and code. His [homepage](https://davidsunok.github.io/), the lab's public code and arXiv show **SADL from November 16**, and **INTACT, first posted July 28 and updated to v2 on December 3**, along with their code. At the time of checking, there was no new paper, set of weights or reproducible experiment clearly tied to the new claim. Third-party discussion, social engagement and community reproduction repos are not an official author release.

"Solving JEPA" can mean at least four things: **training without collapse; states that keep action-relevant information; reliably finishing long tasks in new environments; and useful states shared across modalities**. Each layer needs its own proof. The strongest current evidence covers the first two, on specified tasks.

## 2. What is the algorithm actually predicting?

Take a robot arm pushing a cup. A generative video model tries to draw the next frame after the push. An action-conditioned JEPA compresses the current image into a state vector and predicts "how does that state vector change if I take this action?" A good state keeps the cup's position, contact and occlusion; the tablecloth texture can go. If it also drops the handle orientation or whether the gripper is slipping, a small prediction error is worthless.

During training, the target encoder extracts the state from the future frame that was actually observed, while the predictor only sees what will also be available at deployment. The original [I-JEPA](https://arxiv.org/abs/2301.08243) predicts **features of masked regions of the same image**; the target is not necessarily the next time step, and there is no action input. Only the action-conditioned variants additionally learn "what was done, and how the world changed." JEPA defines a prediction target and a way of organizing the model. It works with ViTs, Transformers, or autoregressive multi-step latent rollouts, and a product that must output text or video can still bolt on a decoder.

![JEPA's prediction and target training branches, search and direct control at deployment, and the sensor feedback loop]({{ '/assets/en/diagrams/jepa-breakthrough-world-model-compute.svg' | relative_url }})

### SADL: why watching only the projector misses collapse

If the encoder maps every input to the same vector, the predictor can hit the target easily, and the system has learned nothing. The sneakier case is an encoder whose output is dominated by a component shared by all inputs. The projector's normalization filters that component out, so post-projection statistics still look healthy. SADL separates the sample variation the target space needs from the variation the encoder actually supplies, and when supply falls short it constrains the encoder directly, with no extra trainable network. It is a different thing from [LeJEPA's SIGReg](https://arxiv.org/abs/2511.08544): SIGReg constrains the embedding distribution, while SADL asks whether that constraint's signal actually flows back to the layer that needs it.

In the ten-seed LeWM audit reported in [SADL v1](https://arxiv.org/html/2611.21596v1), the specified Flash + SIGReg control collapsed in **5/10** seeds; with SADL added, **0/10**. In the corresponding settings, the authors report effective rank at **3.4–6.4×** baseline after one epoch and latent prediction error down to **1/20–1/303** of baseline. These are training metrics for chosen recipes, a different kind of quantity from task success or throughput. The appendix has a more sobering data point: on CIFAR-10, reaching **80%** of the baseline's final accuracy took about **17%** fewer updates, yet in the five-seed comparison it did not reach the baseline's final accuracy any sooner. That is closer to the raw evidence than "training is faster across the board."

### INTACT: learning action search into the model, with occasional misses

A single action-labeled trajectory supplies two training signals: the short-term change that already happened gives inverse-dynamics supervision, and the future goal frame gives the kind of condition available at deployment. Both train the same action operator, which maps the current state and intent straight to an action chunk. At deployment you can use that output as is, or run a small amount of verification around it. After each chunk the robot looks again and replans, so no single prediction runs all the way to the end. The price is that training needs **trajectories with recorded actions**; unlabeled internet video alone is not enough.

[INTACT v2's ablation tables and appendices](https://arxiv.org/html/2607.26056v2) compare checkpoints from the same family, task-specific and trained for one epoch. Success is a four-task macro average; latency comes from a separate planner measurement, so the two columns come from different measurements.

| Planner | Candidate slots per plan | Planner latency | Four-task macro success |
| --- | ---: | ---: | ---: |
| Pure CEM search | 9,000 | 1,650 ms | 80.86% |
| Actor-assisted CEM | 9,000 | 1,480 ms | 94.61% |
| Direct action | 0 | 3.9–4.8 ms | 95.61% |
| Guarded A local verification | 384 | 203 ms | 96.58% |

Using actor-assisted CEM as the baseline, Direct improves planner latency by about **308–379×**. Guarded A cuts candidate slots to **1/23.4**, yet latency improves only about **7.3×**. Between candidate count and latency sit the forward-pass sequence, fixed overhead, parallel utilization and the verification itself. "One epoch" means one epoch on top of an existing backbone: it is not learning the world from scratch in one pass, and it does not translate into a training-FLOP ratio.

**Watch the evaluation denominator.** Under the older official protocol, **38.38%** of valid Cube samples already met the success threshold at the start, and a random controller scored **49.00%**. The authors switched to a corrected CLEAR-LeWM Moderate protocol that drops those starts and changes sampling: random control falls to **15.67%**, while task-specific Direct still scores **100%**. That table did not run Direct at the Strict level, so strict pose and hold-time performance remain an open question. A shared four-task encoder separately scored **91.22%** with Direct, and adding Guarded A actually lowered it to **90.53%**: verification can hurt, and the shared model has to be judged on those two numbers, not on the task-specific 95.61%. The real-robot bell task reports only **24/40**, trained on **16,000 simulated episodes** with no real-robot fine-tuning; the **15–16 ms** on an RTX 5060 is still planner-side time. Getting to real hardware is a good sign, but coverage is still narrow.

<h2 id="llm-architecture-debate">3. "The LLM architecture is wrong": which layer is that about?</h2>

Junhan Sun's exact words were **"LLMs really are the wrong path"**, in a [follow-up reply](https://x.com/DavidSunok47/status/2132133109256913271) at **23:18 Beijing time on December 13**. He was not saying that Transformers had been proved wrong. It is his personal judgment on a research direction, and the post names no comparison task, compute budget or replacement model. The earlier [LeCun 2022 position paper](https://openreview.net/forum?id=BZ5a1r-kVsf) is about how an autonomous intelligent system should be organized: perception, memory, predicting consequences, evaluating cost and acting can be handled by different modules. It is a research proposal, with no experiment overturning LLMs.

![Three different layers: Transformer backbone, predictive training objective, and closed-loop control]({{ '/assets/en/diagrams/jepa-llm-architecture-layers.svg' | relative_url }})

**The first layer is the backbone, and it has nothing to do with attention as such.** A Transformer is a compute structure for processing sequences and exchanging information; JEPA is about what to predict and where the target comes from. I-JEPA itself uses a ViT, so "a JEPA built on a Transformer" is perfectly sound. Likewise, autoregression just means predicting in order: a JEPA world model can feed the previous step's **latent state** back into the next step again and again without ever generating text.

**The second layer is the training objective: continuing text is not the same as anticipating an intervention.** Language pretraining mainly fits "given the preceding text, how likely is the next token?" Writing code or natural language means emitting the right symbols one by one, and this objective suits that well. A robot cares about something else: "if I push left or right right now, which one knocks the cup off?" That requires conditioning on different candidate actions, keeping contact and risk information, and checking against what is actually observed after the intervention. Text statistics alone cannot **guarantee** learning dynamics that usable, but that does not imply LLMs cannot reason. Give an autoregressive model real observations, action data and feedback, and it can learn control too: [RT-2](https://deepmind.google/blog/rt-2-new-model-translates-vision-and-language-into-action/) encodes robot actions as tokens and emits them. Conversely, without enough action coverage, JEPA embeddings do not deliver causal correctness on their own.

**The third layer is system design: writing a plan is one thing; executing and correcting it is another.** Having one language model output actions directly and having it hand intent to state-prediction and control modules are two different designs. Say the user asks, "move the cup to the edge of the table, but don't let it fall": the language module understands the goal, vision and state history judge sliding and occlusion, the predictor rolls out a few candidate actions, a constraint or cost module rules out risky ones, and the controller executes a short chunk and observes again. Not every step needs search: familiar tasks go straight to an action, and low-confidence or out-of-distribution cases take the slow path for verification, fallback or a stop. This division of labor is not unique to JEPA either; [DreamerV3](https://www.nature.com/articles/s41586-025-08744-2) uses a different latent world model, trained with reconstruction, alongside policy and value networks.

### What does "109M beats 72B with 42× fewer samples" actually prove?

[Section 2 and the vision-language experiments in Balestriero and LeCun's paper](https://arxiv.org/html/2610.39302v1) compare **whether representations can be aligned by a single rotation**. That measures representations, not the intelligence of a full model. The theorem addresses an idealized problem, for example positive pairs from different modalities tied to the same world state, with a whitened JEPA that satisfies a spectral-gap condition; it does not carry over to arbitrary real-world image-text pairs.

In one comparison, both sides use **109M** encoders and the same corpus source, where "good views" are multiple descriptions of the same scene. The JEPA reaches a WIT alignment score of **0.109** with **21.6 million samples**; the next-token baseline gets **0.111** with **900 million samples**. That is about **42×** by samples; since each JEPA sample reads three text passages, it is about **14×** by text tokens. The two training recipes differ, and the paper did not evaluate earlier baseline checkpoints. As for the comparison against language models up to 72B, what the 109M model wins is this paper's specific image-text alignment test; it does not gain 72B-level general reasoning, coding or control.

**I would phrase the claim more precisely: next-token language training is a good objective for generating content, but it cannot guarantee learning world states suited to closed-loop decisions.** To actually argue that "the current path is wrong," you would at minimum put **an autoregressive action model, an action-conditioned JEPA controller, and a language planner + world model** through the same set of unseen tasks, with the same sensory inputs and the same action-data budget, and compare success rate, retries, P99, training FLOPs and energy per successful task. Public results justify running that comparison; declaring an overall winner is a long way off.

## 4. If this line of work keeps paying off, what changes first?

**The division of labor inside robot systems is the most likely first change.** A fast policy handles common actions locally, slower verification or planning kicks in when the model is unsure, and a language model interprets instructions and breaks down tasks. The key is that the policy still closes the loop with new objects, new cameras, new lighting and failure recovery, rather than just replaying a single demonstration.

**Long horizons and multiple solutions are the hardest gaps.** The same goal may require going around on the left or on the right, and averaging the two actions may not be executable. A point prediction in latent space can also average away contact risks that are unlikely but severe. [Short Hops, Long Plans](https://arxiv.org/abs/2612.11606v1) reproduced this on another model, HamJEPA: stretching the PushT goal distance from 25 to 50 and 75 steps took success from **92%→31%→17%**. A separate test with 200 paired episodes used offline waypoints plus short-range planning and raised the 75-step result from **15% to 63%**. It did not test INTACT, but the lesson carries over: getting single-step prediction right does not automatically make long-horizon planning better.

[WARP-JEPA](https://arxiv.org/html/2611.10806v1) freezes H-JEPA and trains a separate proposal network to replace online gradient search. The default proposal network trains in **0.2–3.6 hours** on a single H200; in long-horizon simulation settings, whole episodes (including encoding and simulation) run **9.6–18.8×** faster, timed on one H200, one seed and 10 tasks per setting. On four-level Push-T, however, one high-level step spans 40 steps and skips right over the contact changes, and **every planner's success rate stays at or below 1.2%**. No matter how cheap search gets, it cannot recover information the representation has already thrown away.

**For multimodality, the opportunity is alignment and on-demand output.** In a specific comparison with the same vision encoder and training data, [VL-JEPA](https://arxiv.org/abs/2512.10942v2) uses **50%** fewer trainable parameters; in the corresponding experiment, selective decoding cuts the number of decode calls to about **1/2.85**. What it saves is decode calls; end-to-end speedup is a separate question. Another [cross-modal alignment study](https://arxiv.org/abs/2610.39302) reports **42× sample efficiency** on a specified corpus and a single alignment metric, with theory resting on assumptions such as "good views." Strong alignment is a different thing from strong general QA, long code or execution, and it does not convert into 42× fewer FLOPs. Right now there is no evidence of comparable quality that JEPA can replace general generative models such as GPT, Claude or Gemini.

## 5. The compute bill: count training, online planning and devices separately

**Training the foundation.** [LeWorldModel v3](https://arxiv.org/abs/2603.19312v3) has about **15M** parameters, and the authors report training it in a few hours on one GPU; treat it as a lower-bound reference for limited tasks, not a general configuration. [V-JEPA 2](https://ai.meta.com/research/publications/v-jepa-2-self-supervised-video-models-enable-understanding-prediction-and-planning/) first ingests **over 1 million hours** of internet video, then post-trains its action model on **under 62 hours** of DROID robot video. The post-training data volume is not the pretraining bill. [RoboJEPA](https://arxiv.org/html/2610.10515) freezes its visual encoder and scales the predictor from **22M** to **8B** on data spanning **12 robot embodiments**; the paper reports **2×10¹⁹ to 9.5×10²² FLOPs** as per-size "compute per step × steps," not a uniform 6ND back-calculation. At 256 GPUs, 1 PFLOP/s peak per GPU and 40% average effective utilization, the upper figure works out to about **10.7 days**. That is purely a unit conversion: how many GPUs the authors actually used, how long it took and what the full visual foundation cost are not in this number.

For the same **8B** RoboJEPA predictor, [Appendix J.4](https://arxiv.org/html/2610.10515v1#A10.SS4) gives full-job compute per optimizer step of roughly **305 → 1,003 → 18,900 PFLOPs** across three recipes: short K=2 prediction at 240×320 (TP1); K=10 at mixed resolutions with a KV cache (TP2); and three views at 720×1280 (TP4). The last is about **62×** the first. This is the difference in **per-step compute** caused by recipe changes; step time, stage totals and the isolated cost of TP have to be worked out separately, and the middle figure is estimated from a cache measurement factor. Budget on parameter count alone and you miss a change of this magnitude.

**Online planning.** Search's forward-pass workload is roughly "candidates per round × iterations × prediction horizon per candidate"; candidates can be batched, but prediction time steps may not parallelize. A direct action head moves that dynamic cost into offline learning, and hard cases can still keep a capped verification budget. Let p be planning's share of the old pipeline; if planning speeds up by S and everything else stays the same, the whole pipeline speeds up by about **1 / (1 − p + p/S)**. Even with S=300, p=30% gives only about **1.43×**, and only p=90% reaches about **9.71×**. This is a paper calculation and yields no P99; P99 has to be measured per request over the full path.

**Hardware and deployment.** For video pretraining, first measure disk reads, decode/augmentation, H2D, visual tokens and cross-GPU sync one by one. RoboJEPA groups GPUs by view count and resolution and tunes each group's batch to balance step time, an engineering technique you can borrow directly. Double both spatial dimensions with patch size and frame count unchanged, and the token count becomes about **4×**; only the dense global attention score matrix grows to about **16×**, and total training FLOPs grow by less than that. On devices, look first at resident weights, peak activations, the camera pipeline, memory access at low batch and power. For example, **8B × 2 B ≈ 16 GB** is just the BF16 predictor weights; the encoder, temporary tensors and planning workspace are not included, so whole-system memory has to be measured. Inference scale must also be multiplied by device count and replanning frequency: however cheap a single call is, total demand may not fall.

## 6. What evidence should change hardware plans?

With the same vision backbone, data, action frequency and arrival load, run three arms: **full search / direct control / direct control + capped verification**. Stratify the task set by unseen objects, unseen scenes, unseen embodiments, long horizons and failure recovery; freeze the scoring rules, and report emergency stops and timeouts separately. Report three denominators:

1. **Effective GPU-hours, total energy and real trajectories needed to reach the same success rate.** Account for pretraining, action post-training and reruns separately.
2. **Closed-loop camera-to-action P50/P95/P99.** Time image capture to usable frame, encoding, planning and actuation scheduling separately, and record how many requests fall back to the slow path; per-stage P99s cannot simply be added.
3. **Joules and cost per task that meets both the quality bar and the deadline.** Failures, replanning and retries all go into the numerator; compare on the same test denominator, not just token/s or TOPS.

**Bottom line: the on-device three-arm comparison is worth doing now; shrinking training supernodes is not.** If direct control + a small verification budget holds success rate and P99 in new environments, the savings are deployment resources you can actually bank. When the next paper arrives, first ask it to state whether it solves collapse, control, multimodal alignment or scalable training, and to provide counterexamples and reproduction experiments that match the claim, before anyone talks about "fully solved."
