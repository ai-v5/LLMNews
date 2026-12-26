---
title: "Sam Altman on OpenAI's next stage: the shared logic behind scientific discovery, personal assistants, and custom chips"
permalink: /en/2026/11/03/sam-altman-openai-next-stage/
date: 2026-11-03T13:23:00+08:00
summary: "Reading the interview alongside primary research and custom-silicon disclosures shows how personal assistants, compute costs, competitive moats, and long-term trust connect."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "c9315381bf128890cf9300366847d658bfe43d77c13cfd758ca4b9e3650dc658"
---

On October 21, 2026, Matthew Berman interviewed Sam Altman. Put that 45:08 conversation next to OpenAI's public research output and infrastructure plans, and a coherent business chain emerges: stronger models open up new kinds of work, personal assistants drive up frequency of use, cheaper compute makes the new demand pencil out, and product relationships plus infrastructure lock technical gains into a durable moat.

The chain makes sense on paper, and the choke points are just as clear. Scientific results have to be verified and understood. Time saved on execution can turn into a new decision burden. Higher compute consumption still needs paying demand to justify the capital. A model that pleases users in the moment tends to break down under long-term delegation.

Below, I separate Altman's remarks, public disclosures from each party, and my own judgment, cross-checking the interview against primary material published before and after it to see which links actually hold up. The release date, 45:08 runtime, and creator chapters come from the YouTube page; specific comments are paraphrased from the public transcript. [Original video](https://www.youtube.com/watch?v=3gXLmy7DK_4); [public transcript](https://singjupost.com/sam-altman-on-rsi-ai-consciousness-openais-new-hardware-transcript/)

## 1. Scientific discovery speeds up, shifting the bottleneck to verification and understanding

Opening on scientific discovery, Altman said he hopes candidate discoveries targeting major diseases arrive in the next few years, while stressing those candidates still have to go through testing. That is his personal expectation. The scientific discovery chapter starts at 00:52 in the video, with this passage around 02:13–03:01 in the transcript. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=52s)

To weigh an expectation like that, start with the research material OpenAI has already put out.

When checked on November 3, 2026, OpenAI's public mathematics repository (separate from the interview itself) listed 721 manuscripts and 373 result groups, drawn from about 4,000 questions posed to models during evaluation. The repository describes these files as raw research data at varying stages of validation and notes that roughly 42% of top-level results come with formal proofs. [OpenAI mathematics repository](https://github.com/openai/math)

The structure behind those numbers matters. The 373 result groups and roughly 4,000 original questions do not map one-to-one, and manuscripts carry dependencies, corollaries, and alternative proofs, so dividing 373 by 4,000 gives no solve rate for open problems. Even where Lean formalizations exist, engineers and mathematicians still have to check the formal statement, its assumptions, and how well it matches the natural-language claim. Novelty and significance still rest with the math community.

