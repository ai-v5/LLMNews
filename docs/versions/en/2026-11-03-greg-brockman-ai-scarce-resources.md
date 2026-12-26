---
title: "Greg Brockman on What Becomes Scarce When Answers and Code Get Cheaper"
date: 2026-11-03T13:23:00+08:00
summary: "Across scientific discovery, life-sciences products, persistent agents and cybersecurity, falling generation costs change the value of verification, data and reliable delivery."
section: explainer
label: "Interview analysis"
tags: ["Agents", "Life sciences", "Software industry"]
demo: false
sources:
  - title: "Original interview video"
    url: "https://www.youtube.com/watch?v=AwuTTOJGEi0"
  - title: "Publisher’s episode page and chapters"
    url: "https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163"
  - title: "Full machine transcript"
    url: "https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman"
  - title: "OpenAI mathematics repository"
    url: "https://github.com/openai/math"
  - title: "AI safety via debate"
    url: "https://openai.com/index/debate/"
  - title: "GPT-Rosalind announcement and updates"
    url: "https://openai.com/index/introducing-gpt-rosalind/"
  - title: "Orchestra Bio acquisition announcement"
    url: "https://openai.com/index/openai-to-acquire-orchestra-bio/"
  - title: "Dots product announcement"
    url: "https://openai.com/index/introducing-dots/"
  - title: "GPT-6 announcement"
    url: "https://openai.com/index/gpt-6-for-everyone/"
  - title: "OpenAI security sprint announcement"
    url: "https://openai.com/index/preparing-our-next-security-sprint-to-harden-openai/"
  - title: "Daybreak support program"
    url: "https://openai.com/index/daybreak-for-frontline-defenders/"
permalink: /en/2026/11/03/greg-brockman-ai-scarce-resources/v1/
translated_on: "2026-12-03"
source_sha256: 2d8f813d700c3cadb721d1f49510b0c3efc4ee4603f1282c196cb2de689b9a6d
layout: post
lang: en
version_of: /en/2026/11/03/greg-brockman-ai-scarce-resources/
alternate: /2026/11/03/greg-brockman-ai-scarce-resources/v1/
---

On October 15, 2026, OpenAI cofounder and president Greg Brockman discussed three seemingly distant subjects on No Priors: scientific discovery, personal agents that work continuously, and cybersecurity. Taken together, they reveal an industry shift. Producing an answer, a proof or a piece of code is getting easier. Verifying it, putting it to work and earning trust over prolonged use remain expensive.

Model capability still matters. Indeed, improvements expose bottlenecks that generation once obscured. Research needs new data and experiments. Agents need lasting authorization and working relationships. Software needs security and reliability. Brockman’s next stage involves both models entering more fields and value shifting from individual outputs to the entire process of getting work done.

