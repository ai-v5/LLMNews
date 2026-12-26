---
title: "GPT-Ada and Voyager: what the new model can actually do"
date: 2026-12-22T23:10:00+08:00
summary: "An evidence-led inventory of Ada's engineering, science and agentic capabilities, checked against independent evaluations and the new Claude 5.6 models."
section: explainer
label: "Frontier model"
tags: ["OpenAI","GPT-Ada","AI engineering","Inference","RSI"]
demo: false
permalink: /en/2026/12/22/gpt-ada-voyager-capabilities/v1/
translated_on: "2026-12-22"
source_sha256: cb73297e08998a7581b449232d709f5e391f248e0553286e6f631b565a2de9d9
sources:
  - title: "OpenAI: Voyager launch and seven groups of demonstrations (Dec 21)"
    url: "https://openai.com/index/voyager/"
  - title: "OpenAI: GPT-Ada system card addendum (Dec 21)"
    url: "https://deploymentsafety.openai.com/gpt-ada"
  - title: "Epoch AI: GPT-Ada model results"
    url: "https://epoch.ai/models/gpt-ada"
  - title: "Vals AI: GPT-Ada results"
    url: "https://www.vals.ai/models/openai_gpt-ada"
  - title: "Vals AI: Opus 5.6 results"
    url: "https://www.vals.ai/models/anthropic_claude-opus-5-6"
  - title: "SemiAnalysis: GDPx all domains"
    url: "https://gdpx.semianalysis.com/"
  - title: "SemiAnalysis: GDPx chip design"
    url: "https://gdpx.semianalysis.com/?domain=chip-design"
  - title: "SemiAnalysis: MI355X AgentX preview"
    url: "https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-mi355x-gpt-ada"
  - title: "SemiAnalysis: GB300 AgentX preview"
    url: "https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-gb300-gpt-ada"
  - title: "jillclimb: public source and experimental status"
    url: "https://github.com/openai/jillclimb"
  - title: "OpenAI: game development case studies"
    url: "https://openai.com/index/next-generation-game-development/"
  - title: "Higgsfield: code-to-video blind evaluation"
    url: "https://higgsfield.ai/arena?board=llm"
  - title: "Higgsfield: Tokyo Night production case"
    url: "https://higgsfield.ai/guides/tokyo-night?agent=chatgpt"
  - title: "Higgsfield: RIPTIDE production case"
    url: "https://higgsfield.ai/guides/riptide?agent=chatgpt"
  - title: "Diode: PCB Gym"
    url: "https://pcbgym.diode.computer/"
  - title: "OpenAI: physics research results"
    url: "https://openai.com/index/gpt-ada-physics/"
  - title: "De Luca et al.: A Frontier de Sitter model in M theory (preprint v1)"
    url: "https://arxiv.org/abs/2612.30255"
  - title: "Craig: Hamiltonian Formulation of Chiral Lattice Gauge Theories (preprint)"
    url: "https://cdn.openai.com/pdf/e30847dd-30ae-4b10-94c2-d0797c97be47/hamiltonian-formulation-of-chiral-lattice-gauge-theories.pdf"
  - title: "Anthropic: Opus 5.6 and Sonnet 5.6 announcement"
    url: "https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6"
layout: post
lang: en
version_of: /en/2026/12/22/gpt-ada-voyager-capabilities/
alternate: /2026/12/22/gpt-ada-voyager-capabilities/v1/
---

By the evening of December 22, 2026, OpenAI had disclosed the first engineering and science results involving GPT-Ada. SemiAnalysis, Epoch AI and Vals AI had also published some of their evaluations. Ada is the first model available to selected partners through Voyager, rather than a general public API release. This article separates evidence about Ada, demonstrations of unnamed Voyager candidates and the Claude 5.6 models released the same day.

## 1. What has GPT-Ada actually done?

