---
title: Which Older Flagship Is Qwen4-35B-A3B Closest To? Claude, GPT and DeepSeek Compared
date: '2026-12-12T18:03:56+08:00'
summary: Locating Qwen4-35B-A3B against past flagships across MMLU-Pro, Epoch, and AA, plus a 2027 capability outlook for 100B–200B checkpoints.
last_modified_at: "2026-12-22"
section: explainer
label: Model evaluations
tags:
- Qwen4
- MMLU-Pro
- Claude
- GPT
- DeepSeek
demo: false
sources:
- title: Qwen4 official model card
  url: https://huggingface.co/Qwen/Qwen4-35B-A3B
- title: MMLU-Pro dataset and original evaluation
  url: https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro
- title: 'Qwen4 BF16 High: preregistered tests and scores'
  url: https://github.com/CarlKho-Minerva/qwen4-short-thinking/blob/acf4c856957b178c7a0eee64e71729c993f4a59a/PREREG.md
- title: 'TernaryNet: original checkpoint control'
  url: https://huggingface.co/TernaryNet/T-Qwen4-35B-A3B-GGUF
- title: 'AA: historical MMLU-Pro scores'
  url: https://artificialanalysis.ai/evaluations/mmlu-pro
- title: 'AA: historical Progress Index v1'
  url: https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index
- title: 'AA: Progress Index methodology'
  url: https://artificialanalysis.ai/methodology/progress-index/
- title: 'AA: Qwen4 model results'
  url: https://artificialanalysis.ai/models/qwen4-35b-a3b
- title: 'Epoch AI: independent Qwen4 results'
  url: https://epoch.ai/models/qwen4-35b-a3b
- title: Epoch Capabilities Index
  url: https://epoch.ai/eci
- title: Original DeepSeek R1 evaluation
  url: https://github.com/deepseek-ai/DeepSeek-R1#deepseek-r1-evaluation
- title: 'NIST/CAISI: historical DeepSeek evaluation'
  url: https://www.nist.gov/system/files/documents/2025/09/30/CAISI_Evaluation_of_DeepSeek_AI_Models.pdf
- title: "Flash-Next official parameter counts"
  url: https://huggingface.co/Qwen/Qwen3.8-Flash-Next
- title: "AA: Flash-Next results on the same version"
  url: https://artificialanalysis.ai/models/qwen3-8-flash-next
- title: "AA: Qwen4 Max"
  url: https://artificialanalysis.ai/models/qwen4-max
- title: "AA: Kimi K3.1 Pro"
  url: https://artificialanalysis.ai/models/kimi-k3-1-pro
- title: "AA: Terra and Sonnet comparison"
  url: https://artificialanalysis.ai/models/comparisons/claude-sonnet-5-5-vs-gpt-6-1-terra
- title: "AA: December 2026 frontier comparison"
  url: https://artificialanalysis.ai/models/comparisons/gpt-6-3-astra-vs-claude-fable-5-2
- title: "Snell et al.: scaling test-time compute"
  url: https://arxiv.org/abs/2408.03314
permalink: /en/2026/12/12/qwen4-35b-a3b-historical-capability/
translated_on: "2026-12-22"
source_sha256: "6a34c782cd29653af5d886445781f510d2fed8840818b7b60ae4c64f07b12fc9"
---

If you have a single workstation and want to know which older flagship late-2026’s open-weight Qwen4-35B-A3B can roughly stand in for, I would pull three baselines first: **Claude Opus 4.5, GPT-5.2 High, and DeepSeek V4 Flash 0731 Max**. Switch to the broader Artificial Analysis (AA) cross-year composite scale, and the nearest neighbors move to Opus 4.7 Max, GPT-5.4 Xhigh, and DeepSeek V4 Flash 0731 Max. Both rankings point to the same DeepSeek release, making it the best candidate to run head-to-head first.

