---
title: "A JEPA can predict the next frame. Can it close the drawer?"
date: 2026-12-18T23:19:11+08:00
summary: "A²-JEPA, CALI, and Drift-JEPA separate three bottlenecks in robot planning: action coverage, plan ranking, and rollout drift."
section: explainer
label: "World models"
tags: [JEPA, World Models, Robotics]
demo: false
permalink: /en/2026/12/18/jepa-action-grounding-world-models/v1/
translated_on: "2026-12-18"
source_sha256: 51c00ede6b5367872732e1aace95a2efb286d22de7a824b994f0caf46f8a8aa1
sources:
  - title: "I-JEPA"
    url: "https://arxiv.org/html/2301.08243"
  - title: "V-JEPA 2"
    url: "https://arxiv.org/html/2506.09985"
  - title: "LeWorldModel"
    url: "https://arxiv.org/html/2603.19312"
  - title: "A²-JEPA v1"
    url: "https://arxiv.org/html/2612.28528v1"
  - title: "CALI v1"
    url: "https://arxiv.org/html/2612.07779v1"
  - title: "Drift-JEPA v1"
    url: "https://arxiv.org/html/2612.22331v1"
  - title: "V-JEPA 2.1 v3"
    url: "https://arxiv.org/html/2603.14482"
  - title: "La-JEPA"
    url: "https://arxiv.org/html/2611.08156"
layout: post
lang: en
version_of: /en/2026/12/18/jepa-action-grounding-world-models/
alternate: /2026/12/18/jepa-action-grounding-world-models/v1/
---

Public evidence checked December 18, 2026 (Beijing time). Results below are reported by the respective authors unless otherwise indicated.

The [December 15 article](/LLMNews/en/2026/12/15/jepa-breakthrough-world-model-compute/) asked whether anyone had solved JEPA. This follow-up asks something more concrete: **Looking at an open drawer, does the model know how to close it, or only what the next frame in a demonstration usually looks like?**