| Area | Public result | How to read it |
| --- | --- | --- |
| CPU design | RV64GC out-of-order core; 90% of designs met the constraints at maximum reasoning effort. Passing designs averaged an estimated 5.0× reference throughput; 6.3 Astra averaged 2.1× | OpenAI's EDA and simulation evaluation, not fabricated silicon |
| GPU inference optimization | Ada-optimized MI355X versus public GB300: 2.09× performance per TCO at 571 tok/s/user; Ada-optimized GB300 versus public Rubin: 2.10× at 500 tok/s/user | SemiAnalysis AgentX 1.0 preview, specific to Kimi K3.1 Pro and those speed points |
| OpenAI's own inference | Over 30% higher throughput for GPT-6.3 Astra in Codex at comparable latency | OpenAI report without full methodology or implementation |
| Chip design tasks | GDPx chip domain: Ada 37.1%, 6.3 Astra 29.4%, Fable 5.2 15.6% | SemiAnalysis leaderboard; the newly released Opus 5.6 subsequently scored 61.0% |
| Large software project | Around 70 concurrent agents built the jillclimb JS engine in two days; estimated selected-test pass rate about 97% after 9.5 hours, 98% after 45.5 hours | Public experimental code; the final 100% on the chart includes other models, not exhaustive standards coverage or a production security audit |
| AI research | Internal NanoGPT saved 94.63% of baseline training time; KernelGen 1P scored 95.19%; PostTrainBench Lite closed 84.35% of the performance gap | Time- and resource-bounded system-card tasks with different metrics |
| External RSI evaluation | Vals RSI 38.31 versus 6.2 Astra 29.01; ahead of Fable 5.2 at 37.88, behind new Opus 5.6 at 43.42 | Composite of research tasks, not a recursive self-improvement success probability |
| Research mathematics | FrontierMath Erdős: 25/68 solved with Lean solutions at a $300 per-question budget, about 37% | Epoch AI prerelease evaluation; the newer 6.3 Astra model page reports 31% |
| Complex software reproduction | MirrorCode 91%, 6.2 Astra 68%, Fable 5.2 99% | Epoch AI; Ada does not lead every long-horizon coding task |
| Theoretical physics | Contribution to two preprints, on accelerating expansion in M theory and chiral lattice gauge theory | Named authors, arguments and verification, not completed peer review or experimental confirmation |
| PCB/CAD | OpenAI reports more than twice the score of then-current competitors on the hardest PCB Gym subset; also shows a laptop 3D design | Partner/vendor cases; the public PCB leaderboard did not establish Ada's full breakdown |
| Robotics | Better than earlier OpenAI models on the same 50 physical and simulated tasks; improved from missing 12/59 piano notes to getting all 59 right in under 20 minutes | Experimental setting with human feedback, not factory reliability |
| Interactive games | Playable CRITTERZ and Bite Size Town prototypes, built during a roughly two-week effort | Unreal Engine, existing assets, multiple tools and human participation; not two commercially shipped AAA games |
| Video production | First among new models in Higgsfield Code-to-Video on December 21; Tokyo Night, 22 seconds of 4K CGI produced over four days | Partner blind evaluation and production account; uses external renderers, not proof of native video generation |
| Vehicle aerodynamics and forecasting | Voyager candidates reduced simulated CX-5 drag by 9.3%, and Brier forecast error by 14.5% on a backtest of 824 ForecastBench questions | **The launch page does not explicitly attribute these two results to Ada.** |

The underlying sources are listed below: the launch, system card, evaluators and partners. Rankings refer to the December 22 snapshot and can change. We have not independently reproduced the performance results; buying an identical accelerator does not confer the same gains.

## 2. The results that matter most to chip engineers

### 2.1 From a specification to RTL: interpreting the 5× CPU result

Earlier AI-assisted chip tools often helped with local code, parameter search or debugging. Here the model received a specification combining performance, area and functionality constraints and chose the microarchitecture. It had to construct a 64-bit out-of-order processor supporting RV64GC and compete against a common reference. EDA tools estimated area and frequency, Spike provided a reference for instruction behavior, and held-out workloads tested performance. The release also shows Linux booting and a memory test.

Constraint pass rate and conditional performance are separate. If only one out of a hundred designs works, a spectacular result from that design is a poor foundation for production. Ada's 90% pass rate at maximum effort is more interesting than an isolated best sample. But the total number of attempts, full physical sign-off, process and power details and manufacturing validation are not disclosed; the result does not establish that a 5× chip has been fabricated.

Estimated throughput is straightforward:

`instructions/s = simulated IPC × estimated frequency`

Among passing designs Ada averaged 5.0× the reference, 6.3 Astra 2.1× and 6.2 Astra 1.6×. Dividing the first by the second gives about 2.38, conditional on each model's passing designs. It excludes failures and does not measure productivity at matched agent budgets.

