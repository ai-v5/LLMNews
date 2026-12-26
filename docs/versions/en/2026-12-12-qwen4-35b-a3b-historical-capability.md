---
title: Which Older Flagship Is Qwen4-35B-A3B Closest To? Claude, GPT and DeepSeek Compared
date: '2026-12-12T18:03:56+08:00'
summary: Historical Qwen4-35B-A3B comparisons across MMLU-Pro, Epoch and AA, plus a scenario-based 2027 outlook for 100B–200B models.
last_modified_at: "2026-12-12"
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
permalink: /en/2026/12/12/qwen4-35b-a3b-historical-capability/v1/
translated_on: '2026-12-12'
source_sha256: d12e2f85c94fbeac73ee100b3204408dff5b5d32a731539829fae05fd7ef0c77
layout: post
lang: en
version_of: /en/2026/12/12/qwen4-35b-a3b-historical-capability/
alternate: /2026/12/12/qwen4-35b-a3b-historical-capability/v1/
---

If you have a workstation and want to know which older flagship this late-2026 open-weight model might replace, my first three comparison runs would be against **Claude Opus 4.5, GPT-5.2 High and DeepSeek V4 Flash 0731 Max**. Each is useful for a different reason. On the broader Artificial Analysis (AA) historical scale, Qwen sits closer to **Opus 4.7 Max, GPT-5.4 Xhigh and DeepSeek V4 Flash 0731 Max**. DeepSeek’s 0731 release shows up in both comparisons, which makes it the strongest starting point for a direct test.
For the one-year outlook, [Section 5 gives the planning reference for 100B–200B models](#one-year-outlook): today’s **Qwen4 Max** in the base case, rather than Fable 5.2 or Astra 6.3 Max.

| What you want to compare | Claude Opus | OpenAI GPT / o | DeepSeek |
|---|---|---|---|
| MMLU-Pro score neighborhood | Opus 4 Reasoning at 87.3%, just above several Qwen samples; 4.1 at 88.0% | o3 at 85.3% and GPT-5.1 Codex High at 86.0% are near Qwen’s sample range | V3.1 / Terminus Reasoning both near 85.1%, V3.2 Reasoning at 86.2%, R1-0528 at 84.9% |
| Science and math exams run by Epoch AI | Opus 4.5 (32K) is close in science but behind in math; 4.6 Max is closer in science | GPT-5.2 High is the closest of the listed comparisons on the two exams | V4 Flash 0731 Max leads by about 3 points in science and trails by about 2 in math |
| Broad historical comparison: highest-scoring effort per release shown on AA Progress | Opus 4.7 Max (311) and 4.6 Max (295) bracket Qwen (305) | GPT-5.4 Xhigh (309) and GPT-5.3 Codex Xhigh (301) bracket 305 | V4 Flash Vision Max (306) is closest; for text work start with 0731 Max (308) |

The first row is a **cross-source score comparison**, not a head-to-head ranking. Sources were checked on **December 12, 2026**. No missing historical score was inferred from a newer model’s result.

![Historical model releases on the AA Progress Index relative to Qwen4]({{ '/assets/en/qwen4-historical-capability.svg' | relative_url }})

*Figure 1. Representative releases from the same public AA Progress Index v1 snapshot. Horizontal positions represent scores, not release time. Values are rounded. Similar scores do not imply equal cost or equal performance on each task.*

## 1. MMLU-Pro: where does roughly 85–87% sit among the 2025 models?

[MMLU-Pro’s creators](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) expanded the original MMLU’s four choices to up to ten. The test set has 12,032 questions across 14 disciplines. That makes it more useful for separating factual knowledge and short reasoning, but it does not test sustained repository work, searching for evidence or delivering an accepted result. And it is not **MMMU-Pro**, the multimodal benchmark with an extra M.

[Qwen’s official model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) does not list MMLU-Pro on its launch chart. I found two third-party projects that ran the **original Qwen4** as a baseline for modified models. Only their unmodified baseline rows are used below.

| Original Qwen4 run | Sample / effort | Accuracy |
|---|---|---:|
| [lowattnspan, first slice](https://huggingface.co/lowattnspan/Qwen4-35B-A3B-TLDR) | 1,000 questions, BF16, High | 85.9% |
| Same project, preregistered second slice | Another 1,000 questions, BF16, High | 85.1% |
| [TernaryNet, original-model baseline](https://huggingface.co/TernaryNet/T-Qwen4-35B-A3B-GGUF) | Same 1,203-question subset, two evaluation settings | 87.3% / 87.0% |

Combining the two equally sized High slices gives **85.5% (1,710 / 2,000)**. The 85.1–87.3% span is a range of published observations, not a confidence interval or a full-test Xhigh score. For illustration, independent sampling of 1,000 questions at 85.5% gives a binomial standard error of roughly 1.1 percentage points. Subject mix, prompts, output caps and answer extraction can create additional systematic differences. Qwen at 85.5%, o3 at 85.3% and V3.1 at 85.1% are in the same neighborhood; a 0.2-point difference cannot decide a winner.

[AA’s historical MMLU-Pro results](https://artificialanalysis.ai/evaluations/mmlu-pro) also put GPT-5 High at 87.1%, GPT-5.2 Xhigh at 87.4%, Opus 4.5 Thinking at 89.5% and V3.2 Speciale at 86.3%. Two comparisons explain why the protocol matters:

- **One model can have more than one number.** The benchmark authors’ early chain-of-thought runs put Claude 3 Opus at 68.45% and early GPT-4o at 70.91%. The [DeepSeek R1 technical table](https://github.com/deepseek-ai/DeepSeek-R1#deepseek-r1-evaluation) lists GPT-4o 0513 at 72.6%, original V3 at 75.9% and original R1 at 84.0%. These historical anchors are useful, but do not form one precise ranking.
- **The same benchmark name can cover different subjects.** [NIST/CAISI §4.3.1](https://www.nist.gov/system/files/documents/2025/09/30/CAISI_Evaluation_of_DeepSeek_AI_Models.pdf) used 1,000 questions from six STEM subjects, putting GPT-5 at 89.8%, Opus 4 at 90.2% and V3.1 at 89.0%. Compare those results within the study, not directly against Qwen’s slices.

## 2. Under one evaluator, Qwen goes beyond o3 on these exams

Both tests below come from public Epoch AI runs. GPQA Diamond has 198 graduate-level science multiple-choice questions. OTIS is **mock AIME from 2024–2025**, not official AIME 2025 or the math test on Qwen’s launch chart. The effort labels follow the evaluation records. Xhigh, High, Max and 32K do not imply the same token, time or dollar budget. Values are percentages rounded to one decimal.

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

An o3-like MMLU-Pro score does not mean an o3-like overall profile. Qwen leads o3 High by 6.2 and 12.8 percentage points here. Against GPT-5.2 High, its margins are only −0.2 and +0.6 points. Treat differences under one point as close, not proof of equivalence or statistical superiority. At Xhigh, GPT-5.2 regains a science lead of about 3.4 points. Changing effort on the same release can change which model looks closest.

## 3. Which older flagship is closest overall? Two indexes give different answers

[AA Progress v1](https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index) is designed for comparisons across years. It estimates question difficulty and model capability using tests accumulated by the same evaluator across different periods. A model must have results on at least four evaluations, but every pair need not have taken the same tests. I used the highest-scoring effort per release shown on the official chart and found neighbors around Qwen’s 305. This does not claim that the chart includes every historical snapshot or that effort levels are interchangeable.

| Family | 2024–2025 anchors, AA Progress v1 | Nearby 2026 releases, AA Progress v1 | Epoch ECI check, Qwen = 151.26 |
|---|---|---|---|
| Claude Opus | Claude 3 Opus 153; Opus 4.5 Reasoning 284 | 4.6 Max 295; **4.7 Max 311**; 4.8 Max 317 | Opus 4.5 (59K) 151.74; 4.6 Max 156.16; 4.7 Max 157.31 |
| OpenAI GPT / o | GPT-4o (May 2024) 165; o1 228; o3 258; GPT-5 High 271; GPT-5.2 Xhigh 295 | GPT-5.3 Codex Xhigh 301; **GPT-5.4 Xhigh 309**; GPT-5.5 Xhigh 320 | GPT-5 High 150 (interval not listed on the page); GPT-5.2 Xhigh 154.49; GPT-5.4 Xhigh 157.75 |
| DeepSeek | Original V3 178; original R1 209; R1-0528 231; V3.2 Reasoning 264 | V4 Pro 0424 Max 292; **V4 Flash Vision Max 306**; **V4 Flash 0731 Max 308**; V4.1 Flash 1017 Max 321 | V3.2 146.24; V4 Flash 0731 Max 154.33 |

Among these releases on AA, Opus 4.7 Max is **6** points higher, GPT-5.3 Codex Xhigh is **4** lower and GPT-5.4 Xhigh **4** higher (GPT-5.4 is slightly nearer using unrounded values, not enough to favor it on that basis alone). DeepSeek Vision is **1** higher and 0731 **3** higher. Those are index points, not percentage points of accuracy. [Epoch ECI](https://epoch.ai/benchmarks/eci) uses different tasks and a separate fit; its nearby references are **Opus 4.5 / GPT-5–5.2 / V4 Flash 0731**. Epoch’s published interval for Qwen is 149.34–153.30, overlapping Opus 4.5 at 150.26–153.33. Opus 4.7 Max is at 155.58–159.32. Overlap alone is not an equivalence test. My reading: **late-2025 flagships are defensible starting points for knowledge and scientific reasoning. A broader historical index puts Qwen near some 2026 releases, without making them interchangeable across tasks.**

AA’s modern tasks make that distinction concrete. Qwen4 Xhigh versus **V4 Flash Vision Max**: **21.2% vs 11.1%** on Terminal-Bench 4.1, and **11.1% vs 21.1%** on HLE-Diamond. The two gaps point in opposite directions, each about 10 points, despite only one point of difference on Progress. **V4.1 Flash 1017 Max** scores **32.3% and 25.3%** on those tests, ahead of Qwen on both. See AA’s pages for [Qwen4](https://artificialanalysis.ai/models/qwen4-35b-a3b), [Vision](https://artificialanalysis.ai/models/deepseek-v4-flash-vision) and [1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017). Under AA’s current Intelligence Index v5.0.2, Qwen’s Xhigh / High / Low / non-reasoning scores are **25 / 23 / 23 / 14**. These are not Progress scores, and should not be stitched together with older AA Intelligence Index versions.

## 4. Pick comparison models for the job you need done

- **Knowledge, science questions and short math reasoning:** Start with **Opus 4.5, GPT-5.2 High and DeepSeek V4 Flash 0731 Max**. For multiple choice, hold questions, prompts and answer extraction fixed. Break out accuracy by subject, and track truncation and output tokens per question.
- **Repository repair, multi-tool workflows and complex deliverables:** Do not take those historical labels as a guarantee. Give models the same tools, deadline and total spending cap. Count success by passing tests or human acceptance, then compare cost and tail latency per qualified result. Track skipped tool actions, timeouts and human handoffs separately.
- **Local deployment:** The 35B / 3B name describes total and active parameters of the main language model. The card also lists **20B n-gram embedding and 2B MTP**. Fewer active parameters do not mean storing only 3B weights, and do not guarantee cheaper long tasks. Re-run tests with the quantization, reasoning effort and serving stack you will actually deploy; do not promise the BF16 or hosted scores.

This article analyzes public evidence and does not rerun the closed- or open-weight models. Without a direct comparison on the same questions, effort conditions and item-level outputs, none of these analogies establish “equal intelligence.”

## 5. One year out: which current model could 100B–200B match? {#one-year-outlook}

**If I had to pick one model, I would benchmark the best 100B–200B general-purpose models at the end of 2027 against December 2026’s Qwen4 Max, around 43 points.** My planning range is **40–47**: Qwen4 Max is the central reference and Kimi K3.1 Pro is the upper end of the base case. An exceptional team might approach **GPT-6.1 Terra Max (51)** or even **Claude Sonnet 5.5 Max (55)**. I would not make that the delivery commitment.

Freeze the comparison first: the forecast is for **December 2027**, against releases and effort settings available on **December 12, 2026**, using the same **AA Intelligence Index v5.0.2** scale. The 100B–200B limit is for **all weights in the deployed checkpoint**, including embedding, vision and MTP components carried in the deployment, not 100B–200B active parameters. This is about a few well-trained general-purpose models, not the market average or a promise that compatible weights will be published in 2027.

| End-2027 scenario | December 2026 reference | What would put it in that tier |
|---|---|---|
| Conservative: **32–38** | [DeepSeek V4.1 Flash 1017 Max (32)](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) to [Claude Haiku 5.5 Max (37)](https://artificialanalysis.ai/models/claude-haiku-5-5) | Better data and stronger short reasoning, but tool failures, rework on longer tasks and unfamiliar domains still cause misses. |
| **Base case: 40–47, centered near 43** | [GLM-5.4 Max (42)](https://artificialanalysis.ai/models/glm-5-4) and [Qwen4 Max (43)](https://artificialanalysis.ai/models/qwen4-max), with [Kimi K3.1 Pro (47)](https://artificialanalysis.ai/models/kimi-k3-1-pro) at the top | Better than simply solving more math and coding questions: usable tools and error recovery across repositories and environments, with broad knowledge coverage. |
| Upside: **48–55** | [GPT-6.1 Terra Max (51) to Claude Sonnet 5.5 Max (55)](https://artificialanalysis.ai/models/comparisons/claude-sonnet-5-5-vs-gpt-6-1-terra) | Strong teacher trajectories, reinforcement learning on long tasks and inference-time verification all help, including on unseen problems and environments. |
| Broad current-frontier parity: **64–65** | [GPT-6.3 Astra Max (64), Claude Fable 5.2 Max (65)](https://artificialanalysis.ai/models/comparisons/gpt-6-3-astra-vs-claude-fable-5-2) | Not the one-year planning baseline. Matching a strong result on one test does not close the other gaps or justify an equal-budget replacement. |

![Three 2027 scenarios and current frontier results on the fixed 2026 AA scale]({{ '/assets/en/qwen4-one-year-outlook.svg' | relative_url }})

*Figure 2. Bars are judgment-based scenario ranges, not measured model results, fitted intervals or statistical confidence intervals. Dots are observed 2026 references. This is the AA Intelligence Index, not Figure 1’s Progress Index.*

### Why center the estimate at 43 rather than 55 or 65?

**Start with a current model within the size budget.** [Qwen3.8-Flash-Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) has a 125B main model with 6B active, plus a 51B n-gram embedding and 4B MTP head. Those three reported components already total about 180B. Comparing the 125B alone against a complete checkpoint would be misleading. [AA measures it at 28](https://artificialanalysis.ai/models/qwen3-8-flash-next). Relative to that public anchor, the conservative case requires +4–10 points, the base case +12–19, and the midpoint of 43 requires +15; 64–65 would require +36–37. This exposes the assumptions, rather than extrapolating linearly from parameters or months. Qwen4-35B-A3B approaching GPT-5.4 on the historical index does not establish a fixed-size, one-generation-per-year rule.

**Unpack two observable gaps.** In the same AA version, Flash-Next scores **24.2% / 16.3%** on **Terminal-Bench 4.1 / HLE-Diamond**. Qwen4 Max scores **47.5% / 44.9%**, a gain of **23.3 / 28.6 percentage points**. Yet FrontierCode 2.0 goes the other way, **27.1% versus 26.5%**. Reaching the 43-point tier need not mean improving every task by a similar amount. It requires closing clear weaknesses such as terminal execution and difficult unfamiliar questions. Further up, Kimi K3.1 Pro scores **68.2%** on the terminal test (above Astra Max’s **66.2%**) but only **37.3%** on HLE-Diamond (Astra Max **73.9%**, Fable 5.2 Max **80.2%**). Matching the frontier on a task can happen well before broad parity.

**Transfer verifiable skills first, then improve reliability.** DeepSeek’s 32B distilled student reached 72.6% on AIME 2024 against o1-mini’s 63.6%, but scored 1691 versus 1820 in Codeforces rating and did not match the R1 teacher’s 79.8% on AIME. Some problem-solving techniques transfer, not all capabilities at once. Search, retries and regression tests can improve results when the model already has an appreciable chance of solving a task and a verifier can recognize success. Extra time alone does not solve the verification problem. [DeepSeek R1 evaluation](https://github.com/deepseek-ai/DeepSeek-R1#distilled-model-evaluation) · [Test-time compute research](https://arxiv.org/abs/2408.03314)

**How to use this for planning:** For kernel optimization or short patches, use Qwen4 Max as the 2027 quality target and route hard cases to Astra. For unfamiliar repositories and open-ended work lasting hours, assess unassisted acceptance with equal tools and budgets, not how long the service can keep running. Use difficulty bands of 15/60/240 minutes of human work. For short jobs, measure correctness and speed; for long jobs, track recovery, rework, P95 completion time and cost per accepted result. If a ≤200B checkpoint reaches 51 under the same evaluator and approaches Terra’s cost and delivery rate across multiple blind task groups, revise the plan upward. **My default is to size local deployment for a Qwen4 Max tier, test an upside path toward Terra, and retain Fable/Astra as fallback.**

These are forward scenarios, not training announcements, 2027 measurements or inferences of undisclosed parameter counts. Equal composite scores do not establish equal multimodal capability, inference cost or Persistent-style reliability on long tasks.
