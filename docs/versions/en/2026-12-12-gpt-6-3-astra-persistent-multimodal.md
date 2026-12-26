---
title: "GPT-6.3 Astra: When Native Media and Longer Reasoning Are Worth It"
date: 2026-12-12T08:20:16+08:00
last_modified_at: "2026-12-12"
summary: "The launch post, system card, Tibo's comments and independent benchmarks tell different stories about media perception, long-running work, allowance and cost."
section: explainer
label: "Models and Engineering"
tags: [OpenAI, Astra, Multimodal, Agents, Kernel optimization]
demo: false
permalink: /en/2026/12/12/gpt-6-3-astra-persistent-multimodal/v1/
translated_on: "2026-12-12"
source_sha256: 54f7b4204860609bec63109ed36dce7c6a9c768b959a02c24cfedfd2bed8f248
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
layout: post
lang: en
version_of: /en/2026/12/12/gpt-6-3-astra-persistent-multimodal/
alternate: /2026/12/12/gpt-6-3-astra-persistent-multimodal/v1/
---

OpenAI released GPT-6.3 Astra on December 11 in the US. Our [daily brief]({{ '/en/2026/12/12/ai-daily-gpt63-astra-swarms-s3ream/' | relative_url }}) covered its ability to reason directly about audio and video and work longer on a task. This article asks three practical questions: **What evidence can the model see that earlier workflows lost? When does extra time help the same model? What does the 3× subscription allowance have to do with the API bill?**

The practical recommendation: try Astra early for reviewing recordings, migrations with automated tests, and kernel optimization with a repeatable benchmark. Start ordinary development with fixed effort. Save Persistent for a small number of valuable tasks where you can wait and have a way to verify success. In independent testing, it did not beat Max on the overall index.

## 1. What Tibo said: 3× is a subscription allowance

