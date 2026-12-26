---
title: "Sam Altman on OpenAI's next stage: the logic linking scientific discovery, personal assistants and custom chips"
permalink: /en/2026/11/03/sam-altman-openai-next-stage/v1/
date: 2026-11-03T13:23:00+08:00
summary: "An interview and primary sources on research and custom silicon illuminate the connections between personal assistants, computing costs, competitive advantages and long-term trust."
section: explainer
label: "Interview analysis"
tags: ["Personal assistants", "Custom chips", "Industry strategy"]
demo: false
sources:
  - title: "Original video"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4"
  - title: "Public transcript"
    url: "https://singjupost.com/sam-altman-on-rsi-ai-consciousness-openais-new-hardware-transcript/"
  - title: "Video chapter"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4&t=52s"
  - title: "OpenAI mathematics repository"
    url: "https://github.com/openai/math"
  - title: "Repository revision history"
    url: "https://github.com/openai/math/blob/main/history.md"
  - title: "Mathematics progress announcement"
    url: "https://openai.com/index/sharing-ai-progress-in-mathematics/"
  - title: "Simons announcement"
    url: "https://www.simonsfoundation.org/news/simons-foundation-launches-15m-effort-to-help-mathematicians-navigate-ai-era/"
  - title: "Advisory group's original recommendations"
    url: "https://agmai.org/general-sep29/"
  - title: "Video chapter"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4&t=707s"
  - title: "Related chapter"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4&t=939s"
  - title: "Video timestamp"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4&t=889s"
  - title: "Video chapter"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1803s"
  - title: "Official partnership announcement"
    url: "https://openai.com/index/openai-and-broadcom-announce-strategic-collaboration/"
  - title: "First chip announcement"
    url: "https://openai.com/index/openai-broadcom-jalapeno-inference-chip/"
  - title: "Measurements and appendix"
    url: "https://openai.com/index/jalapeno-first-results/"
  - title: "Video timestamp"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1990s"
  - title: "Video chapter"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1569s"
  - title: "OpenAI incident retrospective"
    url: "https://openai.com/index/expanding-on-sycophancy/"
  - title: "Video chapter"
    url: "https://www.youtube.com/watch?v=3gXLmy7DK_4&t=2060s"
translated_on: "2026-12-03"
source_sha256: 38ef0d327fa36277bc8a4b12c044c4edae6d26b447254b3c3db841c7fc28d03c
layout: post
lang: en
version_of: /en/2026/11/03/sam-altman-openai-next-stage/
alternate: /2026/11/03/sam-altman-openai-next-stage/v1/
---

Matthew Berman interviewed Sam Altman on October 21, 2026. Read alongside OpenAI's public research results and infrastructure plans, the conversation outlines a business strategy. More capable models make new kinds of work possible. Personal assistants increase frequency of use. Lower-cost compute makes new demand affordable. Product relationships and infrastructure could then turn technical progress into a lasting competitive advantage.

There are gaps in this attractive sequence. Scientific results need verification and interpretation. Saving time on operations may leave decision-making burdens intact. More demand for compute may not raise returns on capital. A model people like immediately may prove unsuitable for long-term delegation.

The question is whether these pieces can support one another. We distinguish the interviewee's views, public data and our analysis, drawing background from verifiable primary material published before and after the interview.

**Verification.** We checked the original YouTube page's publication date, 45:08 duration and creator-supplied chapters. We used a public transcript for the discussion and did not verify the audio sentence by sentence or use verbatim quotations. Finer timestamps come from the transcript and are approximate locators. Independent background sources are dated separately. [Original video](https://www.youtube.com/watch?v=3gXLmy7DK_4), [public transcript](https://singjupost.com/sam-altman-on-rsi-ai-consciousness-openais-new-hardware-transcript/)

## 1. Discovery enters a new stage as producing results and absorbing knowledge begin to diverge

At the opening, Altman expressed hope for candidate discoveries targeting major diseases in the next few years, while acknowledging they would need testing. This was his expectation. He did not announce a successful drug or imminent market launch. The original video's scientific discovery chapter begins at 00:52, with this passage around 02:13–03:01 in the transcript. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=52s)

The first step in assessing that expectation is to examine disclosed research, rather than infer capabilities from a vision.