[A²-JEPA v1](https://arxiv.org/html/2612.28528v1), submitted December 17, offers a useful controlled comparison. With the same model, the same number of training trajectories, and the same online search procedure, changing the collected actions and training supervision increased shifted-goal success from **23.9% to 71.9%** on average across seven simulated manipulation tasks. This is neither a physical-robot result nor a planning speedup. It shows why searching more cannot teach a model what closing a drawer does if training has given it almost no evidence of the drawer being moved back.

## 1. What does a JEPA actually predict?

JEPA is a family of training methods, not a fixed neural network. In [I-JEPA](https://arxiv.org/html/2301.08243), one branch encodes visible patches and a target encoder produces features for the masked regions. Given the visible features and target positions, the predictor guesses those features rather than recreating every pixel. The target encoder tracks the online encoder through an exponential moving average instead of receiving gradients directly from the prediction loss. [V-JEPA 2](https://arxiv.org/html/2506.09985) takes prediction to video; its robotics variant trains a predictor on action data in a separate stage.

> In a video, the question is what usually happens next. In control, the question is what would change if I did something else. An extra action input does not guarantee that the model can answer the second question.

![JEPA training and closed-loop control: encode two observations, predict action consequences, train an inverse-dynamics head, then score plans and observe again]({{ '/assets/en/jepa-action-loop.svg' | relative_url }})

[LeWorldModel §3](https://arxiv.org/html/2603.19312#S3) jointly trains with forward feature prediction and SIGReg. It projects a batch of features along many random directions and encourages the one-dimensional distributions to resemble a standard normal, discouraging the encoder from mapping every frame to the same vector. A feature cloud can still have plenty of variance while discarding gripper or latch information. That distinction motivates the next section.

In closed-loop control, an encoder maps the observation to a latent state z. A predictor takes that state and a proposed action to estimate the next state. It rolls out each candidate action sequence, scoring the predicted endpoint by its distance to the goal embedding. The cross-entropy method (CEM) updates the next round’s sampling distribution using its best candidates. The system executes the first part of a plan and replans after observing the real scene. **Three components can fail independently: the encoder can discard critical state, the predictor can get action effects wrong, and the scoring function can prefer a bad plan to a good one.**

## 2. Four controls expose a data bottleneck

[A²-JEPA Tables 1–2](https://arxiv.org/html/2612.28528v1#S4) cover Push, Drawer, Pick-place, Plate-slide, Bin-pick, Window, and Door-lock in Meta-World. The study used 3,000 trajectories per task, matched starting states, the same training settings and CEM planner, 300 start–goal pairs per split, and five training seeds for the main experiment. Shifted goals included moving only the end effector and moving an object in the opposite direction from its demonstration. The table shows seven-task averages, not best individual scores.

| Training condition | Base goals | Shifted goals |
|---|---:|---:|
| Random-action reference | 8.3% | 21.2% |
| Original expert demonstrations | 42.4% | 23.9% |
| Original expert demonstrations + inverse dynamics | 43.5% | 23.6% |
| Perturb expert actions and record executed actions | 60.6% | 45.4% |
| Perturbation + inverse dynamics (A²-JEPA) | **84.2%** | **71.9%** |

**Collect different actions from comparable states, then train the representation to retain what those actions changed.** The first intervention diversifies the actions executed during collection. The second trains an inverse-dynamics head to infer the executed action block from two encoded real observations. Feeding it the predictor’s estimated next embedding could let the predictor pass through the answer, since it has already seen the action. The auxiliary head is removed at test time, so it adds no online inverse-dynamics pass. The original CEM search remains.

The controls matter more than the top score. In [§5](https://arxiv.org/html/2612.28528v1#S5), preserving the exact perturbed observation trajectories while replacing the executed labels with the expert’s intended actions removes almost all of the shifted-goal gain on Push and Drawer. On the same two tasks, 750 perturbed demonstrations outperformed 6,000 expert demonstrations. An equal episode count does not mean equal collection cost, and being able to query an expert and recollect actions in simulation does not make this evidence available in a fixed offline video dataset. Action perturbation also helped DreamerV3 and a model that received simulator state directly: this coverage problem is not unique to JEPA.

The mathematical result gives a useful intuition. If X is the pre-action history and a is the executed action, a direction v with near-zero vᵀE[Cov(a｜X)]v barely varies conditional on the history. An incorrect response in that direction therefore incurs little training penalty in the paper’s squared-loss analysis. That is an identifiability result under specific conditions, not a recommendation to inject unrestricted noise into every joint. On hardware, start with bounded actions, logged executed controls, and independent safety limits.

## 3. A representation can reveal position and still pick the wrong action

In [Li and Song’s CALI study, v1](https://arxiv.org/html/2612.07779v1#S5), moving background patterns that did not occlude the objects left PushT physics unchanged. A clean-trained LeWM scored **92.0%** on clean evaluation and **16.9%** under held-out distractors. In one distractor slice, a linear probe still read out the control state with **0.84** R² versus **0.86** on clean frames; the Spearman correlation with physical rankings for nearby candidates fell from **0.75** on clean observations to **0.23** with held-out distractors. Probe, ranking and success numbers cover different sets of conditions, so they are not a per-trial relationship.

Decodability tells us the information is in the vectors. CEM needs the distance used for scoring to use that information correctly. Cross-view predictive equivalence alone obtained **72.2%** under held-out distractors; adding an inverse-dynamics objective based on the change in latent state raised that to **90.2%**. Simple augmentation already obtained **80.1%**, rising to **88.7%** with the same inverse-dynamics objective. Do not present the whole 72.2→90.2 difference as a gain over the strongest alternative. These are simulated, non-occluding distractors, not collisions, occlusion, or real camera drift. A useful evaluation gives each model the same candidate plans and measures physical rank correlation, whether its top choice actually works, and closed-loop success after replanning.

## 4. Looking further ahead can help, but it can cost more

[Drift-JEPA v1](https://arxiv.org/html/2612.22331v1) tackles a different failure: training inputs mostly come from real observations, whereas online rollouts repeatedly consume the predictor’s own outputs. The authors extract drift from self-rollouts and train the predictor to recover vulnerable features. The extra training components are discarded at deployment. Across three evaluation seeds, the authors reported **14.3±4.7% → 55.7±4.2%** on Door-Close and **70.1±2.8% → 73.7±2.9%** on Push-T, compared with JEPA-WM. The spreads are across-seed standard deviations, not confidence intervals. All six tasks were simulated and improvements vary by scenario. This is about staying on track over a rollout, not about whether the data showed different actions in the first place.

[V-JEPA 2.1 Table 6](https://arxiv.org/html/2603.14482#S3) makes the compute trade-off concrete: one A100, ten trials per skill per configuration. Cup-grasp success went from **6/10** with V-JEPA 2 to **7/10** with 2.1 at 800 samples, ten iterations, horizon one, and **3 seconds** in each row. With 300 samples, 15 iterations, and horizon eight, V-JEPA 2.1 obtained **8/10** grasps at a reported **14 seconds**, while pick-and-place stayed at **8/10**. The 60→80% comparison changes both representation and search. At matched search, there was one additional success; this does not establish a general 20-point gain. The reported seconds are not a per-loop camera-to-action P99.

There is also an alternative to sampling candidate plans at runtime. [La-JEPA Table 16](https://arxiv.org/html/2611.08156#A3) jointly trains future-feature and action prediction in the pretrained V-JEPA 2.1 feature space but generates only actions at inference. On the same consumer GPU, batch one and ten denoising steps, the authors report optimized median policy-call times of **17.78 ms** for La-JEPA S and **88.09 ms** for Fast-WAM. Their camera inputs, language encoders, and precision differ: this is a system comparison, not a 5× effect isolated to the JEPA objective. It still performs multiple denoising steps and the timing excludes physical transport and execution.

## 5. Implications for systems and compute

- **Buy action coverage before buying a bigger search.** Run three controlled tests with matched states and budgets: vary the action and check the predicted consequence; hold the action constant and vary the background; feed the predictor its own forecasts and measure error by horizon. One aggregate loss cannot tell these failures apart.
- **Budget candidates × optimization rounds × prediction horizon.** In the two physical-robot search configurations above, this product increases from 8,000 to 36,000 candidate-steps, about **4.5×**. That is not 36,000 GPU kernel launches or a universal FLOP conversion. Candidates can be batched, steps along a rollout may be sequential, and caches and implementation affect latency. Training without reconstructing pixels still involves dual-path encoding, video decoding, feature sequences, and data collection. The action-conditioned features in [V-JEPA 2 §3](https://arxiv.org/html/2506.09985#S3) contain 16×16×1408 values per frame, about 0.69 MiB in raw BF16 before actions, temporaries, and copies. Whether to cache depends on encoder freezing and augmentation.
- **Compare full search, direct actions, and direct actions with a small verification budget.** Match observation, goal, robot, success criteria, and worst-case latency. Use paired tests on new goals, occlusions, contact, and failure recovery. Measure successful tasks within the deadline per device-hour and joules per successful task, counting failed attempts and fallbacks. One design worth testing is to spend a small search budget only at low confidence and use an independently validated safe stop or fallback on timeout. This is a deployment proposal, not a validated result from these papers.

**My take:** The reason to invest in JEPA is to give a multimodal system a component that can try out the consequences of possible actions, not to replace language models. A language component can propose closing the drawer and resolve instruction ambiguity. A controller still has to show it knows what pulling, pushing, and doing nothing will each accomplish. The plausible near-term hardware impact is a shift in the relative cost of video encoding and scoring candidate actions. Small physical-robot and simulation studies are not a basis for downsizing general-purpose pretraining clusters or scale-up domains.
