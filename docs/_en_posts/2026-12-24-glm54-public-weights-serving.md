---
title: "GLM-5.4 weights are public: what do 780 GB and 465 tok/s mean?"
date: 2026-12-24T08:14:00+08:00
summary: "GLM-5.4's MXFP8 and BF16 weights are publicly downloadable, GB300 has an AgentX report, and Ascend has experimental 1M P/D presets. Separate weight capacity, performance, license terms and deployment evidence."
section: explainer
label: "Model deployment and performance"
tags: [GLM-5.4, vLLM, MXFP8, KV cache, inference]
demo: false
permalink: /en/2026/12/24/glm54-public-weights-serving/
translated_on: '2026-12-26'
source_sha256: 4d61065e439cb6249045759cfc6327a78f94c99c8c435201b8602d6739c8c8db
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
editorial_version: v2
last_modified_at: '2026-12-26'
---

With public weights, GLM-5.4 has become a model that engineers can download and test locally. We draw here on vLLM's report and merge records from December 23 and Z.ai's weight repositories checked on the morning of December 24; creation and last-modified timestamps leave the first public release minute uncertain. The [November Loop Transformer architecture analysis]({{ '/en/2026/11/24/glm54-loop-kv-decode-budget/' | relative_url }}) remains an accurate historical snapshot. Leaving the two-pass derivation there, let's look at deployment resources and actual performance evidence.

| Question | New evidence |
|---|---|
| How large are the weights? | 754B parameters; approximately 780.25 GB MXFP8 or 1,507.99 GB BF16 in safetensors files |
| How much of the model is active per token? | About 32B active parameters per vLLM, with repeated middle-layer calls; 32B cannot simply be inserted into a single-pass FLOPs formula |
| How fast on GB300? | Single session: 465 tok/s/user (inverse P90 ITL); 512 sessions: 65.6K **input + output** tok/s/GPU, a different denominator |
| Ascend deployment? | Experimental 1M P/D layouts: 32 cards on 950DT, 64 on A3 or A2; the doc PRs did not rerun NPU inference |
| MIT license? | No. Custom terms include security review before commercial use for certain large model-service operators |

## 1. 754B parameters occupy storage; 32B are active

Repository metadata gives both checkpoints precisely 753,985,860,610 parameters, with the safetensors total file size including format overhead:

| Checkpoint | Decimal GB | Binary GiB | Relative to BF16 |
|---|---:|---:|---:|
| MXFP8 | 780.25 | 726.67 | 51.74% |
| BF16 | 1,507.99 | 1,404.42 | 100% |

