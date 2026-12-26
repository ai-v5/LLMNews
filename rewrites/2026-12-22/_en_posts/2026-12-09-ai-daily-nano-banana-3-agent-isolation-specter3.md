---
title: "AI Daily | Nano Banana 3 enters Search, AWS splits agent permissions"
date: 2026-12-09T05:31:00+08:00
summary: "Six updates: image editing in Search, three-layer agent isolation, Perplexity's device-cloud split, SPECTER3 search baselines, an Ascend GRPO pilot and Hugging Face's SSH host-key rotation."
last_modified_at: "2026-12-22"
section: daily
label: "AI News"
tags: [Models, Agents, Inference, Training]
demo: false
permalink: /en/2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/
translated_on: "2026-12-22"
source_sha256: "aa37fbb4df84148fe027f89cb80c31999cc4ecb19f6b9c0d798145e6a4b58886"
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
---

Coverage: December 8 05:31 to December 9 05:31, 2026 (Beijing time, UTC+8). Dates follow each publisher's own listing.

## What stands out today

- Model entry point: Google is putting Nano Banana 3 straight into the search box, AI Mode and Lens, moving creation and edits inside the search flow instead of a separate tool.
- System boundaries: AWS splits agent execution isolation, tool authorization and credential handling into three layers. NVIDIA also spells out Perplexity's device-cloud split, showing what stays local and what goes to the cloud.
- Training recipe: A verl contributor shared a 64-chip Ascend GRPO script for DeepSeek-V4.1-Flash. A 100-step run works, but checkpoints are off and Adam state cannot be restored yet, leaving resume-on-failure as the gap before long runs.

## 1. Google rolls out Nano Banana 3 in Search

Image editing is now a step closer to search and camera capture. On December 8, Google started rolling out Nano Banana 3 across regions and languages where AI Mode is available, for signed-in users aged 18 or older. The search box and AI Mode now let you upload an image and keep editing it; Google Lens adds a creation entry point too.

Google says this release improves instruction following, character consistency and real-world subject handling, and adds transparent background output. For product evaluation, I would start with local-edit stability: once you change a target region, do the faces, text and layout elsewhere stay intact? Google's post shows side-by-side examples, so run your own sample set to measure real-world success rates.

Source: [Google, December 8](https://blog.google/products-and-platforms/products/search/nano-banana-3-search/).

## 2. AWS splits agent isolation, authorization and credentials

A VM keeps sessions apart, not unauthorized business actions. On December 8, AWS walked through running Strands Box on Bedrock AgentCore Runtime with three distinct boundaries: a Firecracker microVM isolates each session; Box and Dogwood inside the sandbox govern file paths, commands and tool calls; and AgentCore Gateway outside the sandbox attaches credentials to permitted requests. An optional private VPC tightens network egress further.

The split gets the core threat model right: even if the model picks the wrong tool, the outer layer can still reject the call. During design review, test session isolation, per-connector permissions and credential placement (always outside the sandbox) separately. The post focuses on security architecture and does not include matched end-to-end latency numbers.

Source: [AWS, December 8](https://aws.amazon.com/blogs/machine-learning/deploy-ai-agents-with-layered-policy-governed-isolation-using-strands-box-on-amazon-bedrock-agentcore-runtime/).

## 3. NVIDIA lays out Perplexity Computer's device-cloud split

In practice, "local agents" are usually hybrid. On December 8, NVIDIA explained that Perplexity's core search, live index and API stay on NVIDIA GPUs in the cloud, running Dynamo, FlashInfer and custom CuTeDSL kernels. On the device side, Portable Computer on DGX Spark handles local orchestration with Nemotron 3.5 Bolt alongside local ASR; when a task calls for broader research, users can turn on cloud models.

For teams adopting a similar setup, the job is mapping every data path cleanly: local orchestration stays on the box, while outside research and cloud inference travel a separate route. During rollout, audit where code, document contents and tool calls actually end up. This case study skips matched local latency, throughput and total cost comparisons.

Source: [NVIDIA, December 8](https://blogs.nvidia.com/blog/perplexity-computer-accelerated-computing-productivity/).

## 4. Ai2 releases SPECTER3 to sharpen paper and patent search baselines

Research assistants usually stumble on finding the right evidence, not writing the answer. On December 8, Ai2 released four scientific embedding models ranging from 270 million to 4 billion parameters, paired with SPECTER-Bench. In the authors' benchmarks, SPECTER3-base averages 0.828 nDCG@10 across 54 candidate-ranking test sets, up from 0.721 for SPECTER2. Across 48 full-pool retrieval test sets, Recall@100 climbs from 67.1% on SPECTER2 to 82.4%.

Keep the two metrics separate: nDCG@10 grades shortlist ranking, while Recall@100 checks whether full-pool search drops relevant documents. Different retrieval tasks stress different signals too: citation proximity is only one cue, and finding an answer-bearing passage differs from matching patent prior art. Treat these as author-benchmark numbers and re-run them on your own corpus before shipping.

Source: [Ai2, December 8](https://huggingface.co/blog/allenai/specter3).

## 5. verl community shares a 64-chip DeepSeek-V4.1-Flash GRPO pilot

A recipe that spells out node count, sequence length and memory tradeoffs beats a bare "model supported" checkbox. An open verl PR from December 8 reports 100 GRPO steps of DeepSeek-V4.1-Flash on Ascend 910, trained on DAPO-Math-17K with batch size 64 and a 6,144-token response cap. The pinned launcher runs on four nodes of 16 chips each, colocating trainer and rollout on the same 64 physical chips: 64 logical ranks on each side share that hardware, rather than using 128 chips. The setup uses BF16, packed TND on the trainer text path and KV AllGather CP4.

Before using this as a long-run template, several items remain open: training checkpoints are disabled, host Adam state cannot be restored yet, the PR is still unmerged and no absolute step time is reported. Before scheduling a long job, verify crash-and-resume recovery rather than treating a short run as production ready.

Sources: [verl PR #9104, December 8](https://github.com/verl-project/verl/pull/9104) · [Pinned training launcher](https://github.com/menjiantong/verl/blob/3ac4ced8090379900b6d5af90794d4285185d279/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh).

## 6. Hugging Face schedules an SSH host-key rotation

Teams that pin server keys in CI or pull weights over SSH risk a host identity mismatch at cutover. On December 8, Hugging Face announced plans to rotate SSH host keys for hf.co, ssh.hf.space and ssh.hf.jobs on **December 9 at 09:00 UTC (17:00 Beijing time)**. The new key sets add post-quantum keys. Supported conventional user keys do not need to be rotated for this host-key change alone.

If your pipelines rely on SSH, check the new fingerprints against the official notice, update your trusted entries and leave strict host-key checking turned on. Pipelines that do not use SSH are unaffected by this cutover.

Source: [Hugging Face, December 8](https://huggingface.co/blog/ssh-post-quantum).
