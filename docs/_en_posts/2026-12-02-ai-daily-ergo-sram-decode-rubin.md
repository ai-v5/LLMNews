---
title: "AI Daily: Amazon releases Ergo weights as two heterogeneous systems move Decode to specialized chips"
date: 2026-12-02T05:34:00+08:00
last_modified_at: '2026-12-26'
summary: "Ergo has 1.1T total and 55B active parameters. AWS and NVIDIA/Cerebras present two heterogeneous inference designs. Also in this issue: Rubin cloud availability, numerical alignment for long-context training and an RL example where the fastest pool throughput has the slowest step."
section: daily
label: "AI systems daily"
tags: ["Amazon Ergo","Trainium3SR","Cerebras","Rubin","Megatron","verl"]
demo: false
sources:
  - title: "Amazon: Ergo model and evaluations"
    url: "https://www.aboutamazon.com/amazon-ergo"
  - title: "Amazon: Trainium3SR and Trainium4"
    url: "https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip"
  - title: "NVIDIA and Cerebras: Heterogeneous inference reference design"
    url: "https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference"
  - title: "AWS: General availability of EC2 Rubin instances"
    url: "https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-ec2-p7-verarubin-rubin-available/"
  - title: "NVIDIA: Nemotron 4 and open-model release schedule"
    url: "https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx"
  - title: "Megatron-LM #9653: All-Gather Context Parallelism"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9653"
  - title: "verl #8686: Multiple P/D engines on one node"
    url: "https://github.com/verl-project/verl/pull/8686"
permalink: /en/2026/12/02/ai-daily-ergo-sram-decode-rubin/
translated_on: '2026-12-26'
source_sha256: 93383c82c83e138b5178cfbcfeff4fa3dfa8e1a0fe70665528dd7ee043bfe8db
editorial_version: v2
---


**Information cutoff: December 2, 2026 at 05:34 Beijing time.** Chip and model announcements use the publishers' local December 1 date. Code merge times are converted to Beijing time.

## 1. Amazon Ergo: 1.1T/55B sparse MoE, up to 2,200 output tokens/s on Turbo

**What happened.** Amazon released Ergo, an MoE for coding and agent tasks, with 1.1T total parameters, 55B active per token, a 1M context and 128K maximum output. The weights use the company's Amazon Ergo Open-Weights License. Standard Bedrock inference runs on Trainium3, with a reported rate above 400 output tokens/s. Turbo, in limited preview, pairs Trainium3 Prefill with Decode on a new SRAM chip and reports up to 2,200 output tokens/s. Trainium4 is a separate 2027 roadmap. Updated vendor projections relative to Trainium3 are 10× compute, 5× memory bandwidth and 2× capacity.

Only about 5% of parameters fire per token, yet production deployments still need every routable expert resident and reachable. For heterogeneous pools, ask where expert weights reside, how KV crosses pools and what TPOT and tail latency look like at long context. Vendor output rates alone establish neither per-chip throughput, useful throughput under concurrency nor cost per token. Amazon's reported 96% pretraining goodput also differs from model FLOPs utilization. Its compute efficiency at fixed loss relies on an undisclosed holdout set and estimates, preventing a standardized cross-lab ranking. [Model announcement](https://www.aboutamazon.com/amazon-ergo) · [Chip announcement](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip)

## 2. NVIDIA × Cerebras: GB300 for Prefill, CS-3 for Decode, KV over RoCE

NVIDIA and Cerebras announced a multiyear collaboration. The initial reference design runs input processing on GB300 NVL72, token generation on Cerebras CS-3 and coordination on NVIDIA Dynamo, while GPU-side Cerebras KVPortal moves KV over RoCE RDMA. Implementation is underway in Cerebras Cloud. The two companies are also exploring NVLink Fusion and MGX, leaving both on the future roadmap outside the currently deployed data path.

