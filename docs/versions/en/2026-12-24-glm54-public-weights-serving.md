---
title: "GLM-5.4 weights are public: what do 780 GB and 465 tok/s mean?"
date: 2026-12-24T08:14:00+08:00
summary: "GLM-5.4's MXFP8 and BF16 weights are publicly downloadable, GB300 has an AgentX report, and Ascend has experimental 1M P/D presets. Separate weight capacity, performance, license terms and deployment evidence."
section: explainer
label: "Model deployment and performance"
tags: [GLM-5.4, vLLM, MXFP8, KV cache, inference]
demo: false
permalink: /en/2026/12/24/glm54-public-weights-serving/v1/
translated_on: "2026-12-24"
source_sha256: 874b2f4c68b8638e6f705dd6ab8844eb455e502db6da65ef5cee6e9801f11e16
sources:
  - title: "Z.ai GLM-5.4 MXFP8 weights and model card"
    url: "https://huggingface.co/zai-org/GLM-5.4"
  - title: "Z.ai GLM-5.4 BF16 weights"
    url: "https://huggingface.co/zai-org/GLM-5.4-BF16"
  - title: "Hugging Face MXFP8 metadata"
    url: "https://huggingface.co/api/models/zai-org/GLM-5.4"
  - title: "Hugging Face BF16 metadata"
    url: "https://huggingface.co/api/models/zai-org/GLM-5.4-BF16"
  - title: "GLM-5.4 license"
    url: "https://huggingface.co/zai-org/GLM-5.4/resolve/main/LICENSE"
  - title: "vLLM day-0 report (December 23)"
    url: "https://vllm.ai/blog/2026-12-23-glm54-day0"
  - title: "vLLM #77221: GPU deployment and validation"
    url: "https://github.com/vllm-project/vllm/pull/77221"
  - title: "vLLM-Ascend #28052: 1M P/D presets"
    url: "https://github.com/vllm-project/vllm-ascend/pull/28052"
  - title: "vLLM-Ascend #28054: experimental deployment guide"
    url: "https://github.com/vllm-project/vllm-ascend/pull/28054"
layout: post
lang: en
version_of: /en/2026/12/24/glm54-public-weights-serving/
alternate: /2026/12/24/glm54-public-weights-serving/v1/
---

**GLM-5.4 has progressed from a served product to a model whose weights can be downloaded and tested locally.** This follow-up draws on the vLLM report and merge records published December 23 and the Z.ai weight repositories checked on the morning of December 24. Repository creation and last-modified times do not identify the exact first public release minute. Our [November Loop Transformer architecture analysis]({{ '/en/2026/11/24/glm54-loop-kv-decode-budget/' | relative_url }}) remains a valid historical snapshot. Rather than repeat the two-pass derivation, this article asks what it takes to deploy and what the performance data establish.

| Question | New evidence |
|---|---|
| How large are the weights? | 754B parameters; approximately 780.25 GB MXFP8 or 1,507.99 GB BF16 in safetensors files |
| How much of the model is active per token? | About 32B active parameters per vLLM, with repeated middle-layer calls; 32B cannot simply be inserted into a single-pass FLOPs formula |
| How fast on GB300? | Single session: 465 tok/s/user (inverse P90 ITL); 512 sessions: 65.6K **input + output** tok/s/GPU, a different denominator |
| Ascend deployment? | Experimental 1M P/D layouts: 32 cards on 950DT, 64 on A3 or A2; the doc PRs did not rerun NPU inference |
| MIT license? | No. Custom terms include security review before commercial use for certain large model-service operators |

## 1. Why the 754B checkpoint takes more storage than 32B weights

Repository metadata lists the same parameter count for both checkpoints: 753,985,860,610. Using the safetensors total file size, including format overhead:

| Checkpoint | Decimal GB | Binary GiB | Relative to BF16 |
|---|---:|---:|---:|
| MXFP8 | 780.25 | 726.67 | 51.74% |
| BF16 | 1,507.99 | 1,404.42 | 100% |