In his [launch post on X](https://x.com/thsottiaux/status/2131473806346813510) ([public mirror](https://www.teapawt.net/thsottiaux/status/2131473806346813510)), Tibo Sottiaux advised people to update the desktop app or CLI and described Persistent as a way to explore difficult tasks longer. A [mirrored follow-up](https://www.teapawt.net/thsottiaux/status/2131494304573215049) mentioned an allowance reset by 8 p.m. PST, noon on December 12 in Beijing. That was a stated plan, not a per-account verification. The launch post was checked against its public mirror; the [official announcement](https://openai.com/index/introducing-gpt-6-3-astra/) takes precedence on plan eligibility.

OpenAI says Plus, Pro and Business get **three times the subscription usage** of GPT-6.2 Astra on the same plan. Edu and Enterprise are in the rollout too, but the announcement does not include them in that 3× promise. OpenAI did not specify how many calls or tokens that translates to, and it does not triple API rate limits. A separate claim is that OpenAI increased serving speed by 25% on both Standard and Fast API tiers. The announcement lacks the workload distribution, tool wait times and latency definitions needed to reconstruct production p99 or end-to-end speed. Updating your client does not establish that your account has received the feature.

## 2. Media: hearing and seeing what a transcript and stills omit

A familiar pipeline transcribes a recording or extracts frames before asking a model about it. It can tell you what was said, but may miss two people talking over each other, an unusual machine sound, or whether a sound coincides with an action. Astra accepts [audio directly in Responses](https://developers.openai.com/api/docs/guides/audio-understanding). For video it can use [`video_read`](https://developers.openai.com/api/docs/guides/tools-video-understanding) to revisit specific time ranges at chosen frame rates. You can upload a file or host it yourself and answer the tool calls. Native understanding concerns the evidence the model can process; the tool determines how it retrieves the relevant slice. The model page lists text as its own output. The animations, clips and rendered artifacts in the announcement do not establish native audio or video generation by this model ID.

![Astra’s media inspection and Persistent verification loops]({{ '/assets/en/diagrams/gpt-6-3-astra-persistent-multimodal.svg' | relative_url }})

Think of fast-forwarding through a recording to find an event, then replaying the relevant seconds. OpenAI says Astra can encode multiple video frames jointly to reduce token use, and increase sampling when needed. It did not disclose the encoder architecture or a universal compression ratio. The tennis demo uses a **28-second AI-generated clip**. A single camera view and the sound of racket impacts help estimate a 3D trajectory. It illustrates how audio can supply an event missed by sparse frames. It gives no real-court 3D measurement error and does not prove a second pass can recover events that a coarse first pass never notices. Fin's two-choice English pronunciation test agreed with human judgments on **204/215** clips, including **30/30** phone-compressed examples. This is a targeted partner test, not general audio accuracy.

For inspections, call QA or reviewing experiment recordings, compare four arms: transcript, fixed-rate frames, ordinary audiovisual analysis, and targeted denser sampling. Use the same timestamp-annotated faults and measure **event recall, false positives, localization error and dollars per hour of media**. Include brief abnormal sounds, off-camera sources, occlusion and audiovisual desynchronization. A single whole-video QA score cannot substitute for those measurements.

## 3. Persistent buys opportunities to test and revise

The [Responses developer guide](https://developers.openai.com/api/docs/guides/persistent-reasoning) describes a beta: a hosted `clock` tool, a `24h` deadline as the only supported value at present, and no concurrent fixed `reasoning.effort`. The examples use background responses. Tibo's description of some work spanning days is not a promise that the public API accepts a multiday deadline. Work can also finish early. The value comes from useful iterations, and elapsed time cannot be converted into GPU-hours without more evidence.

| Evidence | Fixed Max | Persistent | Interpretation |
|---|---:|---:|---|
| OpenAI internal hard math problems | 67.3% | 78.5% | +11.2 percentage points, with up to 24 hours per problem |
| OpenAI launch-post KernelGen 1P | 60.8% | 76.5% | +15.7 points of benchmark score, not a kernel speedup |
| Artificial Analysis Intelligence Index | 64 | 63 | No aggregate improvement in the launch-day evaluation |
| AA average Intelligence Index task cost | $6.13 | $18.53 | About 3.02×, not a fixed price multiplier |
| AA Terminal-Bench-Science | 83% | 79% | Roughly 4 points lower on this suite |
| AA Codex FrontierCode subscore | 45 | 48 | +3 points in this component in Codex, not the whole Coding Agent Index |

Sources: [launch post](https://openai.com/index/introducing-gpt-6-3-astra/), [AA launch results](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence), [AA Persistent model page](https://artificialanalysis.ai/models/gpt-6-3-astra). OpenAI’s cross-model table and AA’s separate effort comparison have different comparison settings. The science row in the former shows 78.9% for Astra; do not treat it as the same setting as AA’s 83% Max or use it to splice rankings.

**Kernel engineers should keep the two KernelGen comparisons separate.** The launch post’s 60.8→76.5 compares two modes of one model. [System card §2.1.3, Table 5](https://deploymentsafety.openai.com/gpt-6-3-astra) selects the highest observed result across tested budgets for each evaluation. Its KernelGen mean rubric scores are **76.92%** for 6.2 and **90.04%** for 6.3. The public materials do not provide a complete mapping to reproduce one set of figures from the other. The rubric covers correctness and performance relative to a reference. It is neither a mean speedup nor a GEMM result for B200 or Ascend. On NanoGPT, the card reports **42.87% / 89.43%** of baseline training time saved for 6.2/6.3 on a small-model task with one H100. On PostTrainBench Lite, the share of the performance gap closed moves from **74.79% to 73.22%**. Neither supports extrapolating a speedup to frontier model training.

To accept a generated kernel, start both modes from the same reference with the same hardware, compiler and data. Develop on known shapes, then check correctness and performance on held-out shapes. Randomize execution order, separate compilation from steady-state performance, and finally test the real layer or application. **Cost and turnaround per accepted implementation, and the worst regression across shapes,** matter more than patch count. The system card also reports greater persistence past warnings or beyond user scope in some cases. Keep long tasks least-privileged and require human approval for purchases, public releases, deletions and production writes.

## Persistent deep dive: how to hand off a long Codex task {#persistent-deep-dive}

### One task, multiple experiments

Fixed Max already gives the model a high reasoning budget. Persistent gives it **a goal it can test through successive actions**. For a kernel optimization, keep a reference implementation and error tolerance, try a candidate, run correctness and performance tests, read the results, then decide whether to iterate or deliver. Feedback can steer the same task. OpenAI says the desktop **Resting** state uses no model tokens between checks; resumed checks and actions use tokens. External test machines, sandboxes and tools follow their own billing rules. The diagram shows public behavior and suggested control points. OpenAI does not disclose the internal scheduling algorithm, how resting state is saved, or a guarantee of resuming after a local network disconnect. [Codex long-running work guide](https://learn.chatgpt.com/docs/long-running-work)

![Persistent task states: try, verify, wait and stop]({{ '/assets/en/diagrams/astra-persistent-task-loop.svg' | relative_url }})

### Three surfaces, three ways to verify the mode

| Surface | How to confirm it is on | What not to assume |
|---|---|---|
| Codex mode in the ChatGPT desktop app | In **Settings → General**, enable **Persistent mode**. Under the composer, choose **GPT‑6.3 Astra**, then select **∞** beside the reasoning slider. Submit once the picker shows **Persistent** | The settings switch only exposes the control; the task still needs the mode selected. Existing permissions and approvals apply |
| Codex CLI | As of 2026‑12‑12, **0.177.1** is the minimum version to select 6.3 Astra with ChatGPT sign-in, **not** a minimum version for Persistent. The checked stable **0.177.3** lacks the new `/persistent` command. Main adds it and routes `/goal` to the new mode on eligible models | Older `/goal` starts the original Goal workflow. Verify that the actual session explicitly shows Persistent before a long run; model selection alone does not prove it |
| Responses API (beta) | Use `gpt-6.3-astra`, set `reasoning.experimental.persistent.deadline` to `"24h"`, include the hosted `clock` tool and leave `reasoning.effort` unset. The official example uses `background: true`; retain the response ID for polling or cancellation | `24h` is currently the only publicly supported setting. It is neither a fixed runtime, a cost cap nor GPU-hours. Background alone delivers the response asynchronously; it does not activate Persistent |

Sources: [desktop steps](https://learn.chatgpt.com/docs/long-running-work#get-started), [CLI model-version requirements](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex), [0.177.3 command table](https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/tui/src/slash_command.rs), main [#67312](https://github.com/openai/codex/pull/67312) and [#67314](https://github.com/openai/codex/pull/67314), [API parameters](https://developers.openai.com/api/docs/guides/persistent-reasoning), and [background responses](https://developers.openai.com/api/docs/guides/background). API integrations should handle cancellation and timeouts independently. After canceling a response, check or stop any external jobs launched by the application separately.

### When it pays: start at Max, escalate the jobs that get stuck

For a kernel experiment, pin the starting code, permissions, hardware, compiler and checks. Compare three arms: **one Max attempt, repeated Max attempts with the same resource budget as Persistent, and one Persistent attempt**. Hold out shapes for acceptance so the model cannot merely tune to the development samples. Measure time to first accepted artifact, candidate count, tool/compile/device time, total cost and timeout rate. Include failures in the denominator. Longer generation does not establish better work when there is no automated check.

If an attempt costs `C` on average and passes acceptance with probability `p`, the long-run cost per accepted result is roughly `C/p`. Use the AA figures above, **$6.13 and $18.53**, just to illustrate the arithmetic. If the same **3.02×** cost ratio applies to a given workload and accepted results have equal value, Persistent needs more than **3.02×** the pass rate to be cheaper. If Max already passes more than roughly **33%**, even 100% acceptance cannot erase that cost gap through pass rate alone. **AA’s overall index is not a pass rate.** This is an illustrative break-even, not a measured threshold. Good escalation candidates are costly failures where the model can still obtain new evidence and the result is valuable enough to justify the extra spend.

A trial brief you can copy: **“Make changes only in a scratch worktree. Run the baseline first, then try at most three approaches. Record the hypothesis, commands and measurements for each. Verify on held-out shapes. Stop on success, or after two consecutive trials without new evidence. Return the diff and logs without committing or publishing.”** A prompt expresses intent; it does not enforce a hard spending limit. For a hard cap, control tools, external resources and cancellation outside the model. Check the mode before launch, and check the deliverable at acceptance.

## 4. Why the bill can nearly double at unchanged base prices

| Standard API text, per million tokens | Input | Cached input | Output | Cache writes: 30 minutes / 12 hours |
|---|---:|---:|---:|---:|
| Input ≤272,000 tokens | $8 | $0.40 | $40 | $10 / $20 |
| Input >272,000 tokens | $16 | $0.80 | $60 | $20 / $40 |

The [API model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) specifies that long-context prices apply to the **entire request**, not just tokens over the threshold. It lists 1,050,000 tokens of context, a 922,000-token input limit, a 128,000-token output limit, and a May 18, 2026 knowledge cutoff. Fast is supported; Ultrafast is not. Fast costs twice Standard for the same context length, and Batch half, but do not assume every tool and mode combines with those tiers. The table is for text; confirm any separately billed tools against the actual path.

A simple uncached request with 270K input and 10K billable output costs **$2.56**. At 280K input and the same output, it costs **$5.08**. The extra 10K input nearly doubles the bill because the entire request crosses a tier. Long-running agents can repeatedly read logs, media evidence and tool results. Track uncached input, cache hits, explicit cache writes, output including billed reasoning, and tool charges separately. Filling the 1M window on every step is rarely a sensible objective.

## 5. Competitive position: cost per accepted result

In AA's launch test, 6.3 Astra Max was **64 / $6.13**, Claude Fable 5.2 **about 65 / $26.54**, and Gemini 4 Neon **about 62 / $6.44**. Those costs are mean costs per task on that suite. Fable cost about **4.33×** as much there, not on every workload. In OpenAI’s Terminal-Bench 4.1 slice, Astra scored **67.3% / $4.40** against Fable’s **65.8% / $49.98**; in FrontierCode-AA 2.0, Astra scored **48.4%** to Fable’s **48.8%**. On Vals Code Migration, Astra was **89.6% / $46.77** versus Neon at **75.8% / $18.09**. Whether the better migration score is worth the extra spend depends on targets and rework costs. AA also reported an Omniscience hallucination rate of **64%**, above **59%** for 6.2 and Fable. A composite score is not verification for a domain fact.

Three starting points make sense:

1. **Day-to-day interaction, code explanation and small edits:** Start at a fixed middle effort. Measure first-pass acceptance, p50/p95 time to result and minutes of manual edits. Serving speed omits tool waits and wasted retries.
2. **Video diagnosis, language migrations and complex engineering:** Run a small comparison at high or Max. Check whether the artifact runs, whether the system localized the right event, and whether edge cases still pass.
3. **Hard tasks with repeatable checks:** Escalate cases that previously missed the bar to Persistent. Cap spend, forbid unilateral permission expansion, and record hypotheses, trials, evidence and final changes. Divide total cost including failures, tools and rework by the number of accepted results. Longer runtime does not justify a higher bill on its own.

**What remains unknown:** The launch, system card and API docs establish capabilities, usage and pricing conventions. They do not disclose total or active parameters, training FLOPs, or the deployed serving hardware. Pricing, 25% serving speed and a 3× subscription allowance do not identify model size. This article uses public sources and third-party launch tests; LLMNews did not independently rerun API, media or hardware benchmarks.

*This DeepResearch analysis was generated by an LLM from public information. It does not represent human views.*