Looking a year ahead, [Section 5 sets the planning anchor for 100B–200B checkpoints](#one-year-outlook): base your target on today’s Qwen4 Max rather than Fable 5.2 or Astra 6.3 Max.

| Comparison axis | Claude Opus | OpenAI GPT / o | DeepSeek |
|---|---|---|---|
| MMLU-Pro score neighborhood | Opus 4 (Reasoning) 87.3%, slightly above several Qwen samples; 4.1 at 88.0% | o3 85.3%, GPT-5.1 Codex High 86.0%, both near Qwen’s sample range | V3.1 / Terminus (Reasoning) both near 85.1%, V3.2 (Reasoning) 86.2%, R1-0528 84.9% |
| Science and math (Epoch AI, same exams) | Opus 4.5 (32K) close in science, behind in math; 4.6 Max closer in science | GPT-5.2 High sits closest on both exams | V4 Flash 0731 Max leads science by ~3 points, trails math by ~2 points |
| Cross-year composite (AA Progress, top effort per release) | Opus 4.7 Max 311, 4.6 Max 295, bracketing Qwen’s 305 | GPT-5.4 Xhigh 309, GPT-5.3 Codex Xhigh 301, bracketing 305 | V4 Flash Vision Max 306 is closest; for text tasks, run 0731 Max (308) first |

The first row compiles MMLU-Pro numbers from multiple public sources to locate a score band.

![Historical model releases on the AA Progress Index relative to Qwen4]({{ '/assets/en/qwen4-historical-capability.svg' | relative_url }})

*Figure 1. Representative releases from the AA Progress Index v1 public snapshot. Horizontal positions plot rounded composite scores and reflect score gaps.*

## 1. MMLU-Pro: where 85–87% sits among 2025 releases

[MMLU-Pro’s creators](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) expanded MMLU’s four choices to up to ten across 14 disciplines, with a 12,032-question test set. Compared with original MMLU, it separates factual depth and short reasoning more cleanly. Its scope stays inside single-turn Q&A; sustained repository edits, evidence gathering, and accepted delivery require separate tests. (The similarly named MMMU-Pro is a multimodal benchmark.)

[Qwen’s official model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) omits MMLU-Pro from its launch chart. I found two third-party projects that ran unmodified Qwen4 as a control baseline to check whether modified builds regressed; the table below uses only those unmodified runs:

| Original Qwen4 MMLU-Pro run | Sample / effort | Accuracy |
|---|---|---:|
| [lowattnspan, first slice](https://huggingface.co/lowattnspan/Qwen4-35B-A3B-TLDR) | 1,000 questions, BF16, High | 85.9% |
| Same project, preregistered second slice | Another 1,000 questions, BF16, High | 85.1% |
| [TernaryNet, original-model baseline](https://huggingface.co/TernaryNet/T-Qwen4-35B-A3B-GGUF) | Same 1,203-question subset, two evaluation settings | 87.3% / 87.0% |

Combining the two equally sized High slices yields **85.5% (1,710 / 2,000)**. The 85.1–87.3% span is the spread observed across those public BF16 High slices and the 1,203-question subset. With simple independent sampling at 1,000 questions and 85.5%, the binomial standard error alone is roughly 1.1 percentage points. Add systematic shifts from subject mix, prompts, max output length, and answer extraction, and Qwen at 85.5%, o3 at 85.3%, and V3.1 at 85.1% sit inside the same noise band: a 0.2-point gap decides nothing for model selection.

[AA’s historical MMLU-Pro results](https://artificialanalysis.ai/evaluations/mmlu-pro) also place GPT-5 High at 87.1%, GPT-5.2 Xhigh at 87.4%, Opus 4.5 Thinking at 89.5%, and V3.2 Speciale at 86.3%. Keep two protocol differences in mind when reading cross-source figures:

- One model can score quite differently across pipelines: the authors’ early chain-of-thought suite put Claude 3 Opus at 68.45% and early GPT-4o at 70.91%, while the [DeepSeek R1 technical table](https://github.com/deepseek-ai/DeepSeek-R1#deepseek-r1-evaluation) lists GPT-4o 0513 at 72.6%, original V3 at 75.9%, and original R1 at 84.0%. Those anchors trace generational progress clearly, though exact rankings require a single evaluation harness.
- A benchmark name can hide subject filtering: [NIST/CAISI §4.3.1](https://www.nist.gov/system/files/documents/2025/09/30/CAISI_Evaluation_of_DeepSeek_AI_Models.pdf) sampled 1,000 questions from six STEM subjects, scoring GPT-5 at 89.8%, Opus 4 at 90.2%, and V3.1 at 89.0%. Those numbers belong to internal comparisons within that report and illustrate how subject slicing shifts raw scores.

## 2. Same evaluator: clearly past o3 on Epoch’s exams

Both exams below come from Epoch AI’s public runs. GPQA Diamond covers 198 graduate-level science multiple-choice questions. OTIS is a 2024–2025 mock AIME, separate from official AIME 2025 and from the math benchmark on Qwen’s launch chart. Effort labels follow the evaluation logs; Xhigh, High, Max, and 32K each reflect different token spend, latency, and dollar costs. Values are percentages rounded to one decimal place.

| Model and effort | GPQA Diamond | OTIS Mock AIME |
|---|---:|---:|
| [Qwen4-35B-A3B Xhigh](https://epoch.ai/models/qwen4-35b-a3b) | **88.0** | **96.7** |
| [Claude Opus 4.1, 16K](https://epoch.ai/models/claude-opus-4-1) | 77.3 | 64.4 |
| [Claude Opus 4.5, 32K](https://epoch.ai/models/claude-opus-4-5) | 86.0 | 86.1 |
| [Claude Opus 4.6 Max](https://epoch.ai/models/claude-opus-4-6) | 88.4 | 91.1 |
| [o1 High](https://epoch.ai/models/o1) | 76.8 | 73.3 |
| [o3 High](https://epoch.ai/models/o3) | 81.8 | 83.9 |
| [GPT-5 High](https://epoch.ai/models/gpt-5) | 86.2 | 91.4 |
| [GPT-5.2 High](https://epoch.ai/models/gpt-5-2) | 88.2 | 96.1 |
| GPT-5.2 Xhigh | 91.4 | 96.1 |
| [GPT-5.4 Xhigh](https://epoch.ai/models/gpt-5-4) | 93.3 | 95.3 |
| [DeepSeek R1-0528](https://epoch.ai/models/deepseek-r1-0528) | 76.3 | 66.4 |
| [DeepSeek V3.2 Reasoner](https://epoch.ai/models/deepseek-v3-2) | 83.4 | 87.8 |
| [DeepSeek V4 Flash 0731 Max](https://epoch.ai/models/deepseek-v4-flash-0731) | 91.0 | 94.4 |

Its MMLU-Pro score sits close to o3, yet on Epoch’s science and math exams Qwen4 pulls far ahead of o3 High: +6.2 percentage points on GPQA Diamond and +12.8 on OTIS Mock AIME. Its real peer here is GPT-5.2 High, separated by just −0.2 and +0.6 points, effectively the same tier (gaps under 1 point count as close). Bump GPT-5.2 up to Xhigh, and it retakes a ~3.4-point lead in science. When picking a reference model, pin the reasoning effort too; changing effort on the same release shifts who sits next to it.

## 3. Composite scores: AA and Epoch point to different generations

[AA Progress v1](https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index) is built for cross-year alignment. It jointly fits question difficulty and model capability across tests accumulated by the same evaluator over time; a model enters the fit once it has at least four evaluations, with no requirement that every pair share identical tests. The table below pulls the highest-scoring effort shown for each release on the official chart and lists neighbors around Qwen’s 305, comparing each effort level independently.

| Family | 2024–2025 anchors, AA Progress v1 | Nearby 2026 releases, AA Progress v1 | Epoch ECI check, Qwen = 151.26 |
|---|---|---|---|
| Claude Opus | Claude 3 Opus 153; Opus 4.5 Reasoning 284 | 4.6 Max 295; **4.7 Max 311**; 4.8 Max 317 | Opus 4.5 (59K) 151.74; 4.6 Max 156.16; 4.7 Max 157.31 |
| OpenAI GPT / o | GPT-4o (May 2024) 165; o1 228; o3 258; GPT-5 High 271; GPT-5.2 Xhigh 295 | GPT-5.3 Codex Xhigh 301; **GPT-5.4 Xhigh 309**; GPT-5.5 Xhigh 320 | GPT-5 High 150 (interval not listed on source page); GPT-5.2 Xhigh 154.49; GPT-5.4 Xhigh 157.75 |
| DeepSeek | Original V3 178; original R1 209; R1-0528 231; V3.2 Reasoning 264 | V4 Pro 0424 Max 292; **V4 Flash Vision Max 306**; **V4 Flash 0731 Max 308**; V4.1 Flash 1017 Max 321 | V3.2 146.24; V4 Flash 0731 Max 154.33 |

On AA, Opus 4.7 Max is 6 points higher; GPT-5.3 Codex Xhigh is 4 points lower and GPT-5.4 Xhigh is 4 points higher (unrounded values put GPT-5.4 marginally closer, a tiny edge). DeepSeek Vision sits 1 point higher and 0731 sits 3 points higher. Those are index points, a different unit from accuracy percentage points. [Epoch ECI](https://epoch.ai/benchmarks/eci) uses a separate task mix and fit, placing Qwen near **Opus 4.5 / GPT-5–5.2 / V4 Flash 0731**. Qwen’s published interval of 149.34–153.30 overlaps heavily with Opus 4.5 at 150.26–153.33, indistinguishable within that index’s precision, while Opus 4.7 Max sits cleanly higher at 155.58–159.32. My read is straightforward: late-2025 flagships are the safest reference for knowledge and scientific reasoning, whereas broader cross-year composites put Qwen4 in reach of some 2026 releases. Match your baseline to the task rather than expecting one leaderboard neighbor to cover every workload.

Two modern AA tasks lay bare the trade-offs hidden inside a composite score. Compare Qwen4 Xhigh with V4 Flash Vision Max: 21.2% vs 11.1% on Terminal-Bench 4.1, and 11.1% vs 21.1% on HLE-Diamond. Each gap runs roughly 10 percentage points in the opposite direction, leaving only a 1-point spread on Progress. One step further up, V4.1 Flash 1017 Max hits 32.3% and 25.3%, beating Qwen4 on both. See AA’s pages for [Qwen4](https://artificialanalysis.ai/models/qwen4-35b-a3b), [Vision](https://artificialanalysis.ai/models/deepseek-v4-flash-vision), and [1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017). On AA’s separate current Intelligence Index v5.0.2, Qwen4 scores 25 / 23 / 23 / 14 across Xhigh / High / Low / non-reasoning; read that scale on its own, apart from Progress scores and older Intelligence Index versions.

## 4. Choosing baselines when swapping models

Public leaderboards narrow the shortlist; final decisions still come down to direct runs on identical questions, effort settings, and item-level outputs.

- **Knowledge, science questions, and short math reasoning:** Start against Opus 4.5, GPT-5.2 High, and DeepSeek V4 Flash 0731 Max. Lock the question set, prompts, and answer extractor for multiple choice, break accuracy out by subject, and log truncation rate plus output tokens per question.
- **Repository repair, long tool chains, and complex deliverables:** Use historical labels only to trim the shortlist, then run real-world baselines. Give every model the same tools, time limit, and total budget cap. Score success by passing tests or human acceptance, compare cost and tail latency per accepted result, and track skipped tool calls, timeouts, and human handoffs separately.
- **Local deployment:** The 35B / 3B name counts only the main language model’s total and active parameters; the model card adds a 20B n-gram embedding and a 2B MTP head. Size memory and storage for the full checkpoint, and account for output length at your target reasoning effort on long jobs. Re-benchmark using your actual quantization, reasoning setting, and serving stack before treating BF16 or hosted numbers as a floor.

## 5. One year out: where 100B–200B models land against today’s ladder {#one-year-outlook}

If I had to pick a single reference, I expect the strongest 100B–200B general-purpose models at the end of 2027 to land near December 2026’s **Qwen4 Max (around 43 points)**. For planning, budget a **40–47** band: Qwen4 Max as the primary anchor and Kimi K3.1 Pro at the top of the base case. A standout team could push to GPT-6.1 Terra Max (51) or even approach Claude Sonnet 5.5 Max (55), though I would keep that tier out of delivery commitments.

Freeze the terms first: the target date is December 2027, measured against models and effort settings from December 12, 2026, all on AA Intelligence Index v5.0.2. The 100B–200B cap counts every weight in the deployed checkpoint, including embeddings, vision components, and MTP modules shipped at runtime. This forecast covers a handful of well-trained leading general-purpose models (actual availability will depend on 2027 release timing and licensing).

| End-2027 scenario | December 2026 reference | Conditions to land here |
|---|---|---|
| Conservative: 32–38 | [DeepSeek V4.1 Flash 1017 Max (32)](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) to [Claude Haiku 5.5 Max (37)](https://artificialanalysis.ai/models/claude-haiku-5-5) | Data and short reasoning keep improving, while tool errors, rework on long tasks, and unfamiliar domains still drag scores down. |
| **Base case: 40–47, centered near 43** | [GLM-5.4 Max (42)](https://artificialanalysis.ai/models/glm-5-4), [Qwen4 Max (43)](https://artificialanalysis.ai/models/qwen4-max); upper end [Kimi K3.1 Pro (47)](https://artificialanalysis.ai/models/kimi-k3-1-pro) | Moves past math and coding drills to reliable tool use, error recovery across repositories and environments, and broad knowledge coverage. |
| Upside: 48–55 | [GPT-6.1 Terra Max (51) to Claude Sonnet 5.5 Max (55)](https://artificialanalysis.ai/models/comparisons/claude-sonnet-5-5-vs-gpt-6-1-terra) | Strong teacher trajectories, long-horizon RL, and inference-time verification click together, cutting failure rates on unseen tasks and environments. |
| Broad parity with current frontier: 64–65 | [GPT-6.3 Astra Max (64), Claude Fable 5.2 Max (65)](https://artificialanalysis.ai/models/comparisons/gpt-6-3-astra-vs-claude-fable-5-2) | Beyond a one-year baseline plan; clearing individual benchmarks still leaves weaker areas and equal-budget replacement costs to solve one by one. |

![Three 2027 scenarios and current frontier results on the fixed 2026 AA scale]({{ '/assets/en/qwen4-one-year-outlook.svg' | relative_url }})

*Figure 2. Scenario ranges for 2027 (bars) alongside observed 2026 references (dots) on AA Intelligence Index v5.0.2.*

### Why center on 43 instead of 55 or 65?

Start with today’s baseline inside that budget. [Qwen3.8-Flash-Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) carries a 125B main model with 6B active, plus a 51B n-gram embedding and a 4B MTP head, bringing those three components to roughly 180B. Deployment planning has to treat the full checkpoint as the unit. [AA scores it at 28](https://artificialanalysis.ai/models/qwen3-8-flash-next). From that anchor, the conservative tier needs +4–10 points, the base case needs +12–19 (43 represents +15), and catching 64–65 demands +36–37. Writing those deltas down puts the required jump out in the open; Qwen4-35B-A3B brushing past GPT-5.4 is a single data point, far too thin to establish a fixed one-generation-per-year rule at constant size.

Break out two observable gaps next. On the same AA version, Flash-Next posts 24.2% / 16.3% on Terminal-Bench 4.1 and HLE-Diamond, versus Qwen4 Max at 47.5% / 44.9%, a gap of 23.3 and 28.6 percentage points. Yet FrontierCode 2.0 is nearly flat at 27.1% vs 26.5%. Reaching the 43-point tier hinges on closing weak spots such as terminal execution and hard, unfamiliar knowledge rather than scaling every category equally. Further up, Kimi K3.1 Pro hits 68.2% on Terminal-Bench (beating Astra Max’s 66.2%) while stalling at 37.3% on HLE-Diamond, far behind Astra Max (73.9%) and Fable 5.2 Max (80.2%). Topping out on one category arrives long before broad parity.

The most practical path compresses verifiable problem-solving first, then builds reliability. DeepSeek’s 32B distilled student hits 72.6% on AIME 2024 against o1-mini’s 63.6%, yet scores 1691 vs 1820 on Codeforces and still trails the R1 teacher’s 79.8% on AIME: targeted solving patterns transfer first. Test-time search, retries, and regression checks add further gains when two prerequisites hold: the model already has a meaningful chance of solving the task, and the verifier reliably separates pass from fail. Longer runtime budgets alone fix neither. [DeepSeek R1 evaluation](https://github.com/deepseek-ai/DeepSeek-R1#distilled-model-evaluation) · [Test-time compute research](https://arxiv.org/abs/2408.03314)

For engineering plans, kernel optimization and short code patches can target Qwen4 Max quality locally in 2027 while routing tough cases to Astra. On unfamiliar repositories and multi-hour open-ended jobs, anchor success on unassisted acceptance rate under equal tools and budgets. Split human task difficulty into 15 / 60 / 240 minute buckets: measure accuracy and speed on short work, and recovery, rework, P95 completion time, and cost per accepted result on long work. Revise the plan upward once a ≤200B checkpoint hits 51 on the same evaluator and approaches Terra’s cost and delivery rate across multiple blind task buckets. **My default plan: size local deployment for Qwen4 Max, leave headroom to test Terra, and keep Fable/Astra as fallback.** In real deployments, evaluate multimodal capability, inference cost, and Persistent-style long-task reliability on their own dedicated checks.
