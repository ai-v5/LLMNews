---
title: "AI Daily | Nano Banana 3 comes to Search, AWS separates agent permissions"
date: 2026-12-09T05:31:00+08:00
summary: "Six developments: image editing in Search, agent isolation, Perplexity on-device, scientific search, an Ascend GRPO pilot and the Hugging Face SSH cutover."
section: daily
label: "AI News"
tags: [Models, Agents, Inference, Training]
demo: false
permalink: /en/2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/v1/
translated_on: "2026-12-09"
source_sha256: eba9b064b51f4ceb3de2eb4521520fb941203eff8b07a87e29424e5837321559
sources:
  - title: "Google: Nano Banana 3 in Search"
    url: "https://blog.google/products-and-platforms/products/search/nano-banana-3-search/"
  - title: "AWS: Strands Box on AgentCore"
    url: "https://aws.amazon.com/blogs/machine-learning/deploy-ai-agents-with-layered-policy-governed-isolation-using-strands-box-on-amazon-bedrock-agentcore-runtime/"
  - title: "NVIDIA: Perplexity Computer across cloud and device"
    url: "https://blogs.nvidia.com/blog/perplexity-computer-accelerated-computing-productivity/"
  - title: "Ai2: SPECTER3 and SPECTER-Bench"
    url: "https://huggingface.co/blog/allenai/specter3"
  - title: "verl: DeepSeek-V4.1-Flash Ascend training proposal"
    url: "https://github.com/verl-project/verl/pull/9104"
  - title: "verl: Pinned training launcher"
    url: "https://github.com/menjiantong/verl/blob/3ac4ced8090379900b6d5af90794d4285185d279/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh"
  - title: "Hugging Face: SSH host-key rotation"
    url: "https://huggingface.co/blog/ssh-post-quantum"
layout: post
lang: en
version_of: /en/2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/
alternate: /2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/v1/
---

Coverage: December 8 05:31 to December 9 05:31, 2026, Beijing time (UTC+8). Source dates use the publisher’s date; a date-only source does not establish an exact release time.

## Three things to know

- **Models:** Google is bringing Nano Banana 3 into Search. Users can create or edit an image without opening a separate tool first.
- **Systems:** AWS separates an agent's execution boundary, tool permissions and credentials. NVIDIA describes which parts of Perplexity run locally and which run in the cloud.
- **Training:** A verl contributor published a 64-chip Ascend recipe for GRPO on DeepSeek-V4.1-Flash. A 100-step run and the ability to resume after an interruption are separate tests.

## 1. Google brings Nano Banana 3 to Search

**What happened:** On December 8, Google announced it had begun rolling out Nano Banana 3 in Search. Users can upload and edit images from the search box or AI Mode, and create images through Google Lens. Google reports better instruction following, character consistency and handling of real-world subjects, plus support for transparent backgrounds. Availability covers supported AI Mode locations and languages for signed-in users aged 18 or older.

**Why it matters:** Image editing is closer to where users already search or take a photo. A practical test is whether the model can change a selected region while preserving faces, text and layout elsewhere. Google's examples do not establish a general edit success rate.

Source: [Google, December 8](https://blog.google/products-and-platforms/products/search/nano-banana-3-search/).

## 2. AWS separates agent isolation, authorization and credentials

**What happened:** On December 8, AWS detailed how to deploy Strands Box on Bedrock AgentCore Runtime. A Firecracker microVM isolates each session. Inside it, Box and Dogwood govern paths, commands and tool calls. Outside it, AgentCore Gateway attaches credentials to allowed tool requests. An optional private VPC further restricts network egress.

**Why it matters:** A virtual machine separates sessions but cannot decide what a business operation should be allowed to do. The surrounding system should be able to reject the wrong tool call even when the model chooses it. Verify isolation, each connector's authorization and credential placement separately. The announcement does not provide a matched end-to-end latency comparison.

Source: [AWS, December 8](https://aws.amazon.com/blogs/machine-learning/deploy-ai-agents-with-layered-policy-governed-isolation-using-strands-box-on-amazon-bedrock-agentcore-runtime/).

## 3. NVIDIA explains where Perplexity Computer runs

**What happened:** On December 8, NVIDIA said that Perplexity's core search engine, live index and API run on NVIDIA GPUs in the cloud, with Dynamo, FlashInfer and custom CuTeDSL kernels. On DGX Spark, Portable Computer supports local orchestration via Nemotron 3.5 Bolt and local speech recognition. Teams can enable escalation to cloud models when they need broader research.

**Why it matters:** An agent may keep one workflow local and use a separate cloud path for outside research. Evaluate where the code, document content and tool calls go in each workflow. NVIDIA describes adoption, but does not provide matched local latency, throughput or total cost figures.

Source: [NVIDIA, December 8](https://blogs.nvidia.com/blog/perplexity-computer-accelerated-computing-productivity/).

## 4. Ai2 releases SPECTER3 for scientific and patent search

**What happened:** On December 8, Ai2 released four scientific embedding models from 270 million to 4 billion parameters, alongside SPECTER-Bench. In the author's candidate-ranking evaluation on 54 test sets, SPECTER3-base averaged 0.828 nDCG@10 versus 0.721 for SPECTER2. In full-pool retrieval on 48 test sets, they reached 82.4% and 67.1% Recall@100, respectively.

**Why it matters:** A research agent has to find the evidence before it can answer. A citation link is one signal; finding an answer-bearing passage or prior art for a patent claim is a different task. The metrics also answer different questions: how well the model ranks a shortlist and whether it misses relevant documents from the full pool. These are author-reported results; validate them on the target corpus.

Source: [Ai2, December 8](https://huggingface.co/blog/allenai/specter3).

## 5. A verl proposal documents a 64-chip DeepSeek-V4.1-Flash GRPO pilot

**What happened:** An open PR submitted December 8 reports 100 GRPO steps on Ascend 910, using DAPO-Math-17K, training batch size 64 and a maximum response length of 6,144 tokens. The pinned launcher shows four nodes with 16 chips each. Trainer and rollout are colocated: 64 logical ranks on each side do not mean 128 physical chips. The recipe uses BF16 and packs text into TND with trainer-side KV AllGather CP4.

**Why it matters:** The public recipe specifies sequence settings, node count and memory tradeoffs, but training checkpoints are disabled and host Adam state cannot yet be restored by this optimizer. The PR is still open and reports no absolute step time. Test checkpoint recovery after killing the process before counting this as a production-ready long-run recipe.

Sources: [verl PR #9104, December 8](https://github.com/verl-project/verl/pull/9104) · [Pinned launcher](https://github.com/menjiantong/verl/blob/3ac4ced8090379900b6d5af90794d4285185d279/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh).

## 6. Hugging Face announces an SSH host-key rotation

**What happened:** On December 8, Hugging Face announced that it plans to rotate the SSH host keys for hf.co, ssh.hf.space and ssh.hf.jobs at **09:00 UTC on December 9 (17:00 Beijing time)**. Each new set includes a post-quantum key. Supported conventional user keys do not need replacement solely because of this host-key rotation.

**Why it matters:** Teams that fetch weights over SSH or pin host keys in CI may see an identity mismatch at cutover. Check and update trusted fingerprints against the official notice and keep strict checking on. Pipelines that do not use SSH are not directly affected by this SSH change.

Source: [Hugging Face, December 8](https://huggingface.co/blog/ssh-post-quantum).
