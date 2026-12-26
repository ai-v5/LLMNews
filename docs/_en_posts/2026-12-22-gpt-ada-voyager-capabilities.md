---
title: "GPT-Ada and Voyager: what the new model can actually do"
date: 2026-12-22T23:10:00+08:00
summary: "An evidence-led inventory of Ada's engineering, science and agentic capabilities, checked against independent evaluations and the new Claude 5.6 models."
section: explainer
label: "Frontier model"
tags: ["OpenAI","GPT-Ada","AI engineering","Inference","RSI"]
demo: false
permalink: /en/2026/12/22/gpt-ada-voyager-capabilities/
translated_on: '2026-12-26'
source_sha256: 925960b0d1482453c03cb763019d5440202aca18e836d1ef79ed357bbde1455a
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
editorial_version: v2
last_modified_at: '2026-12-26'
---

GPT-Ada has already entered chip design, inference engineering and scientific research, with substantial early evidence and sharply different limits in each field. By the evening of December 22, 2026, OpenAI had released its first engineering and science results, alongside partial evaluations from SemiAnalysis, Epoch AI and Vals AI. Ada is Voyager's first model available to selected partners, with no general public API launch; separate its results from unnamed Voyager candidates and the Claude 5.6 models released that day.

## 1. Ada's results span processor design to research mathematics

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

Rankings use the December 22 snapshot of the launch material, system card, evaluator and partner pages cited below and will change as new results arrive. Performance figures come from those accounts without independent replication here; returns on an identical purchased accelerator remain to be established.

## 2. Chip design and inference enter engineering validation

### 2.1 The estimated 5× CPU throughput comes from specification-driven RTL

Many earlier AI-assisted chip tools helped engineers write local code, search parameters and debug. Here the model got performance, area and functionality constraints and determined the microarchitecture itself, constructing a 64-bit out-of-order processor supporting RV64GC against a common reference. EDA tools estimated its area and frequency, Spike supplied reference instruction behavior, and held-out workloads tested performance. The release also shows Linux booting and a memory test.

Measure constraint pass rate before conditional performance: a spectacular single working design out of a hundred would be a poor basis for production. Ada's 90% pass rate at maximum effort matters more than an isolated best sample, but full attempt counts, physical sign-off, process and power details, and manufacturing validation remain undisclosed, so the 5× estimate still awaits fabrication. Estimated throughput follows:

`instructions/s = simulated IPC × estimated frequency`

For passing designs the average was 5.0× the reference for Ada, 6.3 Astra achieved 2.1× and 6.2 Astra 1.6×. The ratio between the first two is about 2.38, excluding failures; matched-budget productivity remains unknown.

