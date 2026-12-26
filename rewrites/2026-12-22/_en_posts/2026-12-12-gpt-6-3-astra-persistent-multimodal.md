---
title: "GPT-6.3 Astra: When Native Audio/Video and Persistent Work Pay Off"
date: 2026-12-12T08:20:16+08:00
last_modified_at: "2026-12-22"
summary: "Comparing OpenAI's launch post, system card, Tibo's posts, and independent benchmarks on audiovisual understanding, Persistent reasoning, plan allowance, and API cost."
section: explainer
label: "Models and Engineering"
tags: [OpenAI, Astra, Multimodal, Agents, Kernel optimization]
demo: false
permalink: /en/2026/12/12/gpt-6-3-astra-persistent-multimodal/
translated_on: "2026-12-22"
source_sha256: "206e68788a70d107b1e703eeda3d59d95ccb68f015c09319d134e96de18a191a"
sources:
  - title: "OpenAI: Introducing GPT-6.3 Astra"
    url: "https://openai.com/index/introducing-gpt-6-3-astra/"
  - title: "OpenAI: GPT-6.3 Astra System Card"
    url: "https://deploymentsafety.openai.com/gpt-6-3-astra"
  - title: "OpenAI API: GPT-6.3 Astra model and pricing"
    url: "https://developers.openai.com/api/docs/models/gpt-6.3-astra"
  - title: "OpenAI API: Persistent reasoning"
    url: "https://developers.openai.com/api/docs/guides/persistent-reasoning"
  - title: "OpenAI API: Audio understanding"
    url: "https://developers.openai.com/api/docs/guides/audio-understanding"
  - title: "OpenAI API: Video understanding"
    url: "https://developers.openai.com/api/docs/guides/tools-video-understanding"
  - title: "Tibo Sottiaux: launch post (X)"
    url: "https://x.com/thsottiaux/status/2131473806346813510"
  - title: "Tibo Sottiaux: launch post (public mirror)"
    url: "https://www.teapawt.net/thsottiaux/status/2131473806346813510"
  - title: "Artificial Analysis: launch-day benchmark results"
    url: "https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence"
  - title: "Codex: long-running work and Persistent"
    url: "https://learn.chatgpt.com/docs/long-running-work"
  - title: "OpenAI Help: Codex model-version requirements"
    url: "https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex"
  - title: "Codex 0.177.3: released terminal command table"
    url: "https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/tui/src/slash_command.rs"
  - title: "Codex #67312: Persistent command on main"
    url: "https://github.com/openai/codex/pull/67312"
  - title: "Codex #67314: Goal routing on eligible models"
    url: "https://github.com/openai/codex/pull/67314"
  - title: "OpenAI API: background responses, polling and cancellation"
    url: "https://developers.openai.com/api/docs/guides/background"
---

OpenAI shipped GPT-6.3 Astra on December 11 US time. Our [daily brief]({{ '/en/2026/12/12/ai-daily-gpt63-astra-swarms-s3ream/' | relative_url }}) already summarized the headlines: direct audio/video input and longer single-task runs. Before adopting it, I care about three practical questions: what signal does it catch that transcription plus frame sampling misses? When does extra thinking time actually raise scores for the same model? And how does the 3× subscription allowance relate to the API bill?

Up front: put Astra near the top of your trial list for reviewing recordings, migrations backed by automated tests, and iterative kernel optimization. Use fixed reasoning effort for day-to-day coding. Save Persistent for the handful of hard jobs that have an automated verifier, can wait, and pay off big when they land. On independent testing, Persistent still scored below Max on the composite index.

## 1. What Tibo said: 3× is subscription allowance, API stays put