**Sources.** The [original video](https://www.youtube.com/watch?v=AwuTTOJGEi0) is the primary source. We checked the [publisher’s episode page and chapters](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) and read the full public [machine transcript](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman). The transcript has not been checked sentence by sentence against the audio. We therefore paraphrase it and do not treat it as an official verbatim record. Timestamps follow the publisher’s chapters and locate topics only. We checked material figures against original announcements. Later disclosures are dated so that readers can distinguish them from what Brockman had disclosed at the time.

## 1. Does scientific AI produce new knowledge, or help people understand it?

Chapters: 01:11 progress in mathematics, 05:55 communication and oversight.

Brockman believes AI can already produce new knowledge, though it has yet to establish major new theories. He places equal weight on whether humans can understand the results. That distinction deserves more attention than another tally of problems solved. [Interview transcript](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

First consider the count. As checked on November 3, OpenAI’s mathematics repository listed **721 manuscripts in 373 result groups**. A single group can include a main result, supporting arguments, corollaries or an alternative proof. The repository says results are at different stages of verification and should be treated as primary research material. About 42% of top-level results have formal proofs. These counts do not amount to 721 major conjectures accepted by mathematicians, and the program’s promotional “nearly 400” cannot be read as a list of centuries-old problems. [OpenAI mathematics repository](https://github.com/openai/math)

For the industry, scientific AI creates value at three levels:

- **Generating candidates.** A model finds a previously unstated solution, relationship or hypothesis.
- **Establishing a credible conclusion.** The result survives formal checks, expert review, replication or experimental testing.
- **Building transferable understanding.** Researchers extract tools, concepts or research directions they can apply to other problems.

One counter cannot measure all three. Many candidates may indicate stronger exploration or a verification backlog. A correct result may leave people unsure why it matters. Novelty alone need not change how a field conducts research.

Research platforms therefore need measures beyond manuscripts per hour. How many valuable results pass review per unit of compute? How long do experts take to understand them? Do other researchers subsequently use them? As generation gets cheaper, tools for screening, checking and absorbing results may be worth more than higher generation throughput.

This helps explain why the conversation moved from mathematics to oversight. Letting a more capable system supply an elegant account of its own work is insufficient. OpenAI’s 2018 debate research had systems expose problems in one another’s arguments and people judge specific disputes. The original work explicitly acknowledged that correctness was not guaranteed and human biases and judgment could remain limiting factors. [AI safety via debate](https://openai.com/index/debate/)

The commercial opportunity extends beyond explaining a model to reducing the expert time needed for sound judgment. The risk is equally concrete. Systems sharing a blind spot can appear to cross-check each other without adding independent evidence. Assess oversight tools by errors detected and actual review outcomes, beyond the display of a lively exchange.

## 2. Biology will follow its own curve, shaped by the data available

Chapters: 07:45 biological data bottlenecks, 11:28 drug discovery, 14:18 regulation.

Brockman did not extrapolate progress in mathematics into an imminent breakthrough across biology. Natural-language proofs are hard to check too, so “math is easy to verify” is an incomplete explanation. In biology, central questions include whether enough data exist and whether researchers can acquire what is missing. [Interview transcript](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

That changes how to assess AI in drug development. Models can propose interesting hypotheses faster. If only new experiments can resolve the most important uncertainty, extra compute will not accelerate discovery proportionately. Experimental design, sample quality, measurement methods and feedback cycles jointly determine what the model can learn next.

This suggests a more informative division of labor:

- Model providers expand the range of search and reasoning.
- Experiment and data platforms determine which questions can receive reliable feedback.
- Drug developers determine whether a scientific lead can move through later research, manufacturing and clinical stages.

One company may integrate these capabilities or several may collaborate. In either case, additional model calls cannot substitute for distinctive, credible experimental data that can be updated continuously. The competitive advantage to track is the quality of the learning process between models and experiments. An isolated benchmark leaderboard says little about it.

OpenAI has already taken concrete product steps. Released on **April 16, 2026**, GPT-Rosalind supports life-sciences research, including literature and data synthesis, hypothesis generation and experiment planning. A **September 11** update announced the end of research preview and access for eligible organizations. Life sciences was already a product direction before the interview. Availability and improved drug development outcomes still require different evidence. [GPT-Rosalind announcement and updates](https://openai.com/index/introducing-gpt-rosalind/)

A more revealing development came five days after the interview. On **October 20**, OpenAI announced its acquisition of Orchestra Bio, combining a drug development coordination platform with Rosalind. The announcement covers molecular design as well as dependencies between research tasks, teams, external partners and timelines, such as a manufacturing problem affecting the scheduling of subsequent trials. [Orchestra Bio acquisition announcement](https://openai.com/index/openai-to-acquire-orchestra-bio/)

One industry interpretation is that OpenAI is moving from helping researchers think to helping R&D organizations advance projects. The former improves knowledge-work productivity. The latter must also handle changing information, cross-team coordination and boundaries of responsibility. The value proposition and sales process differ.

Faster document generation is a weak test of that strategy. Better evidence would show fewer unproductive experiments, earlier identification of projects unworthy of further investment, less handoff rework and ultimately improved reproducible R&D outcomes. An acquisition and a release establish direction. The outcomes remain to be demonstrated.

Brockman also qualified his regulatory optimism. Changing existing processes first requires evidence of better outcomes. He did not claim that model predictions can already replace clinical trials. [Interview transcript](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

Preparing materials, analyzing research and producing clinical evidence are distinct layers. Faster paperwork can shorten some waits, while uncertainty over human efficacy and long-term safety remains. Combining these under “improved R&D efficiency” can exaggerate near-term commercial results and understate how hard it is to change the production of clinical evidence.

## 3. Persistent agents take responsibility for unfinished work

Chapters: 16:51 proactive agents, 19:19 work and consumer use.

The program discusses Dots as continuously available agents that take initiative. [Publisher’s episode description](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) The industry shift concerns the relationship: a user once initiated each request, while the system now keeps track of a piece of work.

In traditional Q&A, users remember the next step, decide when to ask again and bring back the context. An effective persistent agent takes on that organizational cost. It retains unfinished tasks, reconsiders when conditions change and returns decisions to the person when needed.

The **September 29** Dots announcement already described this direction. Powered by GPT-6 Astra, agents have cloud computers and can work continuously toward a goal. The announcement also previewed dedicated organizational agents with independent identities and deeper business-system integration. That was a future direction, separate from broadly deployed features. [Dots announcement](https://openai.com/index/introducing-dots/)

If this product format takes hold, evaluation will change. One successful demo offers little evidence of sustained responsibility. More revealing questions include:

- Must users keep reminding it about the same task?
- When circumstances change, does it revise its judgment or carry on with an obsolete plan?
- Does it free user attention, or generate more notifications to handle?
- Can it stop in time and explain why when authorization is insufficient, information conflicts or consequences are serious?

These qualities differ from single-turn model scores. In some jobs, a slightly weaker answerer that handles commitments and exceptions reliably may be more valuable than a system that occasionally dazzles. Persistent operation also magnifies mistakes. An error can propagate over time and across collaborators, extending beyond the original text.

Competition among agent products may shift from the range of actions a model can demonstrate to the responsibilities users feel comfortable entrusting to it. Breadth makes a good demo. Entrusted responsibility is closer to lasting use and willingness to pay. This is an interpretation of product economics. The interview offers no market validation for it.

## 4. Consumers and enterprises may share an assistant interface while facing different economics

Chapter: 19:19 consumer and work agents.

Brockman sees personal and work assistants as parts of a continuous experience. He also distinguishes the compute economics of low-cost, high-volume services from those of high-value professional work. [Interview transcript](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

That is more precise than predicting a merger of consumer and enterprise products. People do not naturally split their attention between two systems, but individual preferences and organizational authorization remain distinct. A person may want fewer interruptions and more initiative. A business must also establish data ownership, who can act on its behalf and which information and permissions to revoke when an employee leaves.

The economics pull in different directions. An occasional, low-value task cannot support extensive background compute. A task that saves a highly paid expert time may justify considerable expense. One configuration for everyone either underserves demanding tasks or makes average costs hard to control.

A unified entry point can therefore support different service levels. Differences may extend beyond model names to how much time an agent devotes to a task, how often it checks, how long it waits and which completion guarantees it provides. Can users understand these differences and connect price to value? Hiding every cost inside one subscription price leaves that question unresolved.

Scale demonstrates a distribution advantage, with economics still to prove. On **October 7**, OpenAI reported that more than **1.2 billion people** used ChatGPT weekly. That company-disclosed weekly audience is separate from paying users, enterprise seats and Dots users. It cannot establish comparable adoption of persistent agents. [GPT-6 announcement](https://openai.com/index/gpt-6-for-everyone/)

A large existing audience lowers the cost of finding users for a new product. The harder question is whether users will supply the context an agent needs and entrust it with important work. That requires trust and sustained results beyond existing traffic.

## 5. What “the best interface is no interface” means for software and design

Chapter: 22:02 evolving interfaces.

The program highlights Brockman’s view of changing interfaces. [Publisher’s episode description](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) Reading it as a prediction that only chat boxes will remain misses the change.

OpenAI’s Intelligent UI, announced before the interview, offers a concrete interpretation. It can organize text, charts, buttons and forms around a question, using simple text when that suffices. Its implementation combines native components and progressive presentation, letting a model begin answering while continuing to reason. [Intelligent UI product description](https://openai.com/index/gpt-6-for-everyone/)

This reduces the burden of adapting to fixed software workflows while retaining useful visual and interactive elements. A temporary comparison view may serve several choices better than a long answer. A consequential action still benefits from visible status and confirmation. The interface becomes working material assembled for a task.

The effect on software will be selective. A product whose main value is arranging fixed fields on a page is more exposed to a new interaction layer. Authoritative business records, complex working relationships, industry rules and reliable execution retain value as interfaces change.

The distribution of value now depends on which system owns the user relationship and task entry point, and whether underlying services still earn revenue from distinctive capabilities. Flexible interfaces leave business responsibilities intact. As work crosses applications, users need clearer visibility into information used, constraints encountered and results awaiting confirmation.

One tension often goes unnoticed. Beginning an answer sooner reduces waiting while tempting people to rely on a provisional judgment. Progressive responses should be evaluated by whether they distinguish early findings from final conclusions and can correct an initial impression, alongside time to first character. This creates a new design responsibility.

## 6. A cybersecurity window matters only if defenders turn time into repairs

Chapter: 26:08 cybersecurity.

Brockman sees an opportunity for defenders to harden existing systems before frontier capabilities spread. He does not claim a permanent victory. [Publisher’s episode description](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) This is a timing strategy: access to a model gives a temporary advantage that dissipates as capabilities diffuse unless defenders turn it into lower real-world risk.

Two speeds matter. One is how quickly a system discovers problems. The other is how quickly an organization confirms them, schedules repairs and deploys safely. Improving the first can make the second the bottleneck. Large volumes of reports can consume scarce engineering and maintenance resources, even before they yield any security benefit.

A later first-party disclosure clarifies the organizational investment discussed in the interview. On **November 2**, OpenAI said **25% of its product engineers** had participated in its previous internal security sprint and that another was in preparation. The announcement specifies product engineers. Variations in the machine transcript cannot turn this into a quarter of the entire workforce, nor does one sprint imply a permanent allocation. [OpenAI security sprint announcement](https://openai.com/index/preparing-our-next-security-sprint-to-harden-openai/)

The figure matters because it puts security into the product organization’s resource allocation. When repairs require understanding business logic and changing existing systems, a security team with better tools still needs product engineers. Improved models may lead companies to treat security as continuous product maintenance rather than a peripheral inspection.

Access to the strongest available model is insufficient evidence of completion. Finding no additional issues means only that none were found under current capabilities, coverage and conditions. A new model, changed system or new use pattern can change the result.

The better enterprise measure is sustained risk reduction: were critical problems actually fixed, did repairs disrupt existing services, do similar problems recur and are any critical systems still unowned? These measures better capture benefits to users and society than cumulative discovery counts or publicity for a single sprint.

## 7. Security spending overtaking software spending is a forecast about where value goes

Chapter: 32:55 changes in security investment.

Brockman’s sharpest prediction is that security spending may far exceed the cost of software itself as generating software gets cheaper. He acknowledges that the prediction could be wrong. [Interview transcript](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

The underlying argument is that customers buy more than code. They need code that works reliably in real conditions and someone accountable for the consequences. As production cost falls, verification, governance and assurance may capture a larger share of value.

A larger share differs from higher absolute spending. Software spending also has a moving denominator. If companies produce far more software at lower prices, code volume and operating environments may expand rapidly. If security becomes part of an existing platform, budget categories change. This forecast cannot directly size a market or prescribe one budget ratio for every company.

OpenAI’s **$1 billion** commitment to defenders is a verifiable action with a specific scope. Its **September 3** announcement describes a global program centered on subsidized Daybreak use, with training, technical support and partnerships. It aimed to use the support allocation over the following six months. The commitment is distinct from cash already paid to institutions or recognized product revenue. [Daybreak support program](https://openai.com/index/daybreak-for-frontline-defenders/)

Whether subsidy works depends on under-resourced institutions turning model capabilities into maintainable improvements. Free or low-cost compute covers part of the expense. Staffing, processes and long-term maintenance still require ownership. Technical support and partner networks may therefore be essential to actual outcomes.

## 8. What evidence would test these industry directions?

The interview and public actions suggest three paths at different stages:

**Science has models and research artifacts, with stronger domain outcomes still to prove.** Mathematical results require continuing review and adoption. Life-sciences products have launched and the acquisition extends their workflow ambitions. Neither establishes a structural change in drug development duration or success rates.

**Agents have a new product format, with long-term use still to prove.** Persistent work and dynamic interfaces have concrete products behind them. The test is whether people worry less, do less rework and consistently entrust important tasks to agents. Distribution reach and successful demos provide different evidence from agent adoption and long-term reliability.

**Security has organizational investment and support programs, with durable risk reduction still to prove.** Engineer participation and subsidy size indicate priority. The desired outcome is more critical problems reliably fixed, including in under-resourced organizations.

Across all three, how do people retain effective judgment? The publisher lists human direction as the interview’s closing theme. [Episode chapters and description](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) In practice, a confirmation button is insufficient. People need to know their choices, the strength of the evidence and the consequences of action. They must have a practical ability to refuse or change course.

The most distinctive observation in the interview is more specific than a forecast of universal acceleration. As generation improves rapidly, scarcity shifts toward the things that make outputs useful and trustworthy: experimental data, expert judgment, organizational coordination, reliable delivery and trust.

How well model providers connect those activities will determine how far they can go. Whether professional organizations control irreplaceable parts of the process will determine how much agency they retain. In the coming years, competition may turn on who can demonstrate that more work has actually been completed.

## Original interview and verification index

- [Original No Priors video](https://www.youtube.com/watch?v=AwuTTOJGEi0), October 15, 2026.
- [Publisher’s episode page](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163): 01:11 mathematics, 05:55 oversight, 07:45 biological data, 11:28 drug discovery, 14:18 regulation, 16:51 Dots, 19:19 consumer and work, 22:02 interfaces, 26:08 security, 32:55 investment, 35:49 human control.
- [Full machine transcript](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman), used for coverage of the complete discussion. It was not checked against the audio sentence by sentence, and its timeline differs from the publisher’s chapters. It is unsuitable for precise video seeking.
- Figures and product status checked through November 3, 2026. The principal figures are 721 manuscripts, 373 result groups, about 42% formalization coverage, over 1.2 billion weekly users, 25% of product engineers and a $1 billion support commitment. The body explains each figure’s scope. We exclude unverified drug development costs mentioned in the interview from industry statistics.