The BF16 files are about 1.93 times the MXFP8 files. Disk size is not peak runtime HBM usage; KV, speculative decoding models, working buffers, parameter replication, quantization metadata and temporary tensors add to the budget. GPU recipe [#77221](https://github.com/vllm-project/vllm/pull/77221) uses 780 GB × 1.2 ≈ 936 GB as a minimum VRAM planning estimate for that recipe, not a guarantee of concurrent 1M serving capacity.

32B is a sparse activation figure. The PR describes about 10B parameters in the MTP layer, about 0.7B in the vision encoder and 734B in routed experts, with 8 of 256 experts selected per routing. Storing one set of weights does not guarantee a single read across repeated passes. Actual HBM reads depend on expert choices across passes, batching and kernels; 32B × one byte is not a measurement of HBM bytes per token.

## 2. What 465 and 65.6K actually measure

The [vLLM day-0 engineering report](https://vllm.ai/blog/2026-12-23-glm54-day0) was published December 23; its December 13 unofficial AgentX replay covers 393 Claude Code sessions, roughly 300K-token prompts, approximately 97% prefix-cache hits and 2K-token outputs. It reports 26 points over eight layouts, excluding points with request errors above 1%.

| GB300 NVL72 test | Layout | Denominator |
|---|---|---|
| Concurrency 1 | P: PCP4×DCP4; D: TP8; 12 GPUs total; DFlash2 K=7 | 465 tok/s/user = 1/P90 ITL, about 2.15 ms; P90 TTFT 1.19s |
| Concurrency 512 | Five P instances, D: DEP16 | 65.6K input + output tok/s/GPU; P90 interactivity above 100 tok/s/user |

These are not two points on a simple batch scaling curve. P and D pools and metric denominators change. The high prefix-hit rate means many counted input tokens are historical rather than freshly prefetched. Do not call 65.6K decode TPS or derive MBU/MFU from it. DFlash2 acceptance lengths (4.34 at K=5, 5.02 at K=7) were supplied from a separate coding benchmark, not measured on those replayed requests.

At merge time the GPU recipe explicitly required dedicated GLM-5.4 images: documentation availability should not be mistaken for support in a standard vLLM pip package. Separately, the recipe PR reports GB300 results from the specialized image, DFlash2 K=5 and NVFP4 KV on 1,319 GSM8K questions: TP4+EP 94.39%, DEP4 94.16%. The P/D test used TCP and a simplified proxy, not the Dynamo performance layout above. An eight-MI350X DP8+EP8 reasoning/tool-call smoke test passed with MTP K=3 acceptance length 2.56; MI355X is listed as supported on the same architecture but was not verified in that PR. Neither scope nor quality comparison establishes general performance parity.

## 3. The 1M reference layouts also require host memory and storage

The [Ascend recipe PR](https://github.com/vllm-project/vllm-ascend/pull/28052) and [deployment-document PR](https://github.com/vllm-project/vllm-ascend/pull/28054), merged December 23 UTC, provide three configurations:

| Hardware | Weights and sequence | P pool | D pool | Cache |
|---|---|---|---|---|
| 950DT | Official MXFP8, 1,048,576 tokens | 2×8 cards, DP2, PCP8 | 2×8 cards, DP16 | 512 GB embedded MemCache per P host |
| A3 | Community W8A8C8 checkpoint, 1,048,576 tokens | 2×16 cards, DP2, PCP16 | 2×16 cards, DP32 | 256 GB standalone MemCache per P host |
| A2 | Community W8A8C8 checkpoint, text only, 1,000,000 tokens | 4×8 cards, DP4, PCP8 | 4×8 cards, DP8×TP4 | SSD-backed MemCache |

The common data path is P-side Ascend Store/MemCache for prefix caching, layerwise handoff through MooncakeConnectorV2, and HiSparse on D retaining or reading selected historical KV. These presets are not minimum card counts and do not establish cold-start 1M throughput on 32 cards. Both PRs validated configuration, documentation, rendering, existing tests and simulated devices, not a new NPU inference, physical SSD or inter-node KV performance run. A2 new-pool initialization can erase its selected storage device; use a dedicated empty device and follow the official documentation, not a shared production disk.

To compare deployment efficiency, fix checkpoint (or explicitly document differences in quantization), effective usable KV capacity, and task. Test cold long inputs and repeated turns with high prefix reuse at matched output quality. Report P/D card counts, actual cache reads/writes and network bytes, TTFT, TPOT, P95/P99 tail metrics, failures and completed tasks. Performance validation and storage sizing are separate jobs.

## 4. Public weights are not an unrestricted commercial license

The two official checkpoints include identical LICENSE contents. They permit downloading, running, copying, modifying, fine-tuning, publishing and distribution, subject to preserving copyright/permission notices and legal compliance. A further condition applies when the licensee or affiliates operate a model-service business and aggregate group revenue exceeds US$1 billion in any consecutive 12 months: before commercial use of the software or its derivatives, the licensee must pass Z.ai's security review. The model-service definition targets third-party access with meaningful control over inputs, parameters or training data, while explicitly excluding capabilities embedded solely in a particular end-user feature and mere relaying to other hosted models. The threshold concerns group revenue, not merely revenue from this checkpoint. Consult the [actual license](https://huggingface.co/zai-org/GLM-5.4/resolve/main/LICENSE) and legal counsel for deployment; do not label it MIT.

**Bottom line:** what matters now is public access to the weights and deployment material so the looped model can be examined on real hardware. 780 GB is checkpoint size, 465 tok/s is a specific long-session interactivity metric, and 32/64 cards describe experimental reference deployments. All are useful numbers, but they cannot be converted along one performance curve.
