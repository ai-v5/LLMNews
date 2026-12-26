---
title: "AI Daily: Amazon releases Ergo weights as two heterogeneous designs move Decode to specialized chips"
date: 2026-12-02T05:34:00+08:00
last_modified_at: "2026-12-22"
summary: "Ergo pairs 1.1T total parameters with 55B active, while AWS and NVIDIA/Cerebras pitch separate heterogeneous inference setups. Also: Rubin cloud availability, Megatron bitwise alignment across CP and a verl pool-sizing step-time reversal."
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
translated_on: "2026-12-22"
source_sha256: "bcf51003fd0ef441d1301750f54be9ae86035cab7ba7b26ece20c23c9c0bb6b2"
---

Chip and model announcements follow the publishers' local December 1 date; code merge times are converted to Beijing time.

## 1. Amazon Ergo: 1.1T/55B sparse MoE, up to 2,200 output tokens/s on Turbo

Amazon released Ergo, an MoE model for coding and agent tasks under its own Amazon Ergo Open-Weights License: 1.1T total parameters, 55B active per token (about 5%), a 1M context and 128K maximum output. Standard Bedrock runs on Trainium3 and reports over 400 output tokens/s. Turbo, in limited preview, pairs Trainium3 Prefill with Decode on a new SRAM chip and reports up to 2,200 output tokens/s. Trainium4 sits on a separate 2027 roadmap, with updated AWS projections over Trainium3 of 10× compute, 5× memory bandwidth and 2× capacity.

Only about 5% of parameters fire per token, yet production deployments still need every routable expert resident and reachable. When sizing heterogeneous pools like this, I would focus on three questions: where expert weights sit, how KV crosses between pools, and what TPOT and tail latency look like at long context. Official numbers cover output rate only; per-chip throughput, useful throughput under concurrency and cost per token still need separate measurement. The reported 96% measures pretraining goodput separately from model FLOPs utilization (MFU), while compute efficiency at fixed loss relies on an undisclosed holdout set and estimates, so any cross-lab ranking will have to wait for a shared public benchmark. [Model announcement](https://www.aboutamazon.com/amazon-ergo) · [Chip announcement](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip)

## 2. NVIDIA × Cerebras: GB300 for Prefill, CS-3 for Decode, KV over RoCE

NVIDIA and Cerebras announced a multiyear collaboration. The initial reference design runs input processing on GB300 NVL72, token generation on Cerebras CS-3 and coordination on NVIDIA Dynamo, while GPU-side Cerebras KVPortal moves KV over RoCE RDMA. Implementation is underway in Cerebras Cloud. The two companies are also exploring NVLink Fusion and MGX, leaving both on the future roadmap outside the currently deployed data path.

That turns heterogeneous Decode into a concrete, measurable handoff: once Prefill finishes, KV gets converted into a format the peer can read and shipped over the network before Decode picks up. Batch size, context length, KV precision and cross-turn reuse all swing that overhead. Right now the announcement covers architecture and partnership status; ranking it against Ergo Turbo's headline speed will require reproducible same-model, same-SLO runs. [Collaboration and reference design](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference)

## 3. AWS Rubin goes live: different baselines for 72 and 8 GPUs

Rubin now has a public buying and benchmarking path. EC2 P7-VeraRubin brings a 72-GPU, single-NVLink-domain UltraServer to Northern Virginia, and P7-Rubin brings 8-GPU instances to Oregon, both via EC2 Capacity Blocks for ML. AWS quotes two sets of spec multipliers: the 72-GPU setup claims 2.3× GPU compute and 2.4× memory bandwidth over P6e-GB300 UltraServer, while the 8-GPU instance claims 2.6× and 2× over P6-B300.

Because the two multipliers anchor to different baselines, read them separately. When selecting hardware, split out three checks: single-NVLink-domain capability, inter-domain fabric and cloud capacity you can actually buy. Headline multipliers capture paper gains on hardware specs; real MFU, effective bandwidth per card and end-to-end speedup on large models still take live benchmarking. [AWS EC2 general availability announcement](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-ec2-p7-verarubin-rubin-available/)

## 4. Nemotron 4 Super gets a roadmap; weights still pending

At GTC Washington, NVIDIA laid out the Nemotron 4 lineup: Super leads in early 2027, followed by Ultra and Lightning. Nemotron 3.5 Decision, aimed at fast agent decisions, is slated for mid-December. The press release cites up to 5× throughput for Super, minus the matched-condition setup needed to re-test it.

At long context, pushing concurrent users per GPU higher while holding task quality matters far more than single-request short-output scores. Track this one as roadmap for now; once models and recipes land, benchmark concurrency and throughput at matched accuracy, context length and latency targets. [NVIDIA GTC announcement](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx)

## 5. Megatron #9653: changing CP stays bitwise identical to CP1 on the supported forward path

At 09:59 Beijing time on December 1, Megatron merged #9653, letting batch-invariant mode turn on a restricted All-Gather CP path. Under TE ≥2.20, FA4 and ordinary softmax, Q stays sharded, K/V are gathered across the CP group and a single unsplit FA4 call handles the causal prefix for each local Q block. On a supported hybrid model slice, the author verified bitwise equality between CP2/4 forwards and CP1 at matching TP. Cross-CP backward gradients were checked within tolerance, while bitwise repeatability with CP fixed was run as a separate test.

That is a handy lever for training-inference alignment debugging: hold weights, inputs, expert routing, TP and kernels steady, flip CP alone and see if log-prob drift starts in attention execution. Gathering full K/V adds communication and buffer overhead. The 256K run used a three-layer Nano-shaped slice with no same-length CP1 control, so full models and other attention variants will need their own checks before rolling out. [Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653)

## 6. verl #8686: 1P3D posts the highest reported throughput and the slowest RL step

At 13:48 Beijing time on December 1, verl merged #8686, adding multiple P/D engines per Ascend node, MooncakeConnectorV1 and training-rank-to-engine mapping. The authors ran Qwen3.5-35B-A3B and SWE-ReBench on a single 16-NPU A3 node and hit a counterexample:

| Config | Reported throughput (tokens/s/die) | Mean generation (min) | Mean step time (min) |
| --- | ---: | ---: | ---: |
| Colocated | 58.5 | 34.7 | 39.8 |
| 1P3D | 68.9 | 48.6 | 52.5 |
| 2P2D | — | — | 43.7 |
| 1P2D | — | — | 38.0 |

1P3D topped local throughput at 68.9 tokens/s/die, yet pushed mean step time up from 39.8 to 52.5 minutes and mean generation time from 34.7 to 48.6 minutes compared with colocated execution. Strong local throughput can still slow RL delivery down.

When evaluating P/D ratios, I recommend tracking useful rollout tokens/s, completed trajectories, P/D wait and handoff latency, sandbox and training waits, weight synchronization and full step time together. The public table reports observed numbers only, leaving equal active resource budgets and exact bottlenecks to be unpacked; 1P2D posted the shortest step here, so check budgets and isolate bottlenecks before carrying it across other workloads. [verl #8686 results and configuration](https://github.com/verl-project/verl/pull/8686)