BF16 files take about 1.93 times the space of MXFP8; peak HBM must also accommodate KV, speculative decoding models, working buffers, replicated parameters, quantization metadata and temporary tensors. GPU recipe [#77221](https://github.com/vllm-project/vllm/pull/77221) budgets 780 GB × 1.2 ≈ 936 GB as its minimum planning estimate for VRAM, leaving concurrent 1M serving capacity to be tested.

32B counts sparse activations. The PR breaks out about 10B parameters for MTP, 0.7B for the vision encoder and 734B for routed experts, selecting 8 of 256 experts per routing. Sharing weights between repeated passes still leaves HBM reads dependent on expert choices, batching and kernels; 32B × one byte gives a nominal byte count, whereas HBM bytes per token require measurement.

## 2. 465 and 65.6K correspond to distinct workloads

Published December 23, the [vLLM day-0 engineering report](https://vllm.ai/blog/2026-12-23-glm54-day0) describes an unofficial December 13 AgentX replay: 393 Claude Code sessions, roughly 300K-token prompts, approximately 97% prefix-cache hits and 2K-token outputs. The report covers 26 points over eight layouts and excludes points with request errors above 1%.

| GB300 NVL72 test | Layout | Denominator |
|---|---|---|
| Concurrency 1 | P: PCP4×DCP4; D: TP8; 12 GPUs total; DFlash2 K=7 | 465 tok/s/user = 1/P90 ITL, about 2.15 ms; P90 TTFT 1.19s |
| Concurrency 512 | Five P instances, D: DEP16 | 65.6K input + output tok/s/GPU; P90 interactivity above 100 tok/s/user |

Treating these points as a simple batch scaling curve hides the changing P and D pools and denominators as well as the high count of historical input tokens that require no fresh Prefill; 65.6K therefore offers no direct decode TPS, MBU or MFU measurement. DFlash2 acceptance lengths (4.34 at K=5, 5.02 at K=7) come from a separate coding benchmark; the replay took them as inputs, leaving acceptance on its own requests unmeasured.

The recipe explicitly required GLM-5.4-specific images at merge time; a standard vLLM pip package needs separate verification. The recipe PR also reports GB300 tests with the specialized image, DFlash2 K=5 and NVFP4 KV on 1,319 GSM8K questions: TP4+EP 94.39%, DEP4 94.16%. Its P/D trial used TCP with a simplified proxy, distinct from the Dynamo layout above. On eight MI350X cards, DP8+EP8 passed a reasoning/tool-call smoke test with MTP K=3 acceptance length 2.56; the PR lists MI355X support for the same architecture without verifying that hardware. These scope-limited results leave general performance and accuracy parity open.

## 3. Host cache and storage underpin the 1M layouts

The [Ascend recipe PR](https://github.com/vllm-project/vllm-ascend/pull/28052) and [deployment-document PR](https://github.com/vllm-project/vllm-ascend/pull/28054), merged December 23 UTC, describe three configurations:

| Hardware | Weights and sequence | P pool | D pool | Cache |
|---|---|---|---|---|
| 950DT | Official MXFP8, 1,048,576 tokens | 2×8 cards, DP2, PCP8 | 2×8 cards, DP16 | 512 GB embedded MemCache per P host |
| A3 | Community W8A8C8 checkpoint, 1,048,576 tokens | 2×16 cards, DP2, PCP16 | 2×16 cards, DP32 | 256 GB standalone MemCache per P host |
| A2 | Community W8A8C8 checkpoint, text only, 1,000,000 tokens | 4×8 cards, DP4, PCP8 | 4×8 cards, DP8×TP4 | SSD-backed MemCache |

Prefill caches prefixes in Ascend Store/MemCache, hands them over layer by layer through MooncakeConnectorV2, and Decode uses HiSparse to retain or read the historical KV it selects. These preset layouts leave minimum card counts and 1M cold-start throughput on 32 cards unresolved: PR checks covered configuration, documentation, rendering, existing tests and simulated devices; fresh NPU, physical SSD and inter-node KV performance trials remain necessary. A2 new-pool initialization can erase the target storage, so follow the official documentation and use a dedicated empty device, never a shared production disk.

For deployment comparisons, fix the checkpoint or disclose quantization differences, match usable KV capacity and task, and test both cold long inputs and repeated turns with high prefix reuse at matched output quality. Record actual P/D card counts, cache reads/writes, network bytes, TTFT, TPOT, P95/P99 tails, failures and completed tasks. Test performance and size storage independently.

## 4. The license sets conditions on large model services

Identical LICENSE files accompany both official checkpoints, permitting downloading, running, copying, modifying, fine-tuning, publishing and distributing the software subject to preserving copyright/permission notices and legal compliance. Licensees and affiliates in the model-service business must pass Z.ai's security review before commercial use of the software or its derivatives if aggregate group revenue exceeds US$1 billion in any consecutive 12 months; the threshold counts group revenue beyond this particular model. The definition targets third-party services with meaningful control over inputs, parameters or training data, explicitly excluding capabilities used solely in an end-user feature and simple relaying to hosted models elsewhere. Consult the [actual license](https://huggingface.co/zai-org/GLM-5.4/resolve/main/LICENSE) and legal counsel before deployment and avoid calling it MIT.

Public access to the weights and deployment material offers a way to examine the looped architecture on actual hardware. Budget 780 GB for checkpoint size, read 465 tok/s as a long-session interactivity metric and 32/64 cards as experimental reference deployments; they belong in separate planning calculations.