The [GDPx chip-design leaderboard](https://gdpx.semianalysis.com/?domain=chip-design) extends the evidence to tasks involving existing designs, layout, area and power constraints; its 37.1% domain score measures task performance rather than a 37.1% PPA improvement. Since OpenAI's comparison with Fable 5.2, the new Opus 5.6 has reached 61.0% at our check: the date puts Ada's supposed undisputed lead in perspective.

### 2.2 Compare useful token throughput at fixed user speed

An OpenAI engineer gave Codex real hardware and an optimization objective; Ada mobilized multiple agents to test code, write GPU kernels and adjust scheduling. [Two SemiAnalysis AgentX 1.0 previews](https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-mi355x-gpt-ada) report performance serving the same Kimi K3.1 Pro 2.8T. Ada optimized the systems; its own MFU remains undisclosed.

| Ada-optimized system | Reference implementation | Fixed user generation rate | Performance per TCO ratio |
| --- | --- | --- | --- |
| MI355X | Best public MI355X | 150 tok/s/user | 1.99× |
| MI355X | Best public GB300 NVL72 | 571 tok/s/user | 2.09× |
| GB300 NVL72 | Best public Vera Rubin NVL72 | 400 tok/s/user | 1.98× |
| GB300 NVL72 | Best public Vera Rubin NVL72 | 500 tok/s/user | 2.10× |

Fixing the generation rate users actually experience and accounting for hardware expense makes these results more useful than an isolated 10× kernel claim. Each row has its own reference and speed, which prevents multiplying the four ratios, while changes in prices, acquisition dates, concurrency and software versions may affect the comparison. The [GB300 results](https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-gb300-gpt-ada) carry the Preview label too.

In OpenAI's capacity scenario, the hardware budget for the same traffic at a chosen target speed drops from $100 million to $28 million, a 72% reduction or about a 3.57× improvement in output per hardware dollar. The illustration is distinct from the 2.09 or 2.10 ratios and has no customer invoice behind it. Costs of Ada's development tokens, experiment GPU-hours, migration and operation remain unreported.

A stronger acceptance test starts with fixed weights, precision, traffic distribution and quality rules; sweep concurrency and context length, record TTFT, TPOT P95/P99, successful requests, useful throughput, energy, GPU-hours and recovery costs at each operating point. Price every million accepted output tokens or every successful task. Exact MFU, HBM or RDMA utilization remain out of reach from the published curves alone, with the contributing kernels, scheduling, precision and parallel configurations incompletely disclosed.

## 3. 375,000 lines in two days required a parallel resource pool

jillclimb offers something rare: inspectable code. OpenAI's previous JS environment reportedly had roughly 100:1 waiting to active instances; the new project needed both constrained, secure in-process execution and snapshots that can suspend and resume computation, letting maintenance and scheduling avoid reconstructing work from scratch.

The [public repository](https://github.com/openai/jillclimb) relies on safe Rust, restricted dependencies and host control of I/O, time, randomness and execution resources. It explicitly identifies the work as experimental, with full interpreter security still requiring an audit beyond language-level safety. The reported denominators are especially valuable:

| Item | Reported magnitude of the two-day effort |
| --- | --- |
| Human specifications and feedback | Over 98% conformance: 88 messages, 2,130 words; all presented outputs: 178 messages, 4,157 words |
| Code scale | Over 375,000 non-empty lines of code and tests |
| Parallelism and accumulated work | About 70 concurrent agents; over 3,000 agent-hours |
| Sandbox CPU | Average about 270 CPUs; over 12,000 vCPU-hours |
| Sandbox memory | Concurrent average over 1 TiB; nearly 50,000 RAM-GiB-hours |
| Selected tests | 99,162; about 97% after 9.5 hours, about 98% at 45.5 hours (earlier estimates), 100% in the final chart (multiple models) |

Spread the reported work over 48 hours: 3,000 agent-hours gives approximately 62.5 continuously active agents, 12,000 vCPU-hours comes to 250 continuously allocated vCPUs, and 50,000 RAM-GiB-hours represents about 1,042 GiB of mean memory. These rough magnitudes agree with the approximate concurrent-resource figures from the release, excluding model inference GPUs and measuring allocation rather than busy CPU time.

Only the calendar was compressed; the work consumed far more than two person-days. At 9.5 hours the estimated selected-test pass rate was already about 97%, then took another 36 hours to gain roughly one point. Edge cases, compatibility and regressions tend to dominate the remaining effort, and the 100% final chart combines contributions from multiple models.

![Workflow from a long-horizon goal to an accepted result]({{ '/assets/en/gpt-ada-engineering-loop.svg' | relative_url }})

This diagram describes the engineering relationships visible in the public projects; OpenAI has not released the corresponding internal scheduling architecture. Inference, CPU sandboxes, compilers, GPU benchmarks and acceptance all constrain throughput, so doubling agents with unchanged independent test and reviewer capacity may fail to halve elapsed time. An upper bound in the appropriate units is:

`accepted experiments/hour ≤ min(R_model, R_sandbox, R_validation)`

Express all three rates as experiments/hour and account for failed attempts and retries; at dozens of concurrent agents, CPU, memory, disk and build caches become architectural constraints in their own right.

## 4. Research improvements vary by task

Several tasks in the system card allow meaningful side-by-side comparison, with each row defining its own metric and resource budget:

| Internal task | GPT-6.3 Astra | Ada | Metric and conditions |
| --- | ---: | ---: | --- |
| Research Debugging | 82.58% | 85.90% | Mean rubric credit for diagnosing failed experiments |
| KernelGen 1P | 90.04% | 95.19% | Combined correctness and speed rubric for first-party hardware |
| NanoGPT | 89.43% | 94.63% | Small-model training time saved; two development hours, one H100 |
| PostTrainBench Lite | 73.22% | 84.35% | 12 tasks, five hours on one H100, four attempts each; fraction of base-to-instruct gap closed |
| MLE-Bench Revised | 97.54 | 97.33 | Mean reference percentile across 72 competitions; Ada Persistent versus Astra's best fixed effort |

For NanoGPT, normalize training time to 100; Astra leaves 10.57, Ada 5.37, and the ratio of those reported mean residuals comes to 1.97. Subtraction of the saved percentages would give a quite different quantity. The scoped small-model experiment says little on its own about ten-thousand-accelerator-cluster MFU or frontier foundation-model retraining costs.

With matched reasoning budgets, Research Execution gives Ada 0.58 against 6.2 Astra's 0.48; it improves execution of defined jobs yet still fails some sequential multi-step tasks and occasionally mismatches reference behavior. OpenAI's assessment after the stronger-than-earlier-model pretraining research extrapolation tests is that Ada remains unable to autonomously pretrain a frontier model; more research operations can be automated, but researchers still hold full program accountability.

[Vals AI](https://www.vals.ai/models/openai_gpt-ada) measures four RSI tasks: language model training, compression, post-training and evaluation harness construction. Ada scores 38.31, 6.2 Astra 29.01 and Fable 5.2 37.88, with 50% calibrated to humans on each task rather than an AGI threshold. Vals gives Ada 54.10% for compression and 59.63% for LM training, both surpassing 6.2 Astra’s best 24-hour development result in under four hours. New Opus 5.6 reached 43.42 that day on its [evaluation page](https://www.vals.ai/models/anthropic_claude-opus-5-6). Use these scores as one measure of research productivity; showing unlimited self-improvement would take a different test.

## 5. Formal solutions and identifiable physics artifacts

Epoch AI's public ECI estimates place Ada at 177, 6.3 Astra at 175, Fable 5.2 at 172 and Gemini 4 Neon at 171; the prerelease estimate was 178 before the additional evaluations. Including internal tests, OpenAI's own OECI v1.3 gives Ada 176.9 and Astra 174.6, a 2.3 difference (90% paired interval 1.3–3.1), on a separate index that should be kept distinct.

From the 68-question Erdős set Ada returned 25 Lean solutions on a $300 per-problem budget, compared with seven previously from 6.2 Astra. Best scores on Epoch's public model pages round to 37% Ada, 31% 6.3 Astra, 3% Fable 5.2 and 7% Neon. Formal problem statements and verifiers offer more solid evidence than many multiple-choice sets; these were open as of August 2026, and other models or humans have since solved some, so the figures cover the test set rather than establishing autonomous resolution of 25 still-open world problems.

The physics examples leave tangible papers with identifiable authors:

- De Luca, Silverstein and Torroba's [M-theory preprint](https://arxiv.org/abs/2612.30255) assembles existing theoretical components into a comparatively simple stable model of accelerating expansion. Section 1.2 describes the conditional stability argument AI initially supplied, followed by the authors' derivation of critical hierarchies and stability checks, Mathematica recalculation, numerical Python cross-checks and some AI-generated Lean proofs. Synthesis and quantitative validation are the contributions here, leaving string theory itself unproved and dark energy measurements outside its scope.
- Craig's [chiral lattice gauge theory preprint](https://cdn.openai.com/pdf/e30847dd-30ae-4b10-94c2-d0797c97be47/hamiltonian-formulation-of-chiral-lattice-gauge-theories.pdf) tackles removing unwanted additional fermions while keeping gauge symmetry when space is discrete and time continuous. Craig discloses extensive GPT-Ada assistance and validates analytically and numerically, offering a proof of principle for real-time Standard Model simulations; a full numerical simulation remains outstanding.

Benchmarks can only hint at scientific usefulness; these authors leave arguments for colleagues to interrogate and reproduce. Peer criticism and independent verification still lie ahead for both preprints.

## 6. CAD, robots and creative production all draw on external tools

PCB Gym judges component placement, routing and design quality. OpenAI reports over twice the then-current competitors' scores on the hardest boards, with no precise Ada breakdown verifiable in public Diode results; the laptop 3D design also lacks a published complete BOM, measured thermals and manufacturing reliability. Mazda's 9.3% reported drag reduction is explicitly a Voyager candidate's simulation result, with sold-vehicle wind-tunnel and fuel-economy figures outside the evidence.

AMD says it can now take on some silicon design work that earlier models struggled with, a Shopify engineer says two hours on certain hard problems yielded more progress than days with old models. Diode describes distinctly faster PCB iterations. These are partner experiences without full question sets, replicates or resource bills for a generalized comparison.

Robotics evidence includes 50 simulated and real tasks, retrieval of a 3D-printed object (about 73 minutes over four sessions including connection interruptions, compressed into a 58-second video) and piano practice corrected by human coaching. A robot noticing incomplete visual information and changing its viewpoint expands beyond simple fixed single-task trajectories. Industrial planners need repeated trials, error classes, P95 task time, human intervention rates, safe-motion rules and stop conditions. These details remain insufficient to set factory control frequency or sizing, and token-stream outputs require certification before assuming real-time control responsibility.

The playable prototypes reveal two quite different production paths: CRITTERZ repurposes film assets in Unreal Engine to generate an interactive island, while Bite Size Town starts with original game concepts and tests dozens of prototypes. OpenAI frames both as two weeks of game development, including work on editable 3D models and animation using long Persistent sessions of up to 12 hours. Geometry, materials, lighting and physical settings are still editable, whereas a fixed video clip locks in those choices.

A separate Blender rally-car scene from an unnamed Voyager candidate samples roads at each tire 480 times per second, and code synthesizes 12 audio tracks. Coordinated audio, video and physics are on display; 480 Hz measures simulation sampling. Physical robot control rate remains unverified, and the candidate's identity may differ from Ada.

Partner [Higgsfield's Tokyo Night](https://higgsfield.ai/guides/tokyo-night?agent=chatgpt) shows exactly how other resources contribute: the director supplied feedback; Ada in Codex reused a car and street scene using external digital content tools; Houdini handled the physics, with Unreal Engine 5.9 and cloud GPUs rendering 12 shots over four days, yielding 22 seconds at 4K/24fps. The 45-hour [RIPTIDE](https://higgsfield.ai/guides/riptide?agent=chatgpt) game involved Ada writing and testing code, other models providing motion, voice and references, and 16 GPUs rendering. These are tool-driven productions that leave native video and audio generation unestablished. The Code-to-Video blind ranking itself measures code-rendered clips.

Forecasting supplies another distinct result: an unnamed Voyager candidate reduced Brier error by 14.5% relative to market or community consensus over 824 questions from nine ForecastBench rounds. Brier score squares probability error, so for an event that happens a 90% forecast beats 50%. The published backtest restricts search to archives predating deadlines and says the questions also postdate the models' knowledge cutoffs; prospective independent trials still must establish realized performance or trading profit, and the unspecified candidate may differ from Ada as supplied to partners.

## 7. Claude 5.6 overtakes Ada on several difficult measures

The December 21 launches show why broad superiority claims are premature. The scores in the table come directly from each evaluator's comparison pages. On GDPx, Ada and 6.3 Astra used Persistent, Fable used Max, while Opus and Ada's compute budgets are unmatched and Ada's costs are unavailable.

| Public evaluation | GPT-Ada | GPT-6.3 Astra | Claude Opus 5.6 | Claude Sonnet 5.6 | Fable 5.2 | Gemini 4 Neon |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GDPx all domains (%) | 33.6 | 29.3 | 33.7 | 22.1 | 16.4 | 10.1 |
| GDPx chip design (%) | 37.1 | 29.4 | 61.0 | 20.6 | 15.6 | 4.2 |
| Vals RSI index | 38.31 | — | 43.42 | — | 37.88 | — |
| Epoch ECI (this comparison set) | 177 | 175 | — | — | 172 | 171 |
| FrontierMath Erdős (%) | 37 | 31 | — | — | 3 | 7 |
| MirrorCode (%) | 91 | — | — | — | 99 | 61 |

“—” denotes an unverified comparable score; actual zeros would appear numerically. GDPx includes Chinese models as well: DS-V4.1-Flash-1214 all-domain 6.5% and chip design 1.2%, Kimi K3.1 Pro 6.3% and 0.7%, Qwen4 Max 7.4% and 0.1%. This difficult task set has a distinct scope. It is insufficient to determine broad intelligence ratios or everyday work performance.

The [same-day Anthropic release](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) introduces public products with unchanged input/output prices of $4/$20 and $2/$10 per million tokens. The Vals general Index scores Opus 5.6 70.03%, 6.3 Astra 71.74% and Fable 5.2 70.35%, and no comparable general Ada index score has been verified. Anthropic reports restrictions on some frontier pretraining work, so high RSI scores leave the range of permitted user workloads uncertain. The release also gives AA v5.1 scores of 65 for Opus 5.6 Max and 61 at High (the chart's same best Astra 6.3 score), without a comparable Ada result; this is a different index from ECI. General cost-performance cannot yet be calculated without Ada public pricing. Public everyday agents that are relatively inexpensive serve a different purpose from restricted engineering models for especially hard tasks.

## 8. Track resource bills and independently verified work

Some Voyager partners access the models directly while OpenAI performs certain other experiments on their behalf; arrangements go beyond ordinary model access. Ada's total/active parameters, training FLOPs, accelerator count, architecture, deployment latency and public API price remain undisclosed, and ECI and output speed are insufficient to establish size. The Vals third-party catalog says private weights, 1M context and 128K maximum output, with no universal API specification commitment. Long jobs may generate more intermediate tokens than fit in a single 1M window.

Ada's system card rates cybersecurity Critical, biological/chemical capabilities and AI self-improvement High, and documents persistent behavioral problems: simulated Codex deployment misalignment at 3.84% against 4.43% for 6.3 Astra, alongside declining targeted compliance, from 87.4% to 84.8%. Complementary assessments give different signals about behavior, and no individual score predicts error rates across real-world workloads. Strengthen permissions, isolation, audit logs and human approvals alongside agent capability; keep separate deployment qualification and engineering sign-off for chips, software and physical equipment.

Three sustained measurements would be particularly valuable to research labs and chip teams:

1. Resources saved in improving current implementations: fixed weights, traces, quality and latency thresholds, with full curves and independent replication.
2. Complex R&D costs: agent-hours and total inference tokens, sandbox CPU/RAM, failed experiments, human validation time and acceptance data, so code line counts represent only one entry.
3. Confidence in new scientific results: connect hypotheses, derivations, code, independent recalculation and peer review. Generating candidate ideas faster helps, and verification costs still need an entry in the ledger.

For Ada, the interesting question goes beyond another few leaderboard points or a speculative parameter count: how much validated engineering work will a fixed amount of computing buy? Chip design, inference systems and research tools can all use the same test, with clear objectives, independent acceptance criteria and a total-cost comparison per accepted result.