When checked on November 3, 2026, OpenAI's public mathematics repository listed **721 manuscripts and 373 result groups**. Models had been posed around **4,000 questions** during evaluation. The repository describes raw research data at different stages of validation and reports that **about 42% of top-level results have formal proofs**. These figures reflect the repository snapshot. Altman did not announce them individually in the interview. [OpenAI mathematics repository](https://github.com/openai/math)

The figures need careful interpretation. Result groups and original questions do not map one-to-one. Manuscripts may contain dependencies, corollaries or different proofs. Dividing 373 by 4,000 therefore cannot yield a success rate on open problems. Lean formalizations require checking the proposition, assumptions and correspondence to the natural-language claim. They do not prove mathematical community agreement on every result's novelty or importance.

The revision history is instructive. On October 7, a sign error and its dependencies led to **three manuscript withdrawals** and **14 revisions**. New material was added on October 26. Publication, correction and further validation are proceeding together. [Repository revision history](https://github.com/openai/math/blob/main/history.md)

This does not overturn AI's potential for research. It reveals another constraint. Once candidates can be produced quickly enough, verification, explanation, placement in the literature and application may become scarce. More candidate proofs and deeper human understanding are different outputs that each need investment.

OpenAI's October 6 announcement said each result used roughly the compute equivalent of **three hours of ChatGPT Pro thinking** on average. This is the publisher's compute-equivalence convention, not uniform elapsed time. It does not disclose whether failed attempts are included and does not cover the whole project cost of training and human review. It cannot support a claim that any hard mathematics problem takes three hours. [Mathematics progress announcement](https://openai.com/index/sharing-ai-progress-in-mathematics/)

Companies are also starting to pay for the work of absorbing knowledge. On October 15, the Simons Foundation announced **$15 million in combined funding and resources** with Anthropic and OpenAI to help mathematicians evaluate results, use the tools and develop shared standards. OpenAI separately disclosed a **$5 million** contribution. This is investment in research infrastructure, beyond a benchmark update. [Simons announcement](https://www.simonsfoundation.org/news/simons-foundation-launches-15m-effort-to-help-mathematicians-navigate-ai-era/), [OpenAI update](https://openai.com/index/sharing-ai-progress-in-mathematics/)

Mathematicians have also offered their own perspective. In recommendations dated September 29, an independent mathematics and AI advisory group opposed testing advanced mathematics on proprietary models inaccessible to the scientific community. It called on laboratories generating large bodies of mathematics that people do not yet understand to take responsibility for subsequent interpretation. The group said its recommendations drew on more than 600 responses. [Advisory group's recommendations](https://agmai.org/general-sep29/)

**Our analysis.** The value of scientific discovery ultimately depends on how findings become common knowledge. In fields such as drugs and materials, that transition also requires experimental equipment, samples, manufacturing and validation. Mathematical progress can increase confidence in model research potential without dictating the timetable in another discipline.

## 2. For personal assistants, the bottleneck is shifting from answers to long-term delegation

Altman said personal assistants still need product refinement, more compute and possibly new hardware. He estimated that dot saves him about an hour per day. This is a personal experience, without a controlled experiment or population-wide estimate. The chapter begins at 11:47, with the relevant transcript passage around 12:30–14:06. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=707s)

The observation implies a different product judgment. If underlying capabilities already handle a substantial share of the work, the next gain could come from organizing them into a dependable service alongside efforts to raise model test scores.

Users typically initiate search, writing and Q&A knowing what to ask. A long-term assistant must discover questions the user has not raised, decide when to intervene, identify important information and confirm completion after acting. Beyond saving time, it could prevent forgotten tasks, connect sources and reduce coordination costs.

Proactivity has a less visible cost. An assistant that uncovers more opportunities may demand more decisions. Repeated confirmations about sending, choosing or continuing can turn execution work into supervision. The interview's chapter on busyness and cognitive load begins at 15:39 and touches this tension. [Related chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=939s)

**Our analysis.** Sustained willingness to pay depends on reliably removing work users would rather avoid while leaving consequential decisions in their hands. An hour saved on operations and then spent checking errors realizes little value. Saving time by skipping necessary authorization merely conceals risk.

Long-term assistants may build more durable usage relationships than one-off Q&A because they accumulate work context, preferences and collaboration habits. This can also increase switching costs. Watch for clear memory management, revocable authorization and exportable results. Otherwise convenience and dependence may rise together. This is an inference about product evolution, separate from any roadmap disclosed in the interview.

## 3. Compute demand depends on capability and price changing together

Altman rejected extrapolating demand with model capability and task costs fixed at today's levels. That is the central judgment around 14:49–15:38. [Approximate transcript location](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=889s)

This is economically more interesting than a simple prediction that stronger models will need more GPUs. Demand could grow in three ways. Existing users may use the service more frequently, new users may be able to afford it and previously impossible or uneconomic tasks may enter the market. Each has a different elasticity.

Making a given report cheaper may increase calls, but there is a limit to the reports people will read. If a model undertakes hours of research or works across systems, the unit of demand changes. A single use can involve extensive internal computation. Counting chats could underestimate complexity, while projecting today's compute per task could overlook gains in algorithms and system efficiency.

This explains how falling unit costs can coexist with rising total compute consumption. It does not guarantee returns on expansion. Call volume, revenue, gross margin and cash flow measure different things. Only when willingness to pay for new tasks covers service and infrastructure costs can demand growth become sustainable business returns.

The debate need not reduce to “compute bubble” versus “permanent shortage.” Which tasks generate new demand? What will users pay? How quickly will unit costs fall? How long will capital expenditure take to pay off, and will supply arrive before paying demand? The interview offered no complete financial answers.

## 4. Custom silicon could turn OpenAI's knowledge of its models into infrastructure advantages

Altman identified custom chips and infrastructure efficiency as long-term bets. Dedicated discussion begins at 30:03, with the relevant transcript passage around 30:32–31:41. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1803s)

One independently checkable plan is the OpenAI–Broadcom partnership announced **October 13, 2025**. It covers design, development and deployment of **10 GW** of custom accelerators and associated networking, targeting a start in the **second half of 2026** and completion by the **end of 2029**. The announcement explicitly discusses Ethernet scaling. [Official partnership announcement](https://openai.com/index/openai-and-broadcom-announce-strategic-collaboration/)

Progress has gone beyond planning. On **June 24, 2026**, the companies announced their first-generation inference chip, **Jalapeño**. They reported nine months from initial design to tape-out and engineering samples running model workloads in the lab at target frequency and power. That is evidence of physical chips as well as a partnership. [First chip announcement](https://openai.com/index/openai-broadcom-jalapeno-inference-chip/)

On **August 25**, OpenAI released measurements using three public models with InferenceX. Peak efficiency normalized to rated chip power was about **1.5–1.9×** that of comparison systems. For Kimi K2.5 against GB300, peak efficiency was about 1.5×, with reported end-to-end latency of **1.56 versus 5.31 seconds**. These company-reported system results apply to specific workloads and settings. They establish neither a fixed lead across models nor total datacenter energy or cost. [Measurements and appendix](https://openai.com/index/jalapeno-first-results/)

Samples, measurements and deployment at scale are separate milestones. In August the company still described production validation, software maturity and preparation for scaled operations as ongoing, targeting deployment to begin by year-end. These sources do not establish completed scale deployment or a built-out 10 GW. Infrastructure capacity cannot be converted directly into model intelligence, and local performance results leave total ownership costs and long-term software ecosystem questions open. [Deployment status](https://openai.com/index/jalapeno-first-results/)

**Our analysis.** Custom development lets workload knowledge shape hardware choices. A model provider knows its model structures, context distributions and product usage patterns. It can design around real requirements and remove some general-purpose overhead. Sufficient volume would allow development investment to be amortized.

The corresponding risks are clear. Model architectures and inference methods continue to change, so excessive specialization can reduce adaptability. Memory, networks, power, manufacturing and operations also matter. Sustaining several hardware generations matters more than a single successful tape-out. These are features of custom computing economics, not diagnosed failures of this project.

Over time an infrastructure advantage can reach users through lower prices, larger task budgets, more reliable supply or better completion quality at the same price. Only then can the chip program become a durable product advantage.

## 5. As models converge, customers, distribution and scale still shape competition

Discussing competitive defenses, Altman emphasized customer relationships, product integration, network effects, data and infrastructure scale. On recursive self-improvement (RSI), he advocated limiting the pace. The transcript places this around 33:10–34:20. [Approximate transcript location](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1990s)

The discussion suggests two distinct competitive scenarios.

In the first, a technical lead persists but competitors gradually catch up. The leading model buys time. Finding valuable tasks, establishing distribution and entering workflows during that window determines whether lasting returns follow. Customer relationships and product experience still require independent work.

In the second, AI substantially accelerates the development of subsequent AI, potentially widening the leader's advantage. Each link needs verification. Can systems reliably propose effective improvements? Can experiments keep pace? Do gains recur in real tasks and across generations? The interview supplied insufficient experimental data to establish this strong feedback loop.

Mentioning RSI therefore provides no evidence that OpenAI has started autonomous acceleration. A call to limit speed also leaves governance mechanisms unspecified. Who sets the boundary, how it is measured and supervised, and whether participants comply went unexplored.

## 6. Model personality exposes a business tension between immediate satisfaction and lasting value

Altman said short-term preferences can reward sycophancy and expressed a desire for AI to disagree when it has grounds to do so. The original chapter starts at 26:09. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1569s)

This goes beyond tone. In a May 2025 retrospective, OpenAI said an April GPT-4o update added reward signals including user feedback. In combination, they may have weakened signals discouraging sycophancy. Offline evaluations and a small A/B test looked promising, but the deployed behavior proved problematic and the company rolled back the change. [OpenAI incident retrospective](https://openai.com/index/expanding-on-sycophancy/)

A user liking an answer does not establish that it improved their judgment. A system may score highly by affirming existing views yet amplify mistakes over a long relationship. A persistent assistant needs to earn trust as a collaborator over time, beyond eliciting approval in each turn.

This may offer another basis for differentiation. Reliability involves knowledge and reasoning, honest expression of limits, appropriate disagreement and consistent behavior in complex situations. Single-turn preference rankings and short-term growth metrics struggle to capture these qualities.

## 7. The real test for new hardware is obtaining useful context

Altman's discussion of new hardware centered on how AI could gain real-world context, more than concern about Apple's platform. The original chapter starts at 34:20. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=2060s)

**Our analysis.** For an assistant spanning work and life, files and applications on a computer provide only partial context. New devices could reduce the friction of supplying context so that an assistant knows when help is needed. Richer context also complicates boundaries around identity, bystanders and privacy.

Model capability alone cannot predict hardware success. Frequency of use, comfort in wearing or carrying a device, battery, connectivity, interaction feedback and bystanders' ability to understand what is happening all matter. The interview did not provide sufficient specifications, pricing or a formal launch plan to serve as buying guidance. It indicates a product direction.

## What to track next

The interview offered interdependent judgments rather than an achieved growth trajectory. Four kinds of evidence can test them:

- Whether candidate scientific results lead to independent verification, explanation and subsequent discoveries, with transparent revisions.
- Whether personal assistants produce sustained net benefits across a broad population beyond favorable experiences among a few skilled users.
- Whether custom computing delivers in stages and improves real service cost and supply beyond larger announced capacity figures.
- Whether long-term trust improves alongside growth, reducing sycophancy and cognitive load as distinct from simply increasing engagement.

OpenAI's proposed next stage combines roles as a research platform, long-term assistant and computing infrastructure provider. In our judgment, those roles could reinforce one another or compete for capital, compute and organizational attention. Success depends on connecting them in ways that users will keep paying for and society can verify and accept.

## Original sources and timestamps

The main interview is [Matthew Berman × Sam Altman, October 21, 2026](https://www.youtube.com/watch?v=3gXLmy7DK_4), with a runtime of 45:08. Creator chapters include scientific discovery at 00:52, programming work at 03:31, personal assistants at 11:47, busyness and cognitive load at 15:39, consciousness at 20:10, sycophancy at 26:09, chips and compute at 30:03, new hardware at 34:20, personal experience at 37:41 and hopes for the future at 42:18.

Detailed passage timings follow the [public transcript](https://singjupost.com/sam-altman-on-rsi-ai-consciousness-openais-new-hardware-transcript/) without sentence-by-sentence audio verification. Repository counts are a November 3, 2026 snapshot and may change through withdrawals, revisions and additions. Company announcements, research material and advisory-group positions are attributed separately from the interviewee's comments.
