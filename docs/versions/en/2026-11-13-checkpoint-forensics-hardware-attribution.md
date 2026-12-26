---
title: "Can model weights reveal the training chips? Reading Will DePue’s GPU fingerprint investigation"
date: 2026-11-13T09:07:47+08:00
summary: "Initialization fingerprints offer a forensic lead. Identifying the software and layout that generated initial values does not establish the hardware used throughout training, cluster size or a violation. We examine the posts, report, random-number implementation and counterfactuals."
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
permalink: /en/2026/11/13/checkpoint-forensics-hardware-attribution/v1/
translated_on: "2026-12-03"
source_sha256: 4ecd70fa7b029f4f5551475509653fd43a1d365c82b31484bb64ea57234fdefb
layout: post
lang: en
version_of: /en/2026/11/13/checkpoint-forensics-hardware-attribution/
alternate: /2026/11/13/checkpoint-forensics-hardware-attribution/v1/
---

**Update.** We have updated the card-count estimates to match the author's revised Table 2 and added the author's public code and Peter Liu's independent CPU reproduction. An earlier version said the code would be published later, reflecting the thread at that time. We distinguish the original report's experiments from the newer reproduction below. We have not independently rerun all tests.

## What did he find, and what does it establish?

Will DePue did not guess the chips by listening to the model speak. His method is closer to examining a sheet of paper for traces of an earlier draft. He downloaded public model parameters, looked for remnants of random numbers from before training and tried to reproduce them.

**The technique is substantive. Its most direct finding concerns how the initial numbers were generated. Where the entire model was subsequently trained, and on how many cards, requires further evidence.**

Suppose you generate initial parameters on computer A, copy them to computer B and train for a month. The final weights may still bear traces of A. Identifying A does not establish that subsequent training happened there.

We examine his main thread post by post, followed by the method, evidence and limitations. Short original English excerpts appear in smaller type alongside the relevant discussion. The rest paraphrases the posts. Links to the original thread and report allow comparison. We have neither independently rerun the full search nor obtained the models' complete training logs.

## The 11 posts in the main thread