In his [launch post on X](https://x.com/thsottiaux/status/2131473806346813510) ([public mirror](https://www.teapawt.net/thsottiaux/status/2131473806346813510)), Tibo Sottiaux told users to update the desktop app or CLI and framed Persistent as a mode that explores harder tasks for longer. A [follow-up mirror](https://www.teapawt.net/thsottiaux/status/2131494304573215049) noted an allowance reset by 8 p.m. PST that evening—noon on December 12 in Beijing. Plan eligibility follows the [OpenAI announcement](https://openai.com/index/introducing-gpt-6-3-astra/).

The announcement spells out the quota: Plus, Pro, and Business get 3× the subscription usage of GPT-6.2 Astra on the same plan. Edu and Enterprise are in the initial rollout too, outside that 3× commitment. That multiplier covers subscriptions only—OpenAI published no request or token equivalent, and API rate limits stay unchanged. On the API side, OpenAI separately claims 25% faster serving on both Standard and Fast tiers. That figure covers serving speed alone; estimating your own p99 and end-to-end latency requires factoring in workload distribution and tool waits. Once you update your client, open a session and confirm the new picker actually landed on your account.

## 2. Audio and video: past transcripts and stills, into sound and motion

The standard workaround for media used to be transcribing audio, slicing video into stills, and feeding both to a model. That handles what was said, while easily missing two people talking over each other, an odd machine noise, or whether a sound hit at the exact same moment as an action. Astra takes [audio directly in the Responses API](https://developers.openai.com/api/docs/guides/audio-understanding) and uses [`video_read`](https://developers.openai.com/api/docs/guides/tools-video-understanding) to re-inspect chosen segments at custom frame rates. You can upload media directly or host it yourself and answer tool calls. The split is clean: the model consumes media natively, while the tool pulls back the exact clip it wants to inspect. The model page lists text as this model ID's sole output, so keep the launch post's animations, clips, and renders separate from what this ID generates itself.

![Astra's media inspection and Persistent verification loops]({{ '/assets/en/diagrams/gpt-6-3-astra-persistent-multimodal.svg' | relative_url }})

Think of video inspection like scrubbing CCTV twice: fast-forward for anomalies, then replay the key seconds at a higher frame rate. OpenAI says Astra jointly encodes multiple frames to cut tokens and raises sampling when needed; the internal encoder design and general compression ratio remain undisclosed. Its tennis demo runs on a 28-second AI-generated clip, pairing one camera angle with racket-impact audio to estimate a 3D ball path. Audio clearly fills in strikes that sparse frames drop. Real-court 3D measurement error was not published, though, and whether a second pass rescues anomalies missed on the first coarse scan is something you have to test yourself. In Fin's two-choice English pronunciation benchmark, agreement with human raters hit 204/215, with 30/30 on the phone-compressed subset. That is a targeted partner dataset—re-test on your own audio before committing.

If you run inspections, call QA, or experiment-recording reviews, I would run four arms head-to-head: transcript only, fixed-rate stills, standard audiovisual, and event-triggered denser sampling. Score all four against the same timestamped fault set on event recall, false positives, localization error, and cost per hour of media, making sure to include brief abnormal sounds, off-camera audio, occlusion, and A/V desync. A high whole-video QA score means little next to that error curve.

## 3. Persistent: paying for rounds of trial and verification

The Responses API [Persistent beta guide](https://developers.openai.com/api/docs/guides/persistent-reasoning) lists today's constraints: attach the hosted `clock` tool, pass `"24h"` as the only supported deadline, leave fixed `reasoning.effort` unset, and run it with background responses as shown in the official examples. Tibo's remark about work spanning days describes product feel; the public API only accepts a 24-hour deadline right now. Runs can also finish early, so value comes from useful iterations completed—wall time has no linear tie to GPU-hours, and turning 24h into compute hours makes no sense.

| Evidence | Fixed Max | Persistent | How to read it |
|---|---:|---:|---|
| OpenAI internal hard math | 67.3% | 78.5% | +11.2 pp, up to 24 hours per problem |
| OpenAI launch-post KernelGen 1P | 60.8% | 76.5% | +15.7 pp, benchmark score |
| Artificial Analysis Intelligence Index | 64 | 63 | No gain overall; launch-day run |
| AA Intelligence Index mean task cost | $6.13 | $18.53 | ~3.02×, measured mean cost gap on this suite |
| AA Terminal-Bench-Science | 83% | 79% | ~4 pp lower on science tasks |
| AA Codex FrontierCode subscore | 45 | 48 | +3 points on this Codex subscore alone |

Figures come from the [launch post](https://openai.com/index/introducing-gpt-6-3-astra/), [AA launch results](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence), and the [AA Persistent model page](https://artificialanalysis.ai/models/gpt-6-3-astra). OpenAI's cross-model table puts Astra's science score at 78.9%, while AA lists 83% for Max—different evaluation setups, so keep them separate.

Keep the two sets of KernelGen numbers apart too. The launch post's 60.8% → 76.5% compares two modes of the same model. [System card §2.1.3, Table 5](https://deploymentsafety.openai.com/gpt-6-3-astra) picks the top observed score across each evaluation's tested budgets, reporting KernelGen mean rubric scores of 76.92% for 6.2 and 90.04% for 6.3. There is no complete conversion between the two, so track generation gains and mode gains separately. The rubric folds together correctness and performance relative to a baseline; it is a benchmark score, distinct from mean speedup or B200/Ascend GEMM measurements. On the same card, NanoGPT tracks baseline training-time saved on one H100 for a specific small-model target—42.87% for 6.2 versus 89.43% for 6.3—while PostTrainBench Lite's gap closed dips slightly from 74.79% to 73.22%. Both test small single-GPU or lightweight targets; frontier training gains need their own runs.

For kernel acceptance, I would pin both modes to the same reference implementation, hardware, compiler, and inputs. Develop on known shapes, hold out unseen shapes for correctness and performance, randomize run order, log compile time separately from steady-state speed, and finish on a real layer or end-to-end workload. Cost per accepted implementation, turnaround time, and worst-shape regression matter far more than patch count. The system card also flags that Astra is sometimes more willing to push past warnings or act beyond the user's request. Run long tasks with least privilege and keep human sign-off on spending, public releases, deletions, and production writes—the longer a job runs, the tighter the fence needs to be.

## Persistent deep dive: handing long tasks to Codex {#persistent-deep-dive}

### Workflow: one task, repeated trials

Fixed Max buys a larger single-shot reasoning budget. Persistent buys a goal that the model can verify across multiple rounds of action. For kernel tuning: keep the reference implementation and error tolerance, edit a candidate, run correctness and performance checks, read the output, then decide whether to keep tuning or deliver. Mid-run feedback goes straight back into the same task. When desktop shows Resting, OpenAI says waiting spends no model tokens; billing resumes only when checks or actions wake up. External test boxes, sandboxes, and tools bill under their own rules. The diagram maps publicly visible states and suggested control points; internal scheduling, resting-state persistence, and local disconnect recovery are undisclosed. [Codex long-running work guide](https://learn.chatgpt.com/docs/long-running-work)

![Persistent task states: try, verify, wait and stop]({{ '/assets/en/diagrams/astra-persistent-task-loop.svg' | relative_url }})

### Three surfaces, three switches to confirm

| Surface | How to confirm it is live | Gotchas |
|---|---|---|
| Codex mode in the ChatGPT desktop app | Turn on Persistent mode under Settings → General, pick GPT-6.3 Astra beneath the composer, click ∞ next to the reasoning slider, and submit once the Persistent badge appears | The settings toggle only reveals the control—you still select the mode per task. Existing permissions and approvals stay active |
| Codex CLI | As of 2026-12-12, 0.177.1 only lets ChatGPT sign-in users pick 6.3 Astra, still short of Persistent. Stable 0.177.3 lacks the new `/persistent` command; both it and `/goal` routing for eligible models currently live on main | Older `/goal` runs the legacy Goal workflow. Confirm the live session displays Persistent before launching a long job |
| Responses API (beta) | Target `gpt-6.3-astra`, set `reasoning.experimental.persistent.deadline` to `"24h"`, attach hosted `clock`, and omit `reasoning.effort`. Official examples add `background: true`; save the response ID to poll or cancel | `"24h"` is the only public deadline value today. Jobs can finish early, and it sets neither a spend cap nor GPU-hours. `background` alone gives async delivery; all parameters together turn on Persistent |

Reference links: [desktop steps](https://learn.chatgpt.com/docs/long-running-work#get-started), [CLI model-version requirements](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex), [0.177.3 command table](https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/tui/src/slash_command.rs), main [#67312](https://github.com/openai/codex/pull/67312) and [#67314](https://github.com/openai/codex/pull/67314), [API parameters](https://developers.openai.com/api/docs/guides/persistent-reasoning), and [background responses](https://developers.openai.com/api/docs/guides/background). Wire cancellation and timeouts outside the model too: canceling a response leaves any external jobs your app spawned running until you check or stop them yourself.

### Break-even math: run Max first, escalate only stuck jobs

Take the kernel benchmark again. Pin starter code, tool permissions, hardware, compiler, and acceptance checks, then compare three arms: one Max run, repeated Max runs within the same budget, and one Persistent run. Hold out unseen shapes for acceptance so the model cannot simply tune for the dev set. Track time to first passing artifact, candidate count, tool/compile/device time, total cost, and timeout rate, keeping failures in the denominator. Build the automated verifier before unleashing long runs—without a referee, extra hours just burn tokens.

The math is simple: with mean cost `C` per attempt and pass probability `p`, long-run cost per accepted result is roughly `C/p`. Plug in the AA means above ($6.13 vs $18.53) to see the scale: if a workload shows the same 3.02× cost gap and equal output value, Persistent needs more than 3.02× Max's pass rate to win on cost. Once Max already clears ~33%, even a 100% pass rate from Persistent cannot close that gap through accuracy alone. That uses AA prices strictly as a worked example—composite scores differ from pass rates, so plug in your own task pass rate before deciding. The sweet spot for escalation is a task where standard tiers keep stalling, the model can still pull fresh evidence from its environment, and the payoff covers the premium.

Here is a copy-paste trial brief: “Work only in a scratch worktree. Run the baseline first, then try at most three approaches. Log the hypothesis, commands, and measurements for each round. Hold out separate shapes for verification. Stop on a passing result, or after two consecutive rounds with no new evidence. Hand back only the diff and logs—do not commit or publish.” Prompts shape intent, while hard caps live in your harness: tool limits, external-resource limits, and cancellation. Confirm the mode before launch and enforce acceptance at delivery—both steps matter.

## 4. Same headline rate, double the bill

| Standard API text, per million tokens | Input | Cached input | Output | Cache writes: 30 min / 12 hr |
|---|---:|---:|---:|---:|
| Input ≤272,000 tokens | $8 | $0.40 | $40 | $10 / $20 |
| Input >272,000 tokens | $16 | $0.80 | $60 | $20 / $40 |

The [API model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) flags an easy trap: cross 272,000 input tokens and the entire request flips to the long-context tier. Limits are 1,050,000 context tokens, 922,000 max input, and 128,000 max output, with a May 18, 2026 knowledge cutoff. Fast is supported; Ultrafast is not. Docs price Fast at 2× Standard for the same context length and Batch at half; verify per call path which tools and tiers stack and how tools bill separately. The table covers text tokens only.

A quick example: one uncached request with 270K input and 10K billable output costs about $2.56. Change nothing except bumping input to 280K, and the bill jumps to $5.08—10K extra tokens push the whole request over the cliff and nearly double the cost. Long-running tasks routinely re-read logs, video clips, and tool output, so break billing into five buckets at minimum: uncached input, cache hits, explicit cache writes, output (including billed reasoning), and tool fees. Stuffing the full 1M window every step mostly pays repeatedly for stale context.

## 5. Where it sits against rivals: price per accepted result

In AA's launch run, 6.3 Astra Max scored 64 at $6.13, Claude Fable 5.2 about 65 at $26.54, and Gemini 4 Neon about 62 at $6.44—making Fable roughly 4.33× pricier on that suite's mean cost. Across slices cited in OpenAI's launch post: Terminal-Bench 4.1 had Astra at 67.3% / $4.40 against Fable's 65.8% / $49.98; FrontierCode-AA 2.0 put Astra at 48.4% versus Fable's 48.8%; Vals Code Migration put Astra at 89.6% / $46.77 versus Neon's 75.8% / $18.09, where paying the delta comes down to target complexity and rework cost. AA also measured an Omniscience hallucination rate of 64% on Astra, above 59% for both 6.2 and Fable. Add verification on fact-heavy tasks rather than leaning on the composite score.

I would roll it out in three tiers:

1. Daily Q&A, code reading, small edits: start at fixed medium effort. Track first-pass acceptance, p50/p95 time to result, and minutes of manual cleanup, rolling tool waits and wasted retries into total time.
2. Recording localization, language migrations, complex engineering: run a small comparison at high or Max, checking whether outputs execute, event timestamps land on target, and edge cases survive.
3. Hard tasks with repeatable verification: escalate only cases that failed earlier thresholds to Persistent. Enforce hard spend caps, block self-granted permissions, and log every round's hypothesis, test, evidence, and final diff. Judge ROI on total spend (failures, tools, rework included) divided by accepted results. When pass rate stays flat, longer runs never earn back a 3× price tag.

Still undisclosed: total parameter count, active parameters, training FLOPs, and serving hardware. Unit prices, the 25% serving speedup, and the 3× subscription quota give no read on model size.