The [GDPx chip-design leaderboard](https://gdpx.semianalysis.com/?domain=chip-design) is another relevant piece of evidence. Its tasks involve existing designs, area/power constraints and layout. A 37.1% domain score is not a 37.1% PPA improvement. The date matters: OpenAI's release compared Ada with Fable 5.2; at our check, the new Opus 5.6 was already at 61.0%. Calling Ada the undisputed field leader would be incorrect.

### 2.2 The useful comparison is the token-throughput curve, not peak kernel FLOPS

[Two SemiAnalysis AgentX 1.0 previews](https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-mi355x-gpt-ada) use the same Kimi K3.1 Pro 2.8T model. An OpenAI engineer equipped Codex with real hardware and an optimization goal. Ada coordinated agents to test code, write GPU kernels and adjust scheduling. Ada itself was not the model being served, and its MFU is not reported.

| Ada-optimized system | Reference implementation | Fixed user generation rate | Performance per TCO ratio |
| --- | --- | --- | --- |
| MI355X | Best public MI355X | 150 tok/s/user | 1.99× |
| MI355X | Best public GB300 NVL72 | 571 tok/s/user | 2.09× |
| GB300 NVL72 | Best public Vera Rubin NVL72 | 400 tok/s/user | 1.98× |
| GB300 NVL72 | Best public Vera Rubin NVL72 | 500 tok/s/user | 2.10× |

This is more informative than an isolated 10× kernel claim: the user-facing generation rate is fixed and hardware cost matters. But the reference and speed vary between rows, so the four ratios cannot be multiplied. Prices, acquisition dates, concurrency and software versions may change the result. The [GB300 results](https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-gb300-gpt-ada) are also marked Preview.

OpenAI illustrates capacity planning with a scenario in which hardware budget falls from $100 million to $28 million for the same traffic at a particular target speed, a 72% reduction. Its reciprocal is about a 3.57× improvement in output per hardware dollar at that operating point. This is not a direct conversion of either 2.09 or 2.10, nor an actual customer invoice. Ada's development tokens, experiment GPU-hours, migration and operational costs have not been disclosed.

A stronger engineering acceptance test fixes weights, numerical precision, traffic distribution and quality standards; sweeps concurrency and context length; and records TTFT, TPOT P95/P99, successful requests, useful output throughput, energy, GPU-hours and recovery costs. It then estimates cost per million accepted output tokens or successful tasks. The published curves do not identify exact MFU, HBM or RDMA utilization, nor the particular kernels, scheduling, precision and parallel configurations behind each gain.

## 3. One engineer, two days, 375,000 lines: where did the resources go?

jillclimb is an unusual case because its code is available. OpenAI's earlier JS environment had many waiting jobs: its reported ratio of waiting to active instances was roughly 100:1. The new project required in-process execution with security constraints and the ability to snapshot and resume paused computation, reducing the need for the model to reconstruct work during maintenance or scheduling.

The [public repository](https://github.com/openai/jillclimb) uses safe Rust, restricts dependencies and lets the host control I/O, time, randomness and execution resources. The repository explicitly describes the project as experimental. Language-level safety rules are not proof that the full interpreter has passed a security audit.

The reported resource denominators are unusually valuable:

| Item | Reported magnitude of the two-day effort |
| --- | --- |
| Human specifications and feedback | Over 98% conformance: 88 messages, 2,130 words; all presented outputs: 178 messages, 4,157 words |
| Code scale | Over 375,000 non-empty lines of code and tests |
| Parallelism and accumulated work | About 70 concurrent agents; over 3,000 agent-hours |
| Sandbox CPU | Average about 270 CPUs; over 12,000 vCPU-hours |
| Sandbox memory | Concurrent average over 1 TiB; nearly 50,000 RAM-GiB-hours |
| Selected tests | 99,162; about 97% after 9.5 hours, about 98% at 45.5 hours (earlier estimates), 100% in the final chart (multiple models) |

Three rough calculations help explain scale. Spread over 48 hours, 3,000 agent-hours amounts to about 62.5 continuously active agents, 12,000 vCPU-hours to 250 continuously allocated vCPUs, and 50,000 RAM-GiB-hours to about 1,042 GiB of mean memory. These are consistent with the reported approximate concurrent resources. They exclude inference GPUs, and vCPU-hours are not CPU busy time.

Two calendar days do not mean two person-days of work. By 9.5 hours the estimated selected-test pass rate was already about 97%; the following 36 hours added roughly one point. Edge cases, compatibility and regressions often consume the final stretch. The final result included work by several models, so the 100% cannot be attributed to a single Ada run.

![Workflow from a long-horizon goal to an accepted result]({{ '/assets/en/gpt-ada-engineering-loop.svg' | relative_url }})

The diagram generalizes the public cases; it is not OpenAI's actual scheduling architecture. Model inference, CPU sandboxes, compilers, GPU tests and acceptance constrain one another. Doubling agents need not halve wall-clock time if test environments or reviewers do not scale. A useful dimensional upper bound is:

`accepted experiments/hour ≤ min(R_model, R_sandbox, R_validation)`

All three rates must first be expressed in experiments/hour, accounting for failed attempts and retries. With dozens of concurrent agents, CPU, memory, disk and build caches become architecture constraints rather than incidental overhead.

## 4. Research: several advances, and tasks that did not improve

The system card reports several comparable research tasks. The table puts their scores side by side, but percentages should not be compared across rows.

| Internal task | GPT-6.3 Astra | Ada | Metric and conditions |
| --- | ---: | ---: | --- |
| Research Debugging | 82.58% | 85.90% | Mean rubric credit for diagnosing failed experiments |
| KernelGen 1P | 90.04% | 95.19% | Combined correctness and speed rubric for first-party hardware |
| NanoGPT | 89.43% | 94.63% | Small-model training time saved; two development hours, one H100 |
| PostTrainBench Lite | 73.22% | 84.35% | 12 tasks, five hours on one H100, four attempts each; fraction of base-to-instruct gap closed |
| MLE-Bench Revised | 97.54 | 97.33 | Mean reference percentile across 72 competitions; Ada Persistent versus Astra's best fixed effort |

On NanoGPT, if baseline time is 100, Astra leaves 10.57 and Ada 5.37. Their reported mean residuals have a ratio of about 1.97. Subtracting the two savings percentages would not give the speedup. This tightly scoped small-model training result cannot be extrapolated to the MFU or retraining costs of a ten-thousand-accelerator cluster.

On Research Execution, Ada scored 0.58 versus 6.2 Astra's 0.48 at matched reasoning budget. It worked more reliably on defined tasks but failed some sequential multi-step jobs and sometimes failed to match reference behavior. Although its pretraining research extrapolation tests beat earlier models, OpenAI assessed it as unable to autonomously pretrain a frontier model. More research operations are becoming automatable; the evidence does not establish autonomous responsibility for an entire program.

[Vals AI](https://www.vals.ai/models/openai_gpt-ada) supplies another measure with four RSI tasks: language model training, compression, post-training and evaluation harness construction. Ada scores 38.31, 6.2 Astra 29.01 and Fable 5.2 37.88; 50% is the human-performance calibration for each task, not an AGI threshold. Vals reports 54.10% compression and 59.63% LM training scores for Ada. On both tasks it exceeded 6.2 Astra's best 24-hour development result in under four hours. New Opus 5.6 scored 43.42 on the same day, as shown on its [evaluation page](https://www.vals.ai/models/anthropic_claude-opus-5-6). RSI measures part of research productivity, not proof of unlimited self-improvement.

## 5. Research mathematics and physics: more than a model's assertion

Epoch AI's public model page gives Ada ECI 177, 6.3 Astra 175, Fable 5.2 172 and Gemini 4 Neon 171. Its prerelease estimate had been 178; public results change with additional evaluations. OpenAI's separate OECI v1.3, which includes internal tests, is 176.9 for Ada and 174.6 for Astra, a difference of 2.3 (90% paired interval 1.3–3.1). The indices should not be mixed.

On the 68-question Erdős set, Ada supplied 25 Lean solutions at a budget of $300 per problem. The previous 6.2 Astra result was seven. Epoch's model page rounds best scores to 37% Ada, 31% 6.3 Astra, 3% Fable 5.2 and 7% Neon. Formal problem statements and verifiers provide stronger evidence than many multiple-choice tests. But the set was open as of August 2026; some problems have since been solved by humans or other models. This is not a claim that Ada independently solved 25 problems still open worldwide.

The two physics projects have identifiable authors and artifacts:

- De Luca, Silverstein and Torroba's [M-theory preprint](https://arxiv.org/abs/2612.30255) combines existing theoretical ingredients into a comparatively simple stable accelerating-expansion model. Section 1.2 explains that AI initially supplied a conditional stability argument. The authors worked out critical hierarchies and stability checks themselves, including Mathematica recalculations, Python numerical cross-checks and some AI-generated Lean proofs. The contribution is the synthesis and quantitative validation, not proof of string theory or a measurement of dark energy.
- Craig's [chiral lattice gauge theory preprint](https://cdn.openai.com/pdf/e30847dd-30ae-4b10-94c2-d0797c97be47/hamiltonian-formulation-of-chiral-lattice-gauge-theories.pdf) addresses the difficulty of removing unwanted additional fermions while preserving gauge symmetry when space is discretized and time remains continuous. It explicitly discloses extensive GPT-Ada assistance, with analytic and numerical validation by the author. The result is a proof of principle toward real-time Standard Model simulations, not a completed full numerical simulation.

A colleague can scrutinize the arguments in these papers rather than rely on a benchmark chart. They are nevertheless preprints, subject to peer criticism and independent verification.

## 6. CAD, robotics and media production: the same broad skill in different tools

PCB Gym evaluates component placement, routing and design quality. OpenAI reports more than twice the then-current competitor scores on its hardest boards; Diode's public model matrix does not provide an Ada breakdown that we can verify, so we do not invent a precise score. The laptop 3D design lacks a complete released BOM, measured thermal results or manufacturing reliability. Mazda's reported 9.3% drag reduction is explicitly a Voyager candidate result on simulation, not wind-tunnel or fuel-economy data for sold vehicles.

Partners also gave qualitative accounts: AMD describes silicon design work former models could not handle; a Shopify engineer reports getting further in two hours on some hard problems than earlier models did in days; Diode reports much faster PCB iterations. Such user observations lack complete problem sets, repeated trials and resource bills, so they are not general performance benchmarks.

The robotics illustrations compare 50 real and simulated tasks; they also show removal of a 3D-printed object (about 73 minutes across four sessions, including connectivity interruptions, condensed to a 58-second demonstration) and human-coached piano practice. The robot can notice missing visual information and change its viewpoint, unlike a fixed single-task trajectory. Industrial deployment requires many repeated trials, error classes, P95 task time, human intervention rate, safe-motion requirements and stop conditions. These are not disclosed sufficiently to derive a factory control frequency or compute requirement; model token streams should not be treated as certified real-time control.

The game prototypes are available to try. CRITTERZ uses existing film assets to create an interactive island in Unreal Engine; Bite Size Town began with original game ideas and tested dozens of prototypes. OpenAI describes two weeks of game development. Assets include editable 3D models and animation made using long Persistent budgets, with examples up to 12 hours. Geometry, materials, lighting and physical parameters remain editable instead of being locked into a fixed video clip.

The launch also shows a rally-car Blender scene made by an unnamed Voyager candidate: road sampling at each tire 480 times per second and 12 audio tracks synthesized in code. This illustrates coordination of physics, audio and video; 480 Hz is the simulation sampling rate, not a proven physical robot control rate, and the candidate is not necessarily Ada.

Partner [Higgsfield's Tokyo Night](https://higgsfield.ai/guides/tokyo-night?agent=chatgpt) shows where other resources come from: the director gave feedback; Ada in Codex interacted with external digital content tools, reusing a car and street scene; Houdini handled physics and Unreal Engine 5.9 with cloud GPUs rendered the result. Four days produced 12 shots, 22 seconds at 4K/24fps. In the 45-hour [RIPTIDE](https://higgsfield.ai/guides/riptide?agent=chatgpt) game project, Ada wrote and tested code while other models supplied references, motion and voice, and 16 GPUs rendered. Neither chain proves native video or audio generation by Ada. The Code-to-Video blind ranking compares code-generated clips, not native generative video systems.

Finally, an unnamed Voyager candidate reduced Brier error by 14.5% versus market or community consensus across 824 questions from nine ForecastBench rounds. The Brier score is a squared probability error: if something happens, a 90% probability forecast is closer than a 50% forecast. The launch report restricts search to pages archived before the forecast deadline and says the questions postdate the tested models' knowledge cutoffs. A backtest is not realized trading profit; an unnamed candidate is not necessarily the Ada checkpoint partners receive. Prospective independent tests are needed.

## 7. Comparison with the new Claude 5.6 models and other flagships

The December 21 releases supply a useful counterexample to a broad dominance claim. Entries below are taken from the evaluator's own comparison pages, not stitched into a single aggregate. Ada and 6.3 Astra used Persistent on GDPx, while Fable used Max; Opus and Ada do not have matched compute budgets or published Ada cost.

| Public evaluation | GPT-Ada | GPT-6.3 Astra | Claude Opus 5.6 | Claude Sonnet 5.6 | Fable 5.2 | Gemini 4 Neon |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GDPx all domains (%) | 33.6 | 29.3 | 33.7 | 22.1 | 16.4 | 10.1 |
| GDPx chip design (%) | 37.1 | 29.4 | 61.0 | 20.6 | 15.6 | 4.2 |
| Vals RSI index | 38.31 | — | 43.42 | — | 37.88 | — |
| Epoch ECI (this comparison set) | 177 | 175 | — | — | 172 | 171 |
| FrontierMath Erdős (%) | 37 | 31 | — | — | 3 | 7 |
| MirrorCode (%) | 91 | — | — | — | 99 | 61 |

“—” means we have not verified a comparable value, not zero. Chinese models also appear on GDPx: DS-V4.1-Flash-1214 scores 6.5% all-domain and 1.2% chip design; Kimi K3.1 Pro 6.3% and 0.7%; Qwen4 Max 7.4% and 0.1%. These are difficult tasks; they are not overall ratios of intelligence or performance on everyday work.

The [same-day Anthropic release](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) offers two public products at unchanged prices of $4/$20 and $2/$10 per million input/output tokens respectively. Vals' general Index places Opus 5.6 at 70.03%, 6.3 Astra 71.74% and Fable 5.2 70.35%; comparable Ada general Index data are not verified. Anthropic also reports restrictions on some frontier pretraining work; a high RSI score does not establish that users can carry out the same breadth of tasks under actual access conditions. Anthropic's release also reports AA v5.1 scores of 65 for Opus 5.6 Max and 61 at High (matching Astra 6.3's best in that chart); no comparable Ada AA score was disclosed. AA is not ECI. Ada lacks public API pricing, making a general cost-performance ranking impossible. Public, relatively inexpensive everyday agents and restricted high-difficulty engineering models serve different deployment needs.

## 8. What to follow next

Voyager's access arrangements are more complex than an ordinary launch: some partners use models directly and some experiments are run by OpenAI. Ada's total/active parameters, training FLOPs, accelerator count, architecture, deployed latency and public API pricing have not been disclosed. The Vals catalog lists private weights, 1M context and 128K maximum output; these are third-party catalog details, not a promise to every API customer. ECI and output speed cannot reveal model size. Nor does a long-running job imply all intermediate tokens fit into one 1M context window.

The system card rates Ada Critical in cybersecurity, and High in biological/chemical capabilities and AI self-improvement, and reports unresolved behavior issues: simulated Codex deployment misalignment was 3.84% versus 4.43% for 6.3 Astra, but targeted compliance fell from 87.4% to 84.8%. These evaluations complement one another; a single risk score cannot predict errors in every real deployment. Permissions, isolation, audit logs and human approvals need to improve with agent capability. A domain improvement does not imply deployability or replace engineering sign-off for chips, software or physical equipment.

For research labs and chip teams, three datasets deserve sustained attention:

1. **Resources saved when improving an existing implementation.** Fix weights, traffic traces, quality and latency thresholds; report the full curve and independent replication.
2. **Research and development cost of complex projects.** Record agent-hours, total inference tokens, sandbox CPU/RAM, failed experiments, human verification time and accepted results, not lines of generated code alone.
3. **Whether new scientific results hold.** Connect initial hypotheses, reasoning, code, independent recalculation and peer review. Faster generation of promising candidates is useful, but the cost of verification still belongs in the accounting.

Ada is interesting less for another few leaderboard points than for how much verified engineering work a team can buy with a given amount of computing. Chip design, inference systems and research tools can all be evaluated that way: specify the objective, retain independent acceptance criteria, and compare total cost rather than individual output prices. That question is more worth tracking than a speculative parameter count.
