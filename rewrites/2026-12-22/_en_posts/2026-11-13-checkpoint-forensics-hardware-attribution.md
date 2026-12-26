---
title: "Can model weights reveal the training chips? Unpacking Will DePue’s GPU fingerprint investigation"
date: 2026-11-13T09:07:47+08:00
summary: "Initialization fingerprints pin down the software and device configuration that generated starting weights, while claims about full-run training hardware, cluster size, or compliance require extra evidence. We walk through the thread, report, PyTorch code, independent reproduction, and alternative explanations."
last_modified_at: "2026-12-22"
section: explainer
label: "Checkpoint forensics and training systems"
tags: ["GPU", "NVIDIA", "PyTorch", "Initialization", "Forensics"]
demo: false
sources:
  - title: "Will DePue’s original X thread"
    url: "https://x.com/willdepue/status/2120992457630326841"
  - title: "Unemployment Labs public investigation report"
    url: "https://unemploymentlabs.com/checkpoint-forensics"
  - title: "PyTorch CUDA DistributionTemplates.h"
    url: "https://github.com/pytorch/pytorch/blob/main/aten/src/ATen/native/cuda/DistributionTemplates.h"
permalink: /en/2026/11/13/checkpoint-forensics-hardware-attribution/
translated_on: "2026-12-22"
source_sha256: "181e3214b5840d30083af77d8c6e1ebed4987fef1453fdea20340e615a7d4f2c"
---

Update: card counts and durations now match the author's revised Table 2, and we added the author's public repository and Peter Liu's independent CPU reproduction. An earlier version noted that code would be released later, reflecting the thread's status when posted; below we separate the original report's experiments from the new reproduction.

## Up front: what did he find, and where is the line?

Will DePue did real forensic work here. Instead of guessing chips from model outputs, he downloaded public weights, hunted for pre-training random-number drafts left inside the parameters, and tried to recompute the exact same numbers.

What the method points to directly is straightforward: **which software and device configuration generated a batch of starting weights.** Pushing that conclusion to where the entire model trained, and on how many GPUs, takes several additional inferential steps.

The simplest analogy: initialize weights on machine A, copy the file to machine B, and train for a month. Machine A's draft marks can still linger in the final weights. Pinning down A proves directly that initialization happened on A.

Below we walk through the 11-post thread, then unpack the full report, PyTorch source, six model cases, CPU reproduction, and alternative explanations. Short original excerpts sit in small type beside the relevant points; the rest paraphrases the posts. All source links stay intact for verification.

## What the 11 main posts claim