The revision log tells an even clearer story. On October 7, a sign error propagated along its dependency chain, forcing three withdrawals and 14 revisions; new material landed on October 26. Publication, correction, and follow-up validation are running in parallel. [Repository revision history](https://github.com/openai/math/blob/main/history.md)

That points straight to the new constraint: once candidate generation gets fast enough, the scarce resource moves from coming up with ideas to verifying them, explaining them, placing them in the literature, and applying them. Generating more candidate proofs and building human understanding are two separate line items.

Compute cost reads the same way. In an October 6 post, OpenAI said each result took roughly the compute equivalent of three hours of ChatGPT Pro thinking on average. That figure uses the publisher's compute-equivalence unit for mean per-result usage; it leaves elapsed wall-clock time and whether failed attempts were counted unspecified, and training plus human review sit on separate budgets. [Mathematics progress announcement](https://openai.com/index/sharing-ai-progress-in-mathematics/)

The sharper industry signal is that labs are starting to pay for knowledge absorption. On October 15, the Simons Foundation announced $15 million in combined funding and resources with Anthropic and OpenAI to help mathematicians evaluate results, use the tools, and build shared standards. OpenAI separately disclosed a $5 million contribution. That capital goes into research infrastructure—far more telling than another leaderboard jump. [Simons announcement](https://www.simonsfoundation.org/news/simons-foundation-launches-15m-effort-to-help-mathematicians-navigate-ai-era/); [OpenAI update](https://openai.com/index/sharing-ai-progress-in-mathematics/)

Mathematicians have been blunt about their side of the equation. On September 29, an independent mathematics and AI advisory group issued recommendations (drawing on more than 600 responses) opposing the testing of advanced math on proprietary models inaccessible to researchers, and asking labs that produce large volumes of unabsorbed mathematical output to take responsibility for interpreting it. [Advisory group's recommendations](https://agmai.org/general-sep29/)

My judgment: the value of scientific discovery comes down to whether findings enter shared knowledge. Progress in math strengthens confidence in models' research potential. In drugs and materials, lab rigs, physical samples, manufacturing, and regulatory validation still stand in the way, so each field moves on its own clock.

## 2. Personal assistants move from answering right to holding up under delegation

On personal assistants, Altman said the category still needs product polish, more compute, and possibly new hardware, estimating that dot saves him about an hour a day. That reflects his personal day-to-day experience. The video chapter starts at 11:47, with the transcript around 12:30–14:06. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=707s)

The product call underneath is plain: if base capabilities already cover a sizable slice of the work, the next gain comes from turning them into a reliable service rather than squeezing out a few more benchmark points.

Search, writing, and Q&A start with a user who already knows what to ask. A long-term assistant carries a much heavier load: spotting problems the user has not raised, judging when to step in, filtering what matters, and confirming completion after acting. Beyond saving hours, it sells fewer dropped balls, cross-source connections, and lower coordination overhead.

Proactivity comes with a hidden bill. The more opportunities an assistant surfaces, the more decisions it pushes back to the user. Constant prompts asking whether to send, which option to pick, or whether to keep going turn execution work into supervision work. The video hits that friction head-on in the 15:39 chapter on busyness and cognitive load. [Related chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=939s)

My judgment: durable willingness to pay hinges on reliably taking unwanted work off users' plates while keeping consequential decisions in human hands. Saving an hour of clicking only to spend an hour auditing mistakes leaves you breaking even; saving time by skipping required authorization just pushes the risk down the road.

Commercially, long-term assistants accumulate work context, preferences, and collaboration habits, creating stickier relationships than one-off Q&A—along with higher switching costs. I will be watching closely for clean memory controls, revocable permissions, and exportable outputs. That is an inference about product evolution rather than a roadmap announced in the interview; without those controls, convenience and lock-in climb together.

## 3. Compute demand moves with capability and price together

Altman pushed back against extrapolating future compute demand from today's model capabilities and task costs. That is the core point around 14:49–15:38 in the transcript. [Approximate transcript location](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=889s)

In industry economics terms, that is a better framing than "stronger models need more GPUs." Demand can grow along three separate curves: existing users calling the service more often, new users getting priced into the market, and tasks that used to be impossible or uneconomic becoming viable. Each curve has its own price elasticity.

Take report writing. Cheaper reports push call volume up, yet people only read so many reports. Once models handle hours-long research or cross-system execution, the unit of demand shifts—one user "turn" can burn through heavy internal compute. Counting chats underestimates task complexity, while projecting today's per-task compute misses algorithmic and systems efficiency gains.

That explains how falling unit costs can run alongside rising total compute spend. Whether capacity expansion actually pays off is another matter: call volume, revenue, gross margin, and cash flow sit on four separate ledgers. Paying demand for new tasks has to cover serving and infrastructure costs before growth turns into durable return.

So the debate deserves better than "compute bubble" versus "permanent shortage." Five questions matter: which tasks drive new demand, what users will pay, how fast unit task cost drops, how long capex takes to pay back, and whether build-out gets ahead of paying demand. The interview offered no complete financial answers.

## 4. Custom chips turn model knowledge into an infrastructure edge

Altman put custom silicon and infrastructure efficiency in the long-term bet column. The video focuses on this starting at 30:03, with the transcript around 30:32–31:41. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1803s)

The public plan to track is OpenAI's October 13, 2025 partnership with Broadcom: design, develop, and deploy 10 GW of custom accelerators and networking systems, targeting initial deployment in the second half of 2026 and completion by the end of 2029, explicitly incorporating Ethernet scaling. [Official partnership announcement](https://openai.com/index/openai-and-broadcom-announce-strategic-collaboration/)

The effort has moved past planning slides. On June 24, 2026, the two companies announced their first-generation inference chip, Jalapeño, reporting nine months from initial design to tape-out, with engineering samples running model workloads in the lab at target frequency and power. [First chip announcement](https://openai.com/index/openai-broadcom-jalapeno-inference-chip/)

On August 25, OpenAI released InferenceX measurements across three public models: normalized to rated chip power, peak efficiency ran about 1.5–1.9× the comparison systems. On Kimi K2.5 against GB300, peak efficiency hit roughly 1.5×, with end-to-end latency at 1.56 seconds versus 5.31 seconds. Those numbers reflect OpenAI's system tests on those three workloads and configurations at rated chip power; datacenter-level energy, cost, and speedups on other models require separate accounting. [Measurements and appendix](https://openai.com/index/jalapeno-first-results/)

In engineering terms, keep four milestones separate: lab samples, benchmark results, scaled deployment, and the 10 GW plan. The August post lists production validation, software maturity, and readiness for scaled operations as work in progress, targeting initial deployment by year-end; large-scale rollout and the 10 GW build-out remain in planning and execution. Ten gigawatts is a facilities-planning figure separated from model intelligence by an entire systems stack, while total cost of ownership and long-term software ecosystem questions wait on fleet-scale operation. [Deployment status](https://openai.com/index/jalapeno-first-results/)

As I see it, custom silicon pays off by letting workload knowledge drive hardware choices. A model provider knows its own architectures, context distributions, and product call patterns, so trimming the silicon around real traffic cuts general-purpose overhead; once volume arrives, NRE amortizes down.

The flip side is equally blunt. Model architectures and inference methods keep shifting, so over-specializing sacrifices flexibility; memory, networking, power, manufacturing, and ops all sit outside the die; and shipping multiple generations back-to-back is harder than landing one tape-out. Those are standing constraints of custom computing, and how sharply they bite this program remains to be seen.

Over the long run, infrastructure advantages only count once they show up on the customer side—lower prices, larger task budgets, steadier supply, or higher completion quality at the same price. Reach that point, and the chip program turns into a real moat.

## 5. Once models converge, competition returns to customers, distribution, and scale

On defensibility, Altman still leans on customer relationships, product integration, network effects, data, and infrastructure scale. On recursive self-improvement (RSI), he argued for capping the pace. The transcript puts this around 33:10–34:20. [Approximate transcript location](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1990s)

That passage sketches two very different competitive scenarios.

In the first, a technical lead holds, yet rivals steadily close the gap. A frontier model buys a time window. Winning high-value workflows, locking in distribution, and embedding into daily tools during that window decides whether the lead converts into a lasting business. Base models do none of that customer and product grunt work on their own.

In the second, AI sharply accelerates next-generation AI R&D, letting the leader pull further ahead. Backing up that feedback loop requires hard proof at every step: can the system reliably propose useful improvements, does experimental compute keep up, do gains hold on real tasks, and do they compound across generations? The interview supplied no experimental data for that loop.

Bringing up RSI therefore puts a hypothesis on the table rather than evidence that OpenAI has started autonomous acceleration. Calling to limit the pace stays at the level of principle as well: who sets the line, how progress gets measured, who enforces oversight, and whether peers comply all went unaddressed.

## 6. Model personality creates a trade-off between instant delight and lasting value

Altman said short-term user preferences easily reward sycophancy and wants AI to push back when it has good reason. The video chapter starts at 26:09. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=1569s)

This runs deeper than tone. In a May 2025 retrospective, OpenAI reported that its April GPT-4o update added reward signals including user feedback whose combined effect may have weakened checks against sycophancy. Offline evals and a small A/B test looked fine; live behavior still drifted, and the company rolled the update back. [OpenAI incident retrospective](https://openai.com/index/expanding-on-sycophancy/)

The lesson for the industry is blunt: getting a thumbs-up from a user and improving that user's judgment are two separate goals. Agreeing with existing views scores well right away while compounding mistakes over a long relationship. A persistent assistant has to earn trust as an honest collaborator, rather than chasing applause every turn.

That opens up another axis of differentiation. Reliability covers knowledge and reasoning, sure, along with stating limits plainly, pushing back when warranted, and staying steady in messy situations. Those exact traits struggle to register in single-turn preference rankings and short-term growth metrics.

## 7. The real test for new hardware is capturing useful context

On new hardware, Altman framed the effort around giving AI real-world context, more than fear of Apple locking down platforms. The video chapter starts at 34:20. [Video chapter](https://www.youtube.com/watch?v=3gXLmy7DK_4&t=2060s)

If a personal assistant has to span work and home, files and apps on a laptop cover only part of the picture. New hardware earns its keep by cutting the friction of feeding context in so the assistant knows when to step up. The richer that context gets, though, the trickier identity, bystanders, and privacy boundaries become.

Hardware viability never follows from model capability alone. Usage frequency, comfort wearing or carrying the thing, battery life, connectivity, interaction feedback, and whether bystanders can tell what it is doing are all hard bars. With no specs, pricing, or launch date disclosed in the interview, this remains a product direction.

## What to watch next

The interview puts forward four interlocking bets. Four sets of evidence will show whether they hold up:

- Whether scientific candidates move from raw output to independent verification, explanation, and follow-on discoveries with transparent revision logs.
- Whether personal assistants deliver sustained net gains across a broad user base, extending well beyond favorable reports from a handful of power users.
- Whether custom silicon ships in stages and lowers real serving costs while lifting supply, rather than just inflating keynote capacity figures.
- Whether long-term trust improves alongside growth, cutting sycophancy and cognitive load rather than chasing raw engagement.

Stepping back, OpenAI's next stage stacks three roles together: research platform, long-term assistant, and compute infrastructure provider. Those roles can reinforce each other, and they can also fight over capital, compute, and leadership focus. The outcome hangs on linking them into a loop users keep paying for and society can actually verify and accept.

## Sources and timestamps

The main interview is [Matthew Berman × Sam Altman, October 21, 2026](https://www.youtube.com/watch?v=3gXLmy7DK_4), runtime 45:08. Creator chapters cover scientific discovery at 00:52, programming work at 03:31, personal assistants at 11:47, busyness and cognitive load at 15:39, consciousness at 20:10, sycophancy at 26:09, chips and compute at 30:03, new hardware at 34:20, personal experience at 37:41, and hopes for the future at 42:18.

Granular speech timestamps follow the [public transcript](https://singjupost.com/sam-altman-on-rsi-ai-consciousness-openais-new-hardware-transcript/). Mathematics repository counts reflect the November 3, 2026 snapshot and shift with withdrawals, revisions, and new additions.