**Why it matters.** The design makes the handoff in heterogeneous Decode measurable. After Prefill, KV must be converted into a representation the receiver can consume and then transferred before Decode continues. Batch size, context length, KV precision and cross-turn reuse all swing that overhead. The announcement gives no reproducible same-model, same-SLO data to rank it against Ergo Turbo's advertised figures. [Collaboration and reference design](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference)

## 3. AWS Rubin is generally available, with different regions and baselines for 72 and eight GPUs

**What happened.** EC2 P7-VeraRubin offers a 72-GPU, single-NVLink-domain UltraServer in Northern Virginia. P7-Rubin offers eight-GPU instances in Oregon. Both use EC2 Capacity Blocks for Machine Learning. Against a P6e-GB300 UltraServer, AWS gives the 72-GPU configuration 2.3× GPU compute and 2.4× GPU memory bandwidth. Against P6-B300, the eight-GPU figures are 2.6× and 2× respectively.

**Why it matters.** Rubin now has a public purchasing and benchmarking path. System selection should distinguish single-domain NVLink, inter-domain networking and cloud capacity available to buy. The multipliers use different baselines and cannot directly establish measured model MFU, effective bandwidth per card or end-to-end speedup. [AWS EC2 general availability announcement](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-ec2-p7-verarubin-rubin-available/)

## 4. Nemotron 4 Super gets a roadmap; weights still pending

**What happened.** NVIDIA announced Nemotron 4 at GTC Washington. Super is expected first in early 2027, followed by Ultra and Lightning. Nemotron 3.5 Decision for rapid agent decisions is planned for mid-December. The release claims up to 5× throughput for Super but omits enough matched-condition detail for independent testing.

**Why it matters.** Increasing users per GPU while preserving task quality at long context matters more than fast short output for a single request. Once models and recipes are available, measure concurrency and throughput at matched accuracy, context and latency constraints. This announcement establishes a roadmap, with open-weight delivery still ahead. [NVIDIA GTC announcement](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx)

## 5. Megatron: Changing CP can preserve bitwise CP1 forward results on the supported path

At 09:59 Beijing time on December 1, Megatron merged #9653, letting batch-invariant mode turn on a restricted All-Gather CP path. Under TE ≥2.20, FA4 and ordinary softmax, Q stays sharded, K/V are gathered across the CP group and a single unsplit FA4 call handles the causal prefix for each local Q block. On a supported hybrid model slice, the author verified bitwise equality between CP2/4 forwards and CP1 at matching TP. Cross-CP backward gradient checks used tolerances. Repeated executions with CP fixed were tested separately for bitwise equality.

**Why it matters.** To align training and inference, fix weights, inputs, expert routes, TP and kernels, then vary CP alone to see whether attention execution introduces log-prob discrepancies. Gathering full K/V adds communication and buffer overhead. The 256K test used a three-layer Nano-shaped slice without a same-length CP1 control. It cannot establish performance or equality for a full model or arbitrary attention type. [Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653)

## 6. verl: The pool with the highest reported throughput had the slowest RL step

At 13:48 Beijing time on December 1, verl merged #8686, adding multiple P/D engines per Ascend node, MooncakeConnectorV1 and training-rank-to-engine mapping. The authors tested Qwen3.5-35B-A3B and SWE-ReBench on one 16-NPU A3 node. 1P3D achieved the highest tabulated throughput, 68.9 tokens/s/die versus 58.5 when colocated. Yet mean step time rose from 39.8 to 52.5 minutes, and mean generation time from 34.7 to 48.6 minutes. 2P2D took 43.7 minutes and 1P2D took 38.0 minutes.

**Why it matters.** Local throughput cannot substitute for completed RL work per unit time. When evaluating P/D ratios, I recommend tracking useful rollout tokens/s, completed trajectories, P/D wait and handoff latency, sandbox and training waits, weight synchronization and full step time together. The public table does not establish equal active resource budgets for every design or isolate the bottleneck, so it cannot identify 1P2D as universally best. [verl #8686 results and configuration](https://github.com/verl-project/verl/pull/8686)
