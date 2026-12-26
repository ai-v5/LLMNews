---
title: "A JEPA can predict the next frame. Why can't it close the drawer?"
date: 2026-12-18T23:19:11+08:00
summary: "A²-JEPA, CALI, and Drift-JEPA each isolate one of three things that stall robot planning: action coverage, plan ranking, and rollout drift."
last_modified_at: "2026-12-22"
section: explainer
label: "World models"
tags: [JEPA, World Models, Robotics]
demo: false
permalink: /en/2026/12/18/jepa-action-grounding-world-models/
translated_on: "2026-12-22"
source_sha256: "5fdfc432ed0fa60f74801454a88a145ac553b4530c3b6b7a3f91d693b5e1912f"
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
---

The [December 15 piece](/LLMNews/en/2026/12/15/jepa-breakthrough-world-model-compute/) asked whether anyone had solved JEPA. This one asks something narrower. A robot is looking at an open drawer: does the model actually know how to close it, or has it only memorized what the next frame of a demonstration video usually looks like?

[A²-JEPA v1](https://arxiv.org/html/2612.28528v1), submitted December 17, offers a very clean set of controls. Keep the model, the number of training trajectories, and the online search procedure fixed; change only the collected actions and the training supervision. Average shifted-goal success across seven simulated manipulation tasks goes from **23.9% to 71.9%**. That is a success rate in simulation, and planning speed is unchanged. The point is more basic: if training has almost never shown the drawer being pushed back, no amount of extra search will teach the model what closing it does.

## 1. What does a JEPA actually predict?

JEPA is a family of training methods, not a fixed network. Take [I-JEPA](https://arxiv.org/html/2301.08243): one image goes down two paths. The encoder sees only some of the patches; a target encoder produces features for the masked regions. The predictor takes the visible features and the target positions and guesses the features of the hidden regions, rather than painting them back pixel by pixel. The target encoder's weights are an exponential moving average of the online encoder's, and the prediction loss does not backpropagate into the target branch. [V-JEPA 2](https://arxiv.org/html/2506.09985) moves prediction to video; its robotics variant trains a predictor on action data separately. Those are two distinct stages.

> When watching images or video, the model predicts what usually happens next. For control it also has to answer: what happens if I take a different action? Adding an action input does not mean the model can answer the second question.

![JEPA training and closed-loop control: encode two observations, predict action consequences, train an inverse-dynamics head, then score plans and observe again]({{ '/assets/en/jepa-action-loop.svg' | relative_url }})

[LeWorldModel §3](https://arxiv.org/html/2603.19312#S3) trains forward feature prediction jointly with SIGReg. It projects a batch of features onto many random directions and pushes each one-dimensional distribution toward a standard normal, which keeps the encoder from collapsing every frame to the same vector. The catch is that a feature cloud can have plenty of overall variance and still drop the directions that matter for manipulation, such as the gripper or a latch. The next section picks up from there.

Closed-loop control works like this. An observation is encoded into a state vector z. The predictor takes z and a proposed action and returns a prediction of the next state. Repeat this for every candidate action sequence, then score each by the distance between its predicted endpoint and the goal image embedding. CEM (the cross-entropy method) uses the top-scoring plans to update the sampling distribution for the next round. Only the first part of the plan is executed before the system replans from real camera frames. Three places can fail independently: the encoder can drop critical state, the predictor can get an action's effect wrong, or the scoring function can rank a bad plan above a good one.

## 2. Four controls: the bottleneck is data, not just the model

[A²-JEPA Tables 1–2](https://arxiv.org/html/2612.28528v1#S4) use seven Meta-World tasks: Push, Drawer, Pick-place, Plate-slide, Bin-pick, Window, and Door-lock, with 3,000 trajectories collected per task. Starting states are matched across conditions, and training settings and CEM are identical; each split is evaluated on 300 start–goal pairs, and the main experiment uses five training seeds. Shifted goals include moving only the hand without touching the object, and moving the object in the opposite direction from the demonstration. The table shows seven-task averages, not best single-task scores.

| Training condition | Demonstration-direction goals | Shifted goals |
|---|---:|---:|
| Random-action reference | 8.3% | 21.2% |
| Original expert demonstrations | 42.4% | 23.9% |
| Original expert demonstrations + inverse dynamics | 43.5% | 23.6% |
| Perturb expert actions and record executed actions | 60.6% | 45.4% |
| Perturbation + inverse dynamics (A²-JEPA) | **84.2%** | **71.9%** |

The method has two steps: first make different actions show up in similar states, then force the model to remember what those actions changed. Step one breaks the uniformity of expert actions at collection time. Step two adds an inverse-dynamics head, used only in training, that looks at the features of two real frames and infers the executed action block. The head has to be fed real features, not the predictor's generated next-frame features: the predictor has already seen the action and could simply pass the answer through. The head is dropped at deployment, so there is no extra online inverse-dynamics pass; the original CEM search stays as it was.

Two controls are more convincing than the top score. In [§5](https://arxiv.org/html/2612.28528v1#S5), the authors keep the exact perturbed observation trajectories and only swap the action labels back to what the expert intended to do. On Push and Drawer, the shifted-goal gain almost entirely disappears. On the same two tasks, 750 perturbed demonstrations beat 6,000 expert demonstrations. Equal episode counts do not mean equal collection cost, though: in simulation you can query the expert and recollect different actions at will, while an existing offline video dataset cannot supply this kind of evidence. The authors also saw gains from action perturbation in DreamerV3 and in a model that takes simulator state directly, so this is a general training-data coverage problem, not a JEPA-specific flaw.

The paper's math is intuitive too. Let X be the history before the action and a the executed action. If along some direction v the action barely varies given X, that is, vᵀE[Cov(a｜X)]v is close to zero, then the model can get the effect of actions along that direction wrong and the training loss will hardly penalize it. This is an identifiability result under a specific squared-error analysis; it does not call for injecting noise blindly into every joint. On real hardware, I would start with action perturbations within bounded ranges, log the executed values, and put independent safety limits in place.

## 3. Reading out position from features is not the same as picking the right action

[Li and Song's CALI study, v1](https://arxiv.org/html/2612.07779v1#S5) keeps PushT physics unchanged and only adds moving patterns to the background that never occlude the objects. A LeWM trained on clean scenes scores **92.0%** on clean evaluation and just **16.9%** under unseen distractors. In one distractor slice, a linear probe still reads out the control state with an R² of **0.84** (**0.86** when clean). But the Spearman correlation between the model's ranking of nearby candidates and their physical outcomes drops from **0.75** on clean observations to **0.23** under unseen distractors. The R² comes from one specific slice, while the 16.9% and the ranking statistics cover a broader set of distractor conditions, so there is no per-sample correspondence among the three numbers.

If object position can be read out, the information is in the vector. For CEM to pick the right action, the distance used for scoring also has to use that information correctly. Adding only a cross-view predictive-equivalence constraint gives **72.2%** under unseen distractors; also inferring the executed action from the difference between consecutive representations brings it to **90.2%**. Plain data augmentation alone already reaches **80.1%**, and **88.7%** with the same action-inference objective. So the full 72.2→90.2 jump should not be counted as gain over the strongest baseline. These distractors are also simulated, non-occluding patterns; collisions, occlusion, and real camera drift are a different matter. My suggestion is that evaluations look beyond feature decodability, give every model the same set of candidate actions, and report three things: physical rank correlation, whether the top-ranked plan actually succeeds, and closed-loop success after repeated replanning.

## 4. Thinking further ahead sometimes helps, but it is not always cheap

[Drift-JEPA v1](https://arxiv.org/html/2612.22331v1) targets a different error. During training, the predictor's inputs mostly come from encoded real frames; during online rollouts it has to keep consuming its own predictions as the next input. The authors extract the deviations from self-rollouts and train the predictor to repair the features most prone to drift; the modules added for training are discarded at deployment. Over three evaluation seeds, the authors report Door-Close going from **14.3±4.7%** to **55.7±4.2%** and Push-T from **70.1±2.8%** to **73.7±2.9%**, compared with JEPA-WM. The figure after ± is the across-seed standard deviation, not a confidence interval. All six tasks are simulated, and the benefit varies widely by scenario. This addresses drift that grows with rollout length, which is a separate problem from the one A²-JEPA targets: whether the data contains different actions at all.

[V-JEPA 2.1's physical-robot Table 6](https://arxiv.org/html/2603.14482#S3) gives a more concrete compute bill: a single A100, ten trials per skill per configuration. Under the same search configuration of 800 samples, ten iterations, and horizon one, cup grasping goes from **6/10** with V-JEPA 2 to **7/10** with V-JEPA 2.1, with a listed time of **3 seconds** for both. Switching V-JEPA 2.1 to 300 samples, 15 iterations, and horizon eight gives **8/10** grasps at a listed **14 seconds**, while pick-and-place stays at **8/10**. The headline 60→80% changes both the representation and the search configuration. At fixed search there is only one extra success, which cannot support a claim of a general 20-point gain. The listed seconds are also not a per-loop camera-to-action P99 latency.

There is also a route that does no online candidate sampling at all. [La-JEPA Table 16](https://arxiv.org/html/2611.08156#A3) jointly trains future features and actions in the pretrained V-JEPA 2.1 feature space, and generates only actions at inference. On the same consumer GPU, with batch size one and ten denoising steps, the authors report an optimized median per-call policy latency of **17.78 ms** for La-JEPA S versus **88.09 ms** for Fast-WAM. The two differ in camera inputs, language encoders, and precision, so this compares whole policy systems; the 5× gap cannot be attributed to the JEPA objective alone. It still needs multiple denoising steps, and the timing excludes transport and execution on a real robot.

## 5. Takeaways for systems and compute planning

- **Buy data coverage before you buy search compute.** Run three separate tests under matched states and budgets: give the model different actions and check whether the predicted outcomes differ; keep the action fixed and change the background to check stability; feed the model's own predictions back in a loop and watch how error grows with horizon. Do not let one aggregate loss blur these three failure modes together.
- **Budget latency as candidates × optimization rounds × prediction horizon.** In the two physical-robot configurations above, that product rises from 8,000 to 36,000, a nominal count of candidate-step evaluations, about **4.5×**. It does not correspond to 36,000 GPU kernel launches, nor does it convert to a universal FLOP count: candidates can be batched, steps along a single rollout may have to run sequentially, and caching and implementation both affect latency. On the training side, likewise, do not equate "no pixel reconstruction" with less training compute: dual-path encoding, video decoding, feature sequences, and trajectory collection all cost something. The action-conditioned features in [V-JEPA 2 §3](https://arxiv.org/html/2506.09985#S3) have 16×16×1408 values per frame, about 0.69 MiB per frame stored raw in BF16, before counting actions, temporary tensors, and copies. Whether to cache depends on whether the encoder is frozen and on the augmentation scheme.
- **For deployment, compare three routes first: full search, direct action output, and direct action output plus a small verification budget.** Fix the observation, goal, robot, success criterion, and worst-case latency, then run paired evaluations on new goals, occlusion, contact, and recovery after failure. Measure successful tasks within the latency budget per device-hour and joules per successful task, counting failed attempts and fallbacks, rather than ranking by latents generated per second. One combination worth trying: trigger a small search only when confidence is low, and on timeout switch to a pre-validated safe stop or fallback policy. This is my deployment recommendation; none of the papers has validated it yet.

**My take:** The most promising bet on JEPA is giving a multimodal system a module that can trial-run the consequences of actions, not replacing language models. The language module proposes "close the drawer" and resolves ambiguity in the instruction; the control module has to prove it knows what pulling, pushing, and doing nothing will each lead to. The most likely near-term compute shift is budget moving between video encoding and candidate scoring on the control side. The small-scale physical-robot and simulation evidence so far is not enough to justify scaling down general-purpose pretraining clusters or supernode specs.