The thread appeared on November 12, 2026 UTC, early November 13 Beijing time. We located 11 consecutive main posts and related replies. Where X access was restricted, we cross-checked a [thread mirror](https://teapaw.org/willdepue/status/2120992457630326841) and [republished text](https://digg.com/ai/kp0ndugm). Deleted material, unindexed replies and later additions may be missing.

### 1. The opening claim of conclusive evidence

<small style="font-size:0.82em">Short X excerpt: “conclusive forensic evidence”</small>

[Post 1](https://x.com/willdepue/status/2120992457630326841). DePue opens with a strong claim: the models' parameters reveal traces of the use of advanced NVIDIA chips.

Keep one question in mind: **conclusive evidence of what?** Establishing that initial parameters match a generation method and establishing that training used a particular chip throughout are different claims. The full report is more cautious than the opening.

### 2. Can initial numbers survive training?

[Post 2](https://x.com/willdepue/status/2120992467684098281). Preserved parameters, correlations and a smiley-face illustration show how traces of initialization could survive training.

Training need not change every parameter. Even where it does, it may not overwhelm every original difference. A possible trace does not mean every model retains one or that a trace uniquely identifies a physical chip.

### 3. Photographs illustrate the investigation

[Post 3](https://x.com/willdepue/status/2120992477289288010). This post adds photographs of the investigation in progress. The conclusion still depends on which parameters were tested, how matches were found and whether a different machine could generate the same result.

### 4. Both the numbers and their positions have to match

[Post 4](https://x.com/willdepue/status/2120992486587789744). DePue explains how the seed and parallel threads together determine initial parameters.

Think of the seed as the random generator's starting number. The same start can generate the same sequence, but each value still has to land in the right position. A correct start with the wrong arrangement will fail to match. An example follows below.

### 5. DeepSeek-V4-Flash provides the strongest evidence

[Post 5](https://x.com/willdepue/status/2120992495265845248). He associates initialization remnants in V4-Flash with a 148-SM layout.

An SM is a group of compute resources inside a GPU. Here 148 describes the device configuration that explains the arrangement of random numbers. It is not the training card count. The persuasive part is the hardware reconstruction and NVIDIA/AMD numerical difference test later in the report, beyond the “148” label.

### 6. MiniMax and Ant offer separate lines of evidence

[Post 6](https://x.com/willdepue/status/2120992505147937164). He compares traces across model releases and mentions Ant's GB300 testing materials.

The clues can reinforce each other but must be distinguished. Testing an operator on GB300 does not establish that the entire model trained there. Shared initialization across releases does not imply another independent large-scale training run.

### 7. The location of the chips is unknown

[Post 7](https://x.com/willdepue/status/2120992511090970680). The author acknowledges he does not know their location and goes on to discuss policy.

That limit matters. Parameters cannot tell us who owns the machines, which data center hosts them or how access was obtained. A parameter fingerprint alone cannot support a legal conclusion.

### 8. A fingerprint can disappear

[Post 8](https://x.com/willdepue/status/2120992516086378513). The author discusses removal of the signal and whether to publish the finding.

This is not a permanent identifier that a chip writes into a model. Training, conversion or changes to software configuration can affect detectability.

### 9. Peer verification still calls for a public record

[Post 9](https://x.com/willdepue/status/2120992520779845969). The author says peers verified the finding.

Without public reproduction materials, we can accurately report the claim. It does not amount to formal endorsement by the organizations involved.

### 10. The code promised at the time is now public

[Post 10](https://x.com/willdepue/status/2120992525276127315). This post originally promised code and a full paper later. **The author has since published the [reproduction repository](https://github.com/macrogrants/checkpoint-forensics).**

It contains the CPU reconstruction script `replay.py`, the standard PyTorch GPU check `gpu_check.py`, and about 7 MB of row samples. `models.json` records pinned model revisions and hashes for checking sample provenance. This makes the core numerical matches easier for others to inspect. We did not thereby run every experiment, and these artifacts cannot establish the full training process.

### 11. A preview of further forensics

[Post 11](https://x.com/willdepue/status/2120992530833760322). This previews future work. Any additional conclusions will need the actual materials.

### Replies worth reading alongside the thread

He also noted that [an open-source kernel does not establish training](https://x.com/willdepue/status/2120999122723553611), [this test does not determine training precision](https://x.com/willdepue/status/2121000548589871575) and [the evidence adds certainty to an existing conjecture](https://x.com/willdepue/status/2121002981072179413). A [response to Dylan](https://x.com/willdepue/status/2121002644252524568) argues that industry knowledge and public knowledge differ, without adding a technical experiment.

A [reply about the research origin](https://x.com/willdepue/status/2120997988138917996) points to an [earlier MNIST face experiment](https://x.com/willdepue/status/2076581570782056523). A [fundraising reply](https://x.com/willdepue/status/2121002153569313214) provides personal context. It has no bearing on the technical evidence.

## How the full report narrows the claim

<small style="font-size:0.82em">Short report excerpt: “supports, without proving”</small>

In the [abstract](https://unemploymentlabs.com/checkpoint-forensics#executive-summary) and [limitations](https://unemploymentlabs.com/checkpoint-forensics#limitations), the author acknowledges that the results support an inference about training hardware without directly proving it.

**This is the most important distinction.** Discovering traces of a particular initialization is an empirical finding. Concluding that subsequent training used the same hardware is an additional inference. It may be reasonable but needs additional evidence.

We examine the report's [principal findings](https://unemploymentlabs.com/checkpoint-forensics#main-findings), [method](https://unemploymentlabs.com/checkpoint-forensics#investigation), [validation](https://unemploymentlabs.com/checkpoint-forensics#verification) and [appendix](https://unemploymentlabs.com/checkpoint-forensics#appendix-2) in turn.

## How the method works

### Imagine three people dealing cards

Suppose three dealers each hold a stack in a fixed order. The first deals positions 1, 4 and 7, the second positions 2, 5 and 8, and so on.

Now switch to four dealers. Their stacks can retain the same order, but the first one's positions become 1, 5, 9 and so on. The final arrangement changes.

With model initialization, the random-number algorithm determines the cards, and thread assignments determine their positions. If some cards survive in the final parameters, we can work backward to infer the start and the division of work.

This is an analogy, neither the author's experiment nor a complete description of GPU execution.

### Chips affect the arrangement through software configuration

[This PyTorch CUDA random-number path](https://github.com/pytorch/pytorch/blob/main/aten/src/ATen/native/cuda/DistributionTemplates.h) chooses a group count from data volume, then caps it using device properties. In simplified form:

```text
thread groups = min(groups required by element count, SM count × group limit per SM)
```

The relevant block size is 256. The group limit per SM is `floor(maxThreadsPerMultiProcessor / 256)`. With 2048 maximum threads per SM, configurations of 132/148/152 SMs cap at 270,336/303,104/311,296 logical threads respectively. These are neither card counts nor a claim that all threads execute simultaneously throughout.

The report links layout 148 with the tested B200/B300, 152 with GB200/GB300, and 132 with H100 SXM/H800/H200. These are device configuration classes and cannot uniquely distinguish each chip model. Small tensors that never reach the group cap may not distinguish the layouts at all.

**The result resembles the handwriting of software under a particular configuration, rather than a chip serial number.**

### What else goes into the test?

Seed and SM count are insufficient. Other factors include the offset in the random stream, data precision, normal transform, software version, shard sizes, transposition and save order. Philox is not exclusive to NVIDIA. Other implementations can generate the same underlying random stream.

The broad process is to find positions likely to preserve starting values and search for candidates. After finding a match, freeze the conditions, stop tuning and predict parameters outside the search. Finally, test on hardware and ask whether other backends produce the same result.

The final two steps are crucial. Showing only the most impressive matches risks mistaking coincidence for a rule.

## Six models, different strengths of evidence

All figures below are **reported by the author and were not remeasured for this article**.

**DeepSeek-V4-Flash, layout 148.** The strongest case in the report. B300 reconstructed 461 of 469 selected rows with correlation above .99, including 445 bitwise-identical rows. The author also tested MI300X. Among 377 values where the backends differ, 363 public weight values matched NVIDIA and 0 matched AMD. The remaining 14 have no established explanation. This strongly supports the tested initialization origin, without proving the entire training process.

**Kimi K3, layout 152.** The author reports reproducing 13 preserved rows on GB200. At least 64 separately seeded processes left the same layout. Sixty-four random-number processes do not establish 64 physical cards, and high correlation does not imply every value is bitwise identical.

**Kimi K3.1-Pro, layout 152.** It shares the K3 initialization pattern, consistent with continuation of a model lineage. It cannot count as fully independent hardware verification.

**DeepSeek-V4-Pro, layout 152.** The original report gives a post-training residual correlation of 49σ. Peter Liu later reported high correlations for a different set of embedding rows, discussed below. These are distinct samples and experiments. The old result no longer describes all the evidence, and the two numbers cannot simply be added.

**MiniMax-M3, layout 148.** The report gives 323σ and classifies this as an exact-copy case. The author's criterion for that class is correlation above .999. The name alone does not mean each number is bitwise identical.

**Ling-3.1-flash, layout 152.** The reported correlation is about .98, at 244σ. Rounding, truncation and training changes need consideration.

The differential NVIDIA/AMD test for V4-Flash cannot be attributed to the other five models. [Appendix 1](https://unemploymentlabs.com/checkpoint-forensics#appendix-1) also says M3.1-Flash shares initialization and K2.7-Code contains an approximately 80/20 mixture of two sources. Such clues help explain model inheritance or merging. They do not count new clusters.

## What the independent CPU reproduction contributes

[Peter Liu's independent repository](https://github.com/peterjliu/checkpoint-forensics-repro) simulates the random numbers and layout on CPU, without a GPU. The README reports approximately .99990 correlation for 468 V4-Pro rows under layout 152. This strengthens the evidence for a match to the initialization layout. It does not add proof of the vendor or the hardware used throughout training.

There is a subtlety. The [scan code](https://github.com/peterjliu/checkpoint-forensics-repro/blob/main/forensics/scan.py) selects rows using the first 128 columns by default and then checks all columns for selected rows. **The second check includes those first 128 columns.** It is not a completely independent column holdout. A stricter test would freeze row selection and score only previously unseen columns.

The [download code](https://github.com/peterjliu/checkpoint-forensics-repro/blob/main/forensics/remote.py) uses the mutable model `main` revision. It primarily checks file length before reusing a local file. A reproduction should pin the revision and hashes. The author explicitly did not verify chip-model mapping, NVIDIA/AMD numerical differences, card counts and costs, or all 24 cases with known hardware. **It independently reproduces a core numerical result, with the report's other inferences outside its scope.**

## Why hundreds of sigma cannot settle every question

The big numbers concern two different questions:

- **Could this match be accidental?** A very high score can make this explanation implausible.
- **Could some other route generate the same results?** This takes different experiments. A larger sigma alone does not answer it.

The report searched about 6 trillion combinations. If all comparisons were independent standard Gaussian draws, about 7.3σ would be around one expected occurrence across the search. An 8σ threshold is more conservative. Real samples can be correlated, and the search selects data. The validation set's prespecification, effective sample size and negative controls therefore still matter.

The author says results matched all 24 models with public hardware disclosures. Of those, 11 were checkpoints from before training, and some models share initialization. This is a useful consistency check, **not a measured accuracy of 100%**.

## Which alternatives still need ruling out?

The simplest is migration: initialize on A and train on B. Continuing to train an older model also inherits its earlier initialization.

Conversion is another possibility. If an export script expands the vocabulary and fills new rows with random values, the fingerprint could identify the export machine.

Software can also simulate a layout. Even if one GPU does not use another GPU's thread layout by default, a custom program could generate the same array in a specified order. This is not a claim that any company did so. **A difference in defaults does not make an identical result mathematically impossible.**

The author also discusses specially configured AMD devices reproducing a layout. Matching the layout is intermediate evidence. The actual numerical path still matters.

The inverse inference is equally limited. Failing to find a fingerprint establishes only that the search found none. It cannot rule out a brand's participation in training or establish that a different brand was used.

## Can the weights reveal card counts and cost?

Not directly.

The original posts estimated about 2,000–3,000 cards each for the largest Kimi K3 and DeepSeek-V4-Pro runs, around $150–200 million for a cluster and more than $500 million in total. These are estimates, not invoices extracted from weights.

The author later revised [Table 2](https://unemploymentlabs.com/checkpoint-forensics#table-2), explicitly superseding the initial estimates. Current point estimates are about 1,500 cards for V4-Flash, 3,000 for V4-Pro, 4,500 for Kimi K3, 1,500 for MiniMax-M3 and 1,500 for Ling-3.1-flash. The five run estimates sum to about 12,000, with a range of **7,000–22,000**. K3's range alone is wide at 1,000–9,500.

The revised training durations, in that order, are 50/70/70/60/100 days. The largest cluster cost estimate is now about $200–300 million. The posts' 2,000–3,000 cards and $150–200 million are **early statements**, no longer the report's current estimates. The author continues to emphasize uncertainty.

Card-count estimates need training compute, effective per-card performance and duration. Some token counts, utilization and training days are estimated. The calculation also assumes that initialization and training used the same platform. Summing cards across runs does not establish simultaneous use of that many separate machines because cards can be reused. The roughly $70,000 per card is another external estimate.

## What to take away

**First, preserve evidence of the process.** Starting checkpoints, random states, software versions and logs for each stage can document which platform performed which steps more reliably than retrospective inference.

**Second, cross the experimental conditions.** Test A initialization/A training, A initialization/B training and CPU initialization/GPU training separately. Add continued training, quantization and model merging. Blind evaluators to the groups and see which stage the method actually identifies.

**Third, fix the initial parameters in cross-platform comparisons.** Otherwise initial-value differences confound platform differences and complicate interpretation of convergence, accuracy and performance.

**Fourth, reproduction packages matter more than prominent endorsements.** Publish model revisions, parameter locations, seeds, offsets, software configuration, search/validation splits and failures. Small samples can let third parties inspect key calculations without downloading several TB of weights.

My assessment: **this initialization forensics work deserves careful reproduction. It does not document a complete training history.** Its limits do not invalidate all numerical evidence. Conversely, a striking match cannot establish the training platform, cluster size, geographic location and legal conclusions together.

Full report: [conclusions](https://unemploymentlabs.com/checkpoint-forensics#conclusion), [validation details](https://unemploymentlabs.com/checkpoint-forensics#verification), [model list and limitations](https://unemploymentlabs.com/checkpoint-forensics#appendix-2).