The thread went live on November 12, 2026 UTC (early November 13 Beijing time) with 11 consecutive posts and related replies. Where X blocked direct reads, we cross-checked a [thread mirror](https://teapaw.org/willdepue/status/2120992457630326841) and [republished text](https://digg.com/ai/kp0ndugm). Deleted posts, unindexed replies, and later additions sit outside this snapshot.

### 1. Opening with “conclusive evidence”

<small style="font-size:0.82em">Short X excerpt: “conclusive forensic evidence”</small>

[Post 1](https://x.com/willdepue/status/2120992457630326841) comes out swinging, claiming the weights expose traces of advanced NVIDIA chips.

The first question to ask: conclusive about what? Matching an initialization path is one claim; establishing that full-run training stayed on a given chip is another. The full report dials that wording way back.

### 2. Starting random numbers can survive training

[Post 2](https://x.com/willdepue/status/2120992467684098281) shares preserved parameters, correlations, and a smiley-face graphic showing that initialization traces can last past training.

In systems terms, that makes sense: training leaves some weights untouched, and even updated weights can keep traces of original differences. How much survives varies widely across models, and a surviving trace itself points only to configuration-level features.

### 3. Photos help tell the story

[Post 3](https://x.com/willdepue/status/2120992477289288010) adds photos from the investigation. They give visual color, while the real weight of the argument sits on three things: which parameters were tested, how matches were scored, and whether another machine reproduces the same output.

### 4. The core hook: right values, right slots

[Post 4](https://x.com/willdepue/status/2120992486587789744) explains how the seed and parallel threads jointly decide initial weights.

Think of the seed as the RNG's starting index. One seed emits one stream of numbers, while thread assignment decides which tensor slot gets each number. Right seed with the wrong layout still misses completely.

### 5. DeepSeek-V4-Flash is the strongest case

[Post 5](https://x.com/willdepue/status/2120992495265845248) ties V4-Flash residuals to a 148-SM layout.

An SM is a group of compute units inside a GPU. Here 148 is the device property shaping RNG placement, separate from training GPU count. The hardest-hitting evidence sits later in the report: real-hardware reconstruction and the NVIDIA/AMD numerical differential test.

### 6. Keep MiniMax and Ant leads separate

[Post 6](https://x.com/willdepue/status/2120992505147937164) compares traces across model releases and references Ant's GB300 test materials.

Multiple leads can reinforce each other, yet each covers its own step: running an operator benchmark on GB300 shows that operator ran there; shared initialization across releases tracks model lineage.

### 7. The author draws geographic and legal bounds

[Post 7](https://x.com/willdepue/status/2120992511090970680) states plainly that the chips' location is unknown, then turns to policy.

Keep that boundary intact. Weights carry zero record of who owns the hardware, which data center hosts it, or how access was obtained. Parameter fingerprints leave legal conclusions far short of proof.

### 8. Fingerprints can be erased

[Post 8](https://x.com/willdepue/status/2120992516086378513) weighs how the signal could be wiped and whether to publish.

Viewed the other way, because training, format conversion, and software config tweaks can all erase detectability, this behaves like an overwritable generation artifact rather than a permanent hardware serial number.

### 9. Peer verification needs a public trail

[Post 9](https://x.com/willdepue/status/2120992520779845969) states that peers verified the findings.

Until public reproduction logs land, that stays the author's own statement rather than formal institutional endorsement.

### 10. The code is now public

[Post 10](https://x.com/willdepue/status/2120992525276127315) originally promised code and a full paper later. **The author has since released the [reproduction repository](https://github.com/macrogrants/checkpoint-forensics).**

It ships the CPU reconstruction script `replay.py`, a standard PyTorch GPU check `gpu_check.py`, and roughly 7 MB of row samples. `models.json` pins model revisions and file hashes for provenance. Third parties can audit the core numerical matches directly.

### 11. Teaser for follow-up work

[Post 11](https://x.com/willdepue/status/2120992530833760322) previews future forensics. Wait for actual artifacts before weighing it.

### Replies worth reading alongside the thread

In replies, the author adds several bounds himself: [open-source kernels do not establish training](https://x.com/willdepue/status/2120999122723553611), [this test does not determine training precision](https://x.com/willdepue/status/2121000548589871575), and [the work adds certainty to an existing guess](https://x.com/willdepue/status/2121002981072179413). A [reply to Dylan](https://x.com/willdepue/status/2121002644252524568) argues that industry knowledge differs from public knowledge, adding no new experiment.

A [research-origin reply](https://x.com/willdepue/status/2120997988138917996) links back to an [earlier MNIST face experiment](https://x.com/willdepue/status/2076581570782056523); a [fundraising reply](https://x.com/willdepue/status/2121002153569313214) is personal background with no bearing on the technical evidence.

## How the full report tightens the wording

<small style="font-size:0.82em">Short report excerpt: “supports, without proving”</small>

In the full report's [executive summary](https://unemploymentlabs.com/checkpoint-forensics#executive-summary) and [limitations](https://unemploymentlabs.com/checkpoint-forensics#limitations), the author pulls back explicitly: the findings support an inference about training hardware without proving it.

That is the central dividing line in the whole report. Detecting an initialization trace is an empirical measurement. Inferring that subsequent training stayed on the same hardware is a further jump—plausible, yes, yet dependent on extra evidence.

Below we break down the report's [main findings](https://unemploymentlabs.com/checkpoint-forensics#main-findings), [method](https://unemploymentlabs.com/checkpoint-forensics#investigation), [verification](https://unemploymentlabs.com/checkpoint-forensics#verification), and [appendix](https://unemploymentlabs.com/checkpoint-forensics#appendix-2).

## How the method actually works

### Three dealers vs. four dealers

Picture three card dealers, each holding a stack in fixed order. Dealer one deals positions 1, 4, and 7; dealer two takes 2, 5, and 8; and so on.

Switch to four dealers. Keep every stack in the same order, and dealer one suddenly deals positions 1, 5, and 9. The finished deck on the table looks completely different.

Model initialization behaves the same way: the RNG picks the card values, and thread assignment picks the slots. Leave enough old cards in the final weights, and you can work backward to both the seed and the split.

### How chips reshape layout via software config

One look at [PyTorch's CUDA RNG implementation](https://github.com/pytorch/pytorch/blob/main/aten/src/ATen/native/cuda/DistributionTemplates.h) shows the mechanism. The kernel computes how many thread groups the tensor needs, then caps it by device properties:

```text
thread groups = min(groups required by element count, SM count × group limit per SM)
```

This path uses a block size of 256, with per-SM group limit `floor(maxThreadsPerMultiProcessor / 256)`. At 2048 max threads per SM, 132, 148, and 152 SMs cap at 270,336, 303,104, and 311,296 logical threads. Those numbers govern RNG index assignment—separate from physical GPU counts, and hardware scheduling does not need every thread executing simultaneously throughout.

The report maps those three layouts to tested device classes: 148 for B200/B300, 152 for GB200/GB300, and 132 for H100 SXM/H800/H200. It stops at the SM-count tier rather than distinguishing individual SKUs within a tier; small tensors that stay below the thread-group cap will blur all three together.

In short, this reads like software handwriting under a specific device config, closer to a process mark than a silicon serial number.

### Testing requires far more than seed and SM count

Guessing seed and SM count is just the start. RNG stream offset, dtype and precision, normal transform, software version, shard boundaries, transposition, and save order all have to line up. Philox itself is generic; other implementations can produce the exact same base random stream.

A solid test pipeline runs in four steps: locate regions likely to keep initial values and search; freeze parameters once a hit lands and predict unseen values; reproduce on real hardware; and run differential checks on alternate backends. Those last two steps kill cherry-picked flukes.

## Six models, very different evidence strength

All numbers below come directly from the author's report.

**DeepSeek-V4-Flash (layout 148)** is the strongest case. A B300 reconstructed 461 of 469 selected rows with correlation above .99, including 445 bitwise-identical rows. Against an MI300X, across 377 values where the two backends diverge, public weights matched NVIDIA on 363 values and AMD on 0, leaving 14 unexplained. That comparison strongly supports the tested initialization's numerical origin.

**Kimi K3 (layout 152)**: the author reports reproducing 13 preserved rows on GB200, with at least 64 separately seeded processes sharing the layout. Sixty-four counts processes (easily launched on fewer GPUs, even one); high correlation also allows tiny numeric drift.

**Kimi K3.1-Pro (layout 152)**: shares K3's initialization pattern—consistent with continuing one model lineage, so it carries less weight as an independent hardware sample.

**DeepSeek-V4-Pro (layout 152)**: the original report gives a 49σ post-training residual correlation. Peter Liu later reported high correlation on a separate set of embedding rows (below). Different samples and experiments—keep the two numbers separate instead of adding them.

**MiniMax-M3 (layout 148)**: 323σ, placed in the author's `exact-copy` bucket. The bucket threshold is correlation above .999, allowing slight departures from bitwise identity.

**Ling-3.1-flash (layout 152)**: correlation around .98 at 244σ, where rounding, truncation, and training drift enter the picture.

The NVIDIA/AMD differential test ran on V4-Flash specifically, leaving the other five models without that check. [Appendix 1](https://unemploymentlabs.com/checkpoint-forensics#appendix-1) also reports shared initialization on M3.1-Flash and roughly an 80/20 blend of two sources in K2.7-Code. Useful for tracing inheritance or merging, less so for counting new clusters.

## What the independent CPU reproduction adds

Peter Liu's [independent repository](https://github.com/peterjliu/checkpoint-forensics-repro) simulates the RNG and thread layout entirely on CPU, no GPU needed. The README reports roughly .99990 correlation across 468 V4-Pro rows under layout 152, reinforcing the initialization-layout match itself.

One code detail is easy to miss. By default, [`scan.py`](https://github.com/peterjliu/checkpoint-forensics-repro/blob/main/forensics/scan.py) selects rows using each row's first 128 columns and then scores all columns of the selected rows—counting those first 128 columns twice. For a strict column holdout, freeze row selection and score only unseen columns.

[`remote.py`](https://github.com/peterjliu/checkpoint-forensics-repro/blob/main/forensics/remote.py) pulls the moving `main` revision and reuses local files mainly by byte length. Pin revisions and file hashes when re-running. Liu also defines the repo's scope cleanly: core numerical matches only. Chip-model mapping, NVIDIA/AMD diffs, card counts and costs, and the 24 known-hardware cases sit outside it.

## Why hundreds of sigma still cannot close the case

Split big sigma scores into two questions:

- **Could this be pure chance?** Scores in the hundreds of sigma effectively knock out coincidence.
- **Could another path produce the same array?** That takes separate control experiments; pushing sigma higher does nothing for it.

The search spans roughly 6 trillion combinations. Under independent standard Gaussian draws, ~7.3σ produces roughly one expected false hit across the search, and 8σ is tighter. Real weights correlate, though, and searching selects extremes. Prespecified validation splits, effective sample size, and negative controls carry the real statistical weight.

The author reports matching all 24 models with public hardware disclosures. Eleven of those 24 are pre-training checkpoints, and several share initialization. That makes a worthwhile consistency check, though still short of a measured 100% accuracy rate on trained models.

## Which alternative explanations remain?

The simplest is **platform migration**: initialize on A, train on B. Continued training from an older checkpoint inherits the earlier initialization too.

Next is **export and conversion**: if an export script expands the vocabulary and fills new rows with random values, the scan picks up the export box.

Then comes **software emulation**: even if one GPU vendor does not default to another's thread layout, a custom kernel can write the exact same array order. This points to no company doing so—just an engineering fact that differing defaults leave mathematical room to reproduce identical output. The author notes that specially configured AMD hardware can replicate the same layout. Layout match is intermediate evidence; the actual numerical path decides it.

The reverse holds as well: finding no fingerprint means the search came up empty. A negative result leaves vendor involvement or substitution open.

## Can weights reveal card counts and spend?

No—those numbers come from back-of-the-envelope modeling, not from the weights.

The original thread gave early estimates of 2,000–3,000 cards each for the largest Kimi K3 and DeepSeek-V4-Pro runs, ~$150–200M per cluster, and over $500M combined.

The author later revised [Table 2](https://unemploymentlabs.com/checkpoint-forensics#table-2), directly superseding those thread numbers:

| Model | Revised card estimate | Range | Training duration |
| --- | --- | --- | --- |
| DeepSeek-V4-Flash | ~1,500 cards | — | 50 days |
| DeepSeek-V4-Pro | ~3,000 cards | — | 70 days |
| Kimi K3 | ~4,500 cards | 1,000–9,500 cards | 70 days |
| MiniMax-M3 | ~1,500 cards | — | 60 days |
| Ling-3.1-flash | ~1,500 cards | — | 100 days |
| Five runs combined | ~12,000 cards | 7,000–22,000 cards | — |

The largest cluster cost moved up from $150–200M to roughly $200–300M. Read the thread's 2,000–3,000 cards and $150–200M as early historical figures. Even after revision, K3's own band spans nearly an order of magnitude.

Card estimates depend on total training compute, effective per-card throughput, and duration. Some token counts, utilization rates, and days are estimates, and the math assumes initialization and training ran on the same platform. Summing across five runs can also double-count GPUs rotated between runs. The ~$70,000 per card price comes from external estimation as well.

## Four takeaways for engineering teams

First, **save process artifacts instead of relying on post-hoc forensics.** Archive initial checkpoints, RNG states, software versions, and per-stage logs so it is obvious which cluster ran which step.

Second, **cross the experimental matrix when validating detection tools.** Run A init / A train, A init / B train, and CPU init / GPU train separately, add continued training, quantization, and merging, and score blindly to learn which step the method actually detects.

Third, **pin identical initial weights before cross-platform benchmarks.** Otherwise init variance mixes with hardware differences and muddies convergence, precision, and throughput comparisons.

Fourth, **reproduction packs beat famous endorsements.** Ship pinned model revisions, parameter coordinates, seeds, offsets, software config, search/validation splits, and failed cases. Small row slices let third parties verify the core math without pulling terabytes of weights.

My verdict is straightforward: **this is solid initialization forensics worth reproducing closely, far short of a complete training biography.** The numerical matches hold real signal worth tracking; jumping from hundreds of sigma straight to training platform, cluster size, geography, and legal verdicts skips evidence that still has to be gathered piece by piece.

Full report links: [conclusion](https://unemploymentlabs.com/checkpoint-forensics#conclusion), [verification details](https://unemploymentlabs.com/checkpoint-forensics#verification), [model list and limitations](https://unemploymentlabs.com/checkpoint-forensics#appendix-2).
