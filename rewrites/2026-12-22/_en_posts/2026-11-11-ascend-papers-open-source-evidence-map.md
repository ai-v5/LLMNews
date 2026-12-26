---
permalink: /en/2026/11/11/ascend-papers-open-source-evidence-map/
title: "Who Actually Uses Ascend? An Evidence Map of Papers and Open-Source Code"
date: 2026-11-11T21:30:00+08:00
summary: "A layered audit of public Ascend evidence across LLM training, RL, multimodal models, inference, and systems—separating published runs, executable code, and support claims, plus what searching for torch_npu misses."
last_modified_at: "2026-12-22"
section: explainer
label: "Ascend ecosystem survey"
tags: [Huawei Ascend, Ascend, 910B, torch_npu, training, inference, open source]
demo: false
sources:
  - title: "Original PanGu-α paper"
    url: "https://arxiv.org/abs/2104.12369"
  - title: "Original CodeGeeX paper"
    url: "https://arxiv.org/html/2303.17568"
  - title: "Intern Lumina U2 technical report"
    url: "https://arxiv.org/html/2610.20818v1"
  - title: "Ascend Extension for PyTorch"
    url: "https://github.com/Ascend/pytorch"
  - title: "Official vLLM Ascend project"
    url: "https://github.com/vllm-project/vllm-ascend"
translated_on: "2026-12-22"
source_sha256: "85bf853394c38a143894794da71b8a598bf8a1e40871092a92c23ef584706e2a"
---

Public evidence already covers LLM training, post-training, inference serving, multimodal models, and low-level systems—and the users go well beyond Huawei. On the training side, published runs stretch from early PanGu-α and CodeGeeX projects to telecom carriers, internet companies, and universities. On the software side, three stacks run in parallel: PyTorch via `torch_npu`, MindSpore, and C++ calling CANN directly.

The problem is that "uses Ascend" routinely lumps four separate things together: training a model on Ascend, running one operator or inference experiment in a paper, shipping an optional Ascend backend in open-source code, and publishing a porting guide. Mixing them in a single list inflates the ecosystem and buries real engineering work. Rather than counting entries, check six facts per record: who ran it, at what stage, on which chip generation, at what scale, whether it comes from a paper run or repository code, and which details remain undisclosed.

This map collects historical and recent records from public papers, technical reports, official documentation, and open-source repositories. Experimental numbers come from the authors' published reports, and repository links are pinned to commits wherever possible. **Revision note (November 11, 2026):** The first edition missed SemBlock and SAID. We added both to the open-source tables and widened the search across diffusion language models, related teams, and operator/communication libraries. SemBlock ships an executable NPU path, while SAID supplies official manual porting steps; the main experiments in both papers ran on non-910B hardware. We also added the historical LLaDA2.1-flash run from SGLang #23565, separating the original measurement, later mismatched-config runs, and PR status. Section 6 covers the gaps and updated search method. The structured inventory was updated alongside this post, keeping existing links and record IDs intact.

Download the companion [structured evidence inventory (JSON)]({{ '/assets/en/data/2026-11-11-ascend-evidence-map.json' | relative_url }}). Entry count tracks evidence records, distinct from unique users.

## 1. What counts as evidence

### Evidence grades

| Grade | Inclusion criterion | What it shows | Still to check |
|---|---|---|---|
| A. Experiment or actual run | A primary paper, technical report, official experiment, or labeled firsthand community log names Ascend and the workload | The authors report running that workload on that hardware | Third-party reproduction, full-lifecycle usage, cross-hardware advantage |
| B. Executable implementation | An upstream or clearly identified adaptation repo contains live device, distributed, or operator calls | An Ascend execution path exists | Specific feature, model, version, and chip coverage |
| C. Support statement | Official install guide, compatibility matrix, roadmap, or migration doc | Maintainer-stated support scope | Paper runs and production rollout |
| D. Unverified lead | Search snippets, reposts, unspecified NPUs, or conflicting accounts | Worth following up | Confirmed usage evidence |

A single record can qualify for both A and B; the tables list the most direct grade. Grade A reflects an author's published run, and "upstream" adaptations often combine patches from Ascend engineers, community contributors, and core maintainers.

### Disambiguating search terms

- `Ascend` and its Chinese name usually pin down the platform, once you strip out references, related work, and future plans.
- `910` and `910B` must appear next to chip, testbed, or CANN context so look-alike strings, table numbers, or other devices stay out. Generic "Ascend NPU" mentions stay labeled "SKU undisclosed."
- `NPU` is a broad device class. Intel NPUs, NVIDIA DLA, and mobile NPUs all show up in searches. XSched's artifact bundle packs several NPUs, so only the runs explicitly marked Ascend count here.
- `import torch_npu` is a high-signal lead. Check whether it sits on the active execution path alongside `torch.npu`, HCCL, or `npu_fusion_attention`, rather than serving as an optional probe, test stub, or third-party fork.
- Missing `torch_npu` hides real backends: MindSpore, Paddle custom devices, and llama.cpp's CANN/AscendC/ACLNN backend all bypass that Python package.
- Even on PyTorch, newer TorchNPU versions register automatically, leaving no explicit import in code. Inspect dependency manifests, device branches, and backend registration too.

## 2. Actual use in papers and reports

The three tables below separate original model training, continued pretraining/post-training, and inference/systems experiments. The team column lists paper affiliations or project owners, though contributions, funding, and clusters often span multiple parties; non-Huawei authorship identifies ownership rather than a controlled cross-vendor benchmark.

### Large-model and multimodal training

| Work and public version | Team or source | Explicit Ascend use | Evidence and scope |
|---|---|---|---|
| PanGu-α, 2021 | Joint team including Huawei and Peng Cheng Laboratory | 2,048 Ascend 910s, language-model training up to 200B | A; [original paper](https://arxiv.org/abs/2104.12369). Original 910 generation, predating 910B |
| PanGu-Σ, 2023 | Huawei-led | 1.085T-parameter sparse model, 512 Ascend 910s, 329B tokens | A; [v1 paper](https://arxiv.org/html/2303.10845v1). Extended PanGu-α into a sparse architecture; total parameters exceed active per-token parameters |
| CodeGeeX, KDD 2023, trained in 2022 | Tsinghua and Zhipu-led, with Huawei collaborators | 13B code model, 1,536 Ascend 910s on 192 nodes, 850B tokens, ~2 months | A; [v2 Section 2.3 and Tables 2/3](https://arxiv.org/html/2303.17568v2). Original training stack was MindSpore 1.7; the PyTorch release came later |
| FRAME, ACL Findings 2025 | Meituan, Peking University, Beihang, Tsinghua | 3B pretraining used 512 910Bs for over 180 hours per model; 1.3B used 96 | A; [Appendix B.1](https://aclanthology.org/2025.findings-acl.1040.pdf). Read the two model scales' budgets separately |
| Haidass-143M-v1 / 1.5, 2026 | DALabCommunity | v1 reports 64 910Bs from scratch for ~100B tokens; v1.5 reports ~400B tokens with MindSpeed-LLM | A, author model cards (non-peer-reviewed); [v1](https://huggingface.co/DALabCommunity/Haidass-143M-v1), [1.5](https://huggingface.co/DALabCommunity/Haidass1.5-143M). v1.5 omits card count |
| Pangu Ultra, 2025 | Huawei-led | 135B dense, 8,192 Ascend NPUs, 13.2T tokens | A; [v1 report](https://arxiv.org/html/2504.07866v1). Source specifies only the Ascend NPU platform |
| Pangu Ultra MoE, 2025 | Huawei-led | 718B MoE, ~6K Ascend NPUs | A; [v1 report](https://arxiv.org/html/2505.04519v1). Separate report; exact SKU omitted |
| TeleChat2 / 2.5 / T1, 2025 | China Telecom team | Atlas 900 A2 cluster up to 8,000 Ascend NPUs | A; [report](https://arxiv.org/html/2507.18013v1). Gives the cluster ceiling; exact SKU and per-run card count stay undisclosed |
| TeleChat3-MoE, 2025 | Joint team including China Telecom and Huawei | 105B to >1T MoE family, end-to-end training on Ascend clusters | A; [report](https://arxiv.org/html/2512.24157v1). Omits "910B"; includes Huawei participation |
| JIUTIAN-139MoE, 2024 | China Mobile Jiutian | Explicitly migrated from A800 to 910B for continued training | A, partial stage details; [§2.5](https://www.modelscope.cn/models/JiuTian-AI/JIUTIAN-139MoE-chat/resolve/master/JIUTIAN-139MOE%20TECHNICAL%20REPORT.pdf). 910B-stage card count, tokens, and duration remain unsplit; "896 910Bs for two months" lacks source backing |
| Open-Sora-Plan v1.5.0 | PKU YuanGroup / LanguageBind community | Four image stages: 512/384/256/256 910Bs; five video stages: 512 910Bs each | A; [official release report](https://huggingface.co/LanguageBind/Open-Sora-Plan-v1.5.0/blob/main/Report-V1.5.0.md). 8.5B video generator using MindSpeed-MM; counts apply to v1.5 |
| Intern Lumina U2, Oct 2026, v1 | Shanghai AI Lab-led, with university and Huawei authors | Five training stages at 1,024 910Bs each, plus Ascend inference and eval paths | A; [Section 5.2 and Appendix D](https://arxiv.org/html/2610.20818v1). Built on LLaDA2.0-mini; 1,024 is the training card count |
| DiC, CVPR 2025, v2 | Peking University, BUPT, Huawei | DiC-XL / H image diffusion trained on eight 910Bs | A; [§4.1](https://arxiv.org/html/2501.00603v2). Throughput benchmarked on one A100 |
| MindVL, Sep 2025, v1 | Huawei | MindVL-8B / 32B trained on a thousand-card-scale 910B cluster | A; [Sections 2 and 4.2.2](https://arxiv.org/html/2509.11662v1). Source says thousand-card scale (no exact 1,024 figure); built on Qwen2.5ViT and Qwen3 / DeepSeek V3 language bases |
| BitCPM-CANN, 2026 model card | OpenBMB | Distributed QAT on 910B with Megatron-LM and MindSpeed for 0.5B / 1B / 3B / 8B | A, author model card; [official page](https://huggingface.co/openbmb/BitCPM-CANN-8B). Separate 16-card 910C throughput reported separately; released weights use fake-quantized float format |
| OSUM-Pangu, Mar 2026, v1 | ASLP, Northwestern Polytechnical University | Based on openPangu 7B; both training and inference on Ascend | A; [report](https://arxiv.org/html/2603.10862v1). Omits exact 910 SKU |
| Spark-Audio 1.0, Oct 2026, v1 | iFLYTEK | Audio model trained on domestic platforms explicitly including 910B and Hygon BW1000 | A; [report](https://arxiv.org/html/2610.31292v1). Per-stage split across the two chips stays undisclosed |

The claim that "only Huawei runs on Ascend" no longer holds: FRAME's pretraining study, iFLYTEK's post-training work, and JD's inference report each come from separate organizations. Joint papers like CodeGeeX and Intern Lumina U2 still need Huawei's participation clearly noted.

### Continued training, reinforcement learning, and task research

| Work and public version | Team or source | Explicit Ascend use | Evidence and scope |
|---|---|---|---|
| Spark-Prover-X1, v3 | iFLYTEK Research | 7B continued pretraining: 512 910Bs; Prover SFT: 256; Formalizer SFT: 128; GRPO: 320 | A; [§4.2](https://arxiv.org/html/2511.13043v3). CPT, SFT, and RL on an existing math base model |
| SummOrchestra / Beyond Overlap Metrics, ACL Findings 2026 | Zhejiang Normal University, Huawei, and other universities | Eight 64GB 910Bs for SFT then GRPO on Qwen2.5 / Qwen3 dialogue summarization | A; [§4.1](https://aclanthology.org/2026.findings-acl.1161.pdf). Applies to the authors' trained models; external GPT teacher/judge ran separately |
| verl Async RL Training Tuning Guide, 2026-10-26 | Official verl engineering report | Tunes async RL allocation and pipelines on 910B for Qwen3-30B, Qwen3.5-35B, and Qwen3-Omni | A, engineering report; [post](https://verl-project.github.io/posts/2026-10-23-async-rl-training-tuning/). Full run configs stay private and gains tie to tested tasks; URL date differs from page publish date |
| MindSpeed RL, Jul 2025, v1 | Official Ascend training system | 16 Ascend NPUs for end-to-end comparison; 671B MoE scaled to 384 NPUs (128GB each) | A; [experimental setup](https://arxiv.org/html/2507.19017v1). Omits 910 SKU; 384 cards cover the 671B MoE scaling run. Maintenance status in Section 3 |
| Pangu Embedded, May 2025, v1 | Huawei-led | 7B GRPO: 1,024 Ascend NPUs for policy train/inference, plus 256 separate NPUs for reference model | A; [§2.6](https://arxiv.org/html/2505.22375v1). Omits 910 SKU; count the two pools separately |
| Attention Editing, Apr 2026, v1 | China Merchants Bank AI Lab | Rewrites Qwen3 attention into MLA / GateSWA and distills on a 910B cluster; separate single-910B inference run | A; [Sections 5.2 and 6.2](https://arxiv.org/html/2604.05688v1). Training card count undisclosed; Figure 4 ran on H800 |
| Enhancing Cross-Lingual Emotion Detection with Data Augmentation and Token-Label Mapping, WASSA 2024 | China Telecom Cloud team | Eight 64GB 910Bs fine-tuning cross-lingual emotion recognition and trigger detection | A; [§4](https://aclanthology.org/2024.wassa-1.53.pdf). Task-level XLM-R style models |
| Decoding Matters, EMNLP 2024 | USTC, NUS, and Huawei | Recommendation decoding across six datasets on one 32GB 910B | A; [§6.1](https://aclanthology.org/2024.emnlp-main.589.pdf). Recommendation decoding workload |
| ECHO-LLaMA, EMNLP Industry 2025 | Huawei Toronto Ascend team and University of Waterloo | Shared-KV LLaMA conversion and training comparison across V100 and 910B | A; [paper](https://aclanthology.org/2025.emnlp-industry.156.pdf). Includes short training-step benchmarks |

Training stage is the key divider here. Running LoRA, a GRPO round, and pretraining from random initialization on the same chip represent completely different engineering bars. Spark-Prover-X1 stands out for disclosing card counts per post-training stage; Attention Editing shows enterprise teams modifying model architecture on Ascend rather than merely serving off-the-shelf weights.

### Inference, systems, and non-LLM workloads

| Work and public version | Platform and use | Traceable evidence | Scope and context |
|---|---|---|---|
| xLLM Technical Report, Oct 2025, v1; JD and universities | 910B / 910C inference serving; DeepSeek-R1 on 16 910Bs or eight 910Cs, deployed in JD businesses | A; [§5](https://arxiv.org/html/2510.14686v1) | Speedups reflect framework comparisons at specified software versions, models, and SLOs |
| Serving Large Language Models on Huawei CloudMatrix384, 2025, v3; Huawei and SiliconFlow | 384 dual-die NPUs called Ascend 910 in the paper; Section 5.1 assigns 256 (96 prefill, 160 decode) | A; [Section 5.1 and Table 2](https://arxiv.org/html/2506.12708v3) | Keeps the paper's "910" label, distinct from 910B and the 2019 original. 384 is system capacity; Perfect EPLB is an idealized projection |
| Large-model serving Field Study, Jul 2026, v1 | 16-device Ascend 910 system, CANN / vLLM-Ascend, MoE and multimodal inference | A, author field report; [abstract](https://arxiv.org/abs/2607.08215) | Single-author field note; B/C subtype omitted |
| THOR, AAAI 2021 | ResNet-50 training and second-order optimization on 8 / 256 Ascend 910s | A; [conference paper](https://ojs.aaai.org/index.php/AAAI/article/view/16867) | Vision training and optimizer research |
| APOLLO, MLSys 2022 | Section 6.4 trains BERT and PanGu-α 2.6B on Ascend 910 (64 / 128 cards) | A; [conference paper](https://proceedings.mlsys.org/paper_files/paper/2022/file/e175e8a86d28d935be4f43719651f86d-Paper.pdf) | Section 6.6 inference experiments ran on GPU |
| RazorAttention, ICLR 2025 | Appendix A.3 runs GLM-9B-1M at 128K / 256K context on eight 910Bs | A; [conference paper](https://proceedings.iclr.cc/paper_files/paper/2025/file/2a98af4fea6a24b73af7b588ca95f755-Paper-Conference.pdf) | KV-cache and inference optimization |
| XSched, OSDI 2025 | Preemptive scheduling on Ascend 910b with CANN 8.0.0 | A+B; [pinned artifacts](https://github.com/XpuOS/xsched-artifacts/blob/e5ed1086200798ff1a81ea160d6aca30555bd1a2/README.md) | Artifact fig7 / final paper Figure 9; Intel NPU3720 and NVIDIA DLA runs sit separately |
| Automatically Planning Optimal Parallel Strategy for Large Language Models, Dec 2024 / arXiv 2501 | Two servers, 16 64GB 910bs, ModelLink training profiling of Baichuan2 / Qwen / Aquila2 | A; [experimental setup](https://arxiv.org/html/2501.00254v1) | Mixes simulated estimates and hardware runs; scoped to tested models and layer counts |
| Segmented Operations using Matrix Multiplications, 2025 | Segmented scan / sum on 910B with synthetic and LLM data | A; [official abstract](https://arxiv.org/abs/2506.23906) | Operator algorithm experiment |
| NeutronSparse, 2026 preprint | SpMM on 910B coordinating heterogeneous compute engines | A; [official abstract](https://arxiv.org/abs/2606.22482) | Read MindSpore and GPU library comparisons with original configs; SIGMOD 2027 tags an upcoming conference |
| AcOrch, 2026 preprint | CPU–NPU cooperative sampled GNN training on 910B | A; [official abstract](https://arxiv.org/abs/2606.01161) | Benchmarked against MindSporeGL; 2027 marks the *Frontiers of Computer Science* journal volume |
| AgenticCANN, 2026 | Evaluates generated Ascend C operators on 910B across six ops and five pattern classes | A; [official abstract](https://arxiv.org/abs/2607.26661) | Benchmarks generated ops on Ascend; the generating agent/LLM runs externally |
| W4A16 Mixed-Precision Matrix Multiplication on Decoupled Architecture, 2026 | INT4 dequantization, FP16 GEMM, and Split-K kernel benchmarks on Ascend 910 | A; [official abstract](https://arxiv.org/abs/2601.16536) | Abstract omits B/C subtype; reports kernel-level gains |
| Hermes, USENIX ATC 2025 | Ascend training performance analysis and optimization, with 2022–2024 production cases | A; [conference page](https://www.usenix.org/conference/atc25/presentation/zhou) | Authors cite 135 cases and 40 customers; exact 910 SKU unspecified |
| Squeezing Operator Performance Potential for the Ascend Architecture, ASPLOS 2025 | Ascend operator analysis covering MobileNetV3, PanGu 100B, and more | A; [authors' PDF](https://grace-liu.github.io/static/papers/25-ASPLOS-ascend.pdf) | Platform confirmed as Ascend; specific 910 SKU omitted |
| DataHelix, Nov 2026 | Eight 910Bs for input data scheduling across 11 video and multimodal training workloads | A; [paper](https://arxiv.org/abs/2611.09411) | Systems experiment on the input pipeline |
| Ascend to Science, Jul 2026, v1; Peng Cheng Laboratory | Per-experiment 910A / 910B / 910C runs for HPL-MxP, low-rank SVD, GEMM, quantum simulation, and Monte Carlo | A; [paper and appendix](https://arxiv.org/html/2607.20120v1) | Scientific computing; read each generation, precision, and baseline separately |
| Tensor Yard, 2021; Huawei and Moscow State University | ResNet inference and tensor decomposition on Ascend 310 | A; [paper](https://arxiv.org/html/2108.04029v1) | 310 inference, keeping the map broader than 910 training chips |

### Diffusion, systems, and operator experiments found on follow-up

These entries were missed in the first edition and checked directly against primary papers on revision. Despite similar names, AscSpMM and Ascend-SpMM come from different teams and repositories and stay tracked separately.

| Work and public version | Platform and use | Traceable evidence | Scope and context |
|---|---|---|---|
| ENEC, Apr 2026, v2; ICT/CAS, UCAS, and Huawei | Lossless weight compression, decompression, and inference on Ascend 910B2; end-to-end Qwen3-32B / Falcon-40B | A; [Section VI and artifact appendix](https://arxiv.org/html/2604.03298v2) | Baseline offloads weights to CPU when uncompressed models exceed one card, distinct from fully HBM-resident serving |
| AscSpMM, 2026-11-09, v1; Xi'an Jiaotong University | Vector–Cube pipelined SpMM on 910B3 with CANN 8.5.0; two-layer GCN inference in TorchNPU / MindSpore | A; [§V-A](https://arxiv.org/html/2611.11823v1) | Sparse op and GNN inference; A100 serves as cross-platform reference, sensitive to sparsity and matrix shape |
| Ascend-SpMM, 2026-11-01, v1; BUPT and Huawei | Atlas 800I A2, CANN 8.5.0; 820 sparse matrices and end-to-end two-layer GCN training | A; [Sections 4.1 and 4.5](https://arxiv.org/html/2611.01936v1) | Names only the system product (separate from AscSpMM above); 2027 reflects a future conference template |
| Streaming-dLLM, 2026, v3 | Official repo tags the OpenPangu extension as 910B with an NPU inference path; Table 7 and the repo match on six tasks | A+B; hardware from [pinned repo docs](https://github.com/xiaoshideta/Streaming-dLLM/blob/c4320c2d42f049f4610d8273217f5d168146d016/README.md), paired with [paper Section 4.4 and Table 7](https://arxiv.org/html/2601.17917v3) | Repo cites ~1.4–1.6× for this extension; paper Section 4.1 still states one A800 (docs out of sync). The 68.2× peak comes from other configs |
| AURORA-LM, Aug 2026, v1; NJU, NTU, Imperial College, and others | Training and eval declared on Ascend; 130M and 1.01B denoisers | A+B; [Sections 4 and 6.2](https://arxiv.org/html/2608.02602v1), [device code](https://github.com/fyv587/AURORA-LM/blob/cfa6cfe87fb612880cd9158e43f31e0d7b91d178/src/aurora/utils/device_utils.py) | Parameter counts exclude the autoencoder; SKU and card count undisclosed; some comparison numbers cite outside papers |
| PV-Decoding, Findings of EMNLP 2026 | Dream-7B / GSM8K on one Ascend vs Fast-dLLM at concurrency 1/4/8 | A; [published paper Section 5.3 and Table 2](https://aclanthology.org/2026.findings-emnlp.2228.pdf) | PV1/2 throughput gains ~7–13.6%, while multi drops; arXiv HTML and final PDF conflict on 910B3, so recorded as generic Ascend |
| FastAttention, Oct 2024, v1 | Single-910B attention op and LLaMA2-7B throughput; 8×910B PanGu-38B/71B end-to-end inference plus attention/Linear/AllReduce tests | A; [Sections 5.2–5.3 and Tables 2, 4, 6](https://arxiv.org/html/2410.16663v1) | Up to 10.7× applies to attention; Table 6's ~5.16× covers LLaMA2-7B on one 910B (512 input, batch=1). 256K ran on V100; official open-source code absent |
| Laga, Jul 2026, v1; China Mobile Jiutian authors | Single-node 8×910B, cross-node 16 ranks; MLA training comm and activation memory | A; [Sections 4.1 and 4.4–4.7](https://arxiv.org/html/2607.17644v1) | Comm bytes calculated analytically; memory and throughput measured on hardware using a 1- and 4-layer stack prototype at DeepSeek-V3 dims |
| AVSG, Sep 2026, v1 | 12-node 910B cluster (64GB/chip), sparse KV offload serving for GLM-5.3 | A; [Section 4.5, Table 2, Appendix G](https://arxiv.org/html/2609.37538v1) | 5 prefill / 1 decode setup; throughput rises over no-offload at a TPOT and TTFT cost |
| VPP, Aug 2026, v1 | Atlas 900 A3 SuperPoD, 16 910C NPUs, chunked prefill up to 1M tokens | A; [§6.1](https://arxiv.org/html/2608.26523v1) | Generates one output token per request, isolating prefill; keeps the paper's NPU count |
| FlashOffloading, Nov 2026, v1 | 910C KV offload: single-die kernels; end-to-end 4 servers, 32 cards / 64 dies, 1P1D | A; [§6.1–6.4](https://arxiv.org/html/2611.07542v1) | Kernel and end-to-end runs on hardware; some cache policies evaluated via offline trace simulation |
| OmniInfer, Nov 2025, v1; Huawei Theory Lab | DeepSeek-R1 INT8 serving on 910C; best 6P8-1D32 setup spans 10 nodes | A; [Sections 6.1–6.2 and Table 2](https://arxiv.org/html/2511.22481v1) | Combines OmniAttn, expert scheduling, PD, and other changes; QPM denotes requests per minute |
| Boundary-Protection W8A8 HiFloat8, 2026, v1 | Wan2.1-T2V-14B quantized video generation on 64GB 910B, CANN 8.2.RC1 | A; [§IV-F](https://arxiv.org/html/2606.00957v1) | 49-frame offload (5 prompts): PTQ took 887 s vs 763 s for BF16—slower here; native mapping and QDQ overhead still need follow-up |
| Rethinking Streaming Video Diffusion Model, Sep 2026, v1 | Training on 16×Ascend 910B2C, DP=16, BF16; inference on 4/8/12 910B2Cs running streaming video DiT + context parallel | A; [Section 5, Table 3, Appendix A Table 4](https://arxiv.org/html/2609.22283v1) | Full student update, LoRA vs full fine-tune on fake-score net; inference measures steady-state DiT (includes comm/cache, excludes VAE and pipeline fill/drain) |
| Efficient Multi-Scale Deformable Attention on NPU, May 2025, v1; Tencent WeChat | Ascend forward/backward profiling of multiscale deformable attention, CANN 8.1.RC1.beta1 | A; [§5.1–5.2](https://arxiv.org/html/2505.14022v1) | Omits 910 subtype; Train(Fwd+Bwd) measures combined operator time |
| HA-NPU / Empowering Hybrid Attention Models on NPUs, Sep 2026, v1 | Linear and hybrid attention on Ascend 310P/310B; end-to-end model eval on 310P | A; [Section 7.1 and Figures 13–15](https://arxiv.org/html/2609.32114v1) | 310B runs selected kernels only (vLLM-Ascend lacks its end-to-end path); tracked separately from 910 and other NPUs |
| openPangu-R-7B-Diffusion, official model card; Huawei | Block diffusion continued from openPangu-Embedded-7B, full training and inference on Ascend | A, author model card; [pinned notes](https://huggingface.co/openpangu/openPangu-R-7B-Diffusion/blob/c708886fb188687e862230c61d45c0e65d863e7e/README_EN.md) | Lists Atlas 800T A2 64GB for deployment (training SKU/count unlisted); counted separately from Streaming-dLLM's third-party inference |

Systems papers usually tell you more than a model support list. They pinpoint where engineering hours actually go—operator layouts, communication and scheduling, KV caches, input stalls—and why peak FLOPS alone severely underestimates migration cost.

## 3. Ascend execution paths in open-source projects

"Mainline" means the upstream default branch, so some code has not hit a stable release yet. Keep hardware CI config files distinct from recent green hardware runs; the tables record only what was actually inspected.

### Training frameworks and device infrastructure

| Project and affiliation | Implementation or documentation | Grade | Scope of support |
|---|---|---|---|
| DeepSpeed, deepspeedai upstream | [NPU install and verification guide](https://github.com/deepspeedai/DeepSpeed/blob/b9100c541ac1b8e25148bc8000d1ad45c4c095db/docs/_tutorials/accelerator-setup-guide.md) with NPU Accelerator / op_builder | B+C | Verified platform listed as Atlas 300T A2, auto-detected from v0.12.6; some CUDA ops lack equivalents |
| Accelerate, Hugging Face upstream | [Device and distributed state](https://github.com/huggingface/accelerate/blob/f47439c1fb24721ea71ab98f9b512726b5a97828/src/accelerate/state.py), NPU launch args, large-model dispatch | B | Substantive dispatch logic; check training strategy and dependency versions before deploying |
| Transformers, Hugging Face upstream | [NPU FlashAttention integration](https://github.com/huggingface/transformers/blob/a72a1c385297bfaf1c8a07b5f4e689a315b90b77/src/transformers/integrations/npu_flash_attention.py) calling NPU attention directly | B | Implements a specific attention execution path |
| Diffusers, Hugging Face upstream | [attention_processor](https://github.com/huggingface/diffusers/blob/0905b667fe3f37f43b6ef9c6e05ad20636206938/src/diffusers/models/attention_processor.py) calls `torch_npu.npu_fusion_attention`; DreamBooth example includes an NPU branch | B | Extends adaptation to diffusion models; per-model hardware CI unchecked |
| LlamaFactory, hiyouga upstream | [v1 NPU guide](https://github.com/hiyouga/LlamaFactory/blob/f28b1b45ae175b55778a78ebe49961b03a684ac0/docs/zh/multi-backend/npu/index.md), fused RMSNorm / RoPE / SwiGLU / MoE | B+C | v1 docs cover SFT, LoRA, DPO, and RM, excluding QLoRA; older README points to a separate branch recipe |
| ms-swift, ModelScope upstream | [Pinned NPU docs](https://github.com/modelscope/ms-swift/blob/4c21511f00d610e88bbc186d86dc7b7269b5a4ab/docs/source_en/BestPractices/NPU-support.md) list verified combinations on 8×910B3 64GB | B+C | Covers CPT/SFT/DPO/RM/GRPO/PPO; QLoRA, Liger, and SGLang limits apply only to this project's integrations |
| ColossalAI, hpcaitech upstream | [NpuAccelerator](https://github.com/hpcaitech/ColossalAI/blob/da8f5c2dd56f97d3d23d3d222b114e1a3d4710f5/colossalai/accelerator/npu_accelerator.py) imports `torch_npu`, sets HCCL, calls `torch.npu` | B | Also ships `npu_fusion_attention`; per-booster/plugin/model hardware validation unconfirmed |
| Ray, ray-project upstream | [NPU resource manager](https://github.com/ray-project/ray/blob/16aa1bb8588e0729ba2ecb37b0a4e191b091ed53/python/ray/_private/accelerators/npu.py) and scheduling docs | B | Covers device discovery, resource management, and scheduling |
| PaddleCustomDevice, PaddlePaddle upstream | [Ascend custom-device backend](https://github.com/PaddlePaddle/PaddleCustomDevice/blob/d0e25eef753eadf23a2ab4a5d90de4fcca123c74/backends/npu/README.md), `paddle_custom_npu` and examples | B+C | Current docs target 910B, pointing 910A to release/2.6; independent of `torch_npu` |
| MindSpore Transformers / MindFormers, MindSpore ecosystem | [2.0.0 install guide](https://www.mindspore.cn/mindformers/docs/en/stable/installation.html) and [architecture docs](https://www.mindspore.cn/mindformers/docs/en/r1.3.0/start/overview.html) | C, explicit framework path | Pretraining, fine-tuning, inference, and eval; 2.0.0 lists Atlas A2/A3 and deps—keep version matrices separate |

### Reinforcement learning and post-training

| Project and affiliation | Implementation or documentation | Grade | Scope of support |
|---|---|---|---|
| verl, verl-project upstream | [Ascend workflow config](https://github.com/verl-project/verl/blob/81464bb6d35cbb43962be42b0088a591e7020f21/.github/workflows/model_ascend.yml), [install guide](https://github.com/verl-project/verl/blob/main/docs/ascend_tutorial/en/get_start/install_guidance.rst) | B+C | Training backends paired with vLLM/SGLang rollouts; check dependency conflicts per combination |
| ROLL, Alibaba upstream | [NpuPlatform](https://github.com/alibaba/ROLL/blob/7c0ded3d621ad4f45fb4d6675914de5eae8918eb/roll/platforms/npu.py) and [Ascend RLVR guide](https://github.com/alibaba/ROLL/blob/7c0ded3d621ad4f45fb4d6675914de5eae8918eb/docs_roll/docs/User%20Guides/Hardware%20Support/ascend_npu_rlvr.md) | B+C | Names Atlas 900 A2 PODc / 910B1 and A3 products; match container images to the hardware family |
| slime, THUDM upstream and companion patches | [NPUAccelerator](https://github.com/THUDM/slime/blob/79aa41a884ab0bf65222c94418f6357d3c31192b/slime/utils/accelerator/npu.py), [patch notes](https://github.com/THUDM/slime/blob/79aa41a884ab0bf65222c94418f6357d3c31192b/docker/npu_patch/README.md) | B | Requires external ascend-slime, a specific SGLang branch, and Megatron patches |
| AReaL, official areal-project adaptation branch | [NPUPlatform](https://github.com/areal-project/AReaL/blob/2262610b8c87abe355b98194afcb6d0846c57795/areal/infra/platforms/npu.py), [pinned install guide](https://github.com/areal-project/AReaL/blob/2262610b8c87abe355b98194afcb6d0846c57795/docs/en/tutorial/installation_npu.md) | B+C | Dedicated ascend-v1.0.5 branch and A2/A3 images; vLLM-Ascend rollout + FSDP/Megatron training (excludes SGLang) |
| TRL, Hugging Face upstream | [vLLM generation](https://github.com/huggingface/trl/blob/6a7764ac47291f290521e5e6f8ef1176d068281c/trl/generation/vllm_generation.py) handles NPU cache, memory, and sleep mode | B, limited scope | Live integration code; individual RL algorithms still need per-case checks |

RL porting reaches far past the trainer. Rollout engines, weight sync, sleep/wake, memory reuse, and distributed collectives all make or break end-to-end runs. A PPO or GRPO job that runs smoothly on CUDA rarely survives a bare device rename; conversely, these dedicated NPU paths already carry far more engineering than a vendor demo.

### Inference serving and lightweight deployment

| Project and affiliation | Implementation or documentation | Grade | Scope of support |
|---|---|---|---|
| vLLM Ascend, vllm-project community plugin | [Official release docs](https://docs.vllm.ai/projects/ascend/en/v0.23.0/), [pinned NPU LoRA code](https://github.com/vllm-project/vllm-ascend/blob/c251a6a5ed5cc10f7ec6daa5b87d410d731bf6fd/vllm_ascend/lora/punica_npu.py) | B+C | Recommended standalone hardware plugin living outside vLLM core; read each release matrix separately |
| SGLang, sgl-project upstream | [Ascend attention backend](https://github.com/sgl-project/sglang/blob/23a45fd33921164fa440fd7c28cc63341259c28c/python/sglang/srt/hardware_backend/npu/attention/ascend_backend.py), [A3 quickstart](https://github.com/sgl-project/sglang/blob/23a45fd33921164fa440fd7c28cc63341259c28c/docs/docs/hardware-platforms/ascend-npus/getting-started/quick_start.mdx) | B+C | Built-in upstream NPU path depending on sgl-kernel-npu (separate from ms-swift's own integration limit) |
| LMDeploy, InternLM upstream | [Ascend PyTorchEngine guide](https://github.com/InternLM/lmdeploy/blob/cf52797ec6890fb6fe99aee8c4768d209d5a720b/docs/en/get_started/ascend/get_started.md), [model matrix](https://github.com/InternLM/lmdeploy/blob/cf52797ec6890fb6fe99aee8c4768d209d5a720b/docs/en/supported_models/supported_models.md) | B+C | Depends on dlinfer-ascend; lists A2/A3/300I Duo; quickstart and matrix disagree on A3 coverage within the same version |
| llama.cpp, ggml-org upstream | [CANN backend docs](https://github.com/ggml-org/llama.cpp/blob/b8abe41a5081728f9f4c824ef810902a11ab7ffd/docs/backend/CANN.md), direct AscendC / ACLNN calls | B+C | Supports 910B and 310P; 310P lacks BF16 and restricts quantized matmul; 910/910C validation cells sit blank |
| sherpa-onnx, k2-fsa upstream | [Ascend models, commands, and logs](https://k2-fsa.github.io/sherpa/onnx/ascend/models.html) | B+C, speech inference path | Supplies 910B deployment instructions |

### Operators, compilers, vision, and speech

| Project and affiliation | Implementation or documentation | Grade | Scope of support |
|---|---|---|---|
| TileLang mainline, tile-ai | [Pinned README](https://github.com/tile-ai/tilelang/blob/348e8072a824e217caf6d09c70272a8a5661c25f/README.md) and [Ascend backend](https://github.com/tile-ai/tilelang/blob/348e8072a824e217caf6d09c70272a8a5661c25f/tilelang/ascend/README.md) | B+C | Mainline declares Ascend 950 support; A2/A3 backend lives in a separate repo |
| TileLang-Ascend, separate tile-ai backend | [Pinned README](https://github.com/tile-ai/tilelang-ascend/blob/4805777d691b0c586e647fc0f975fa4cc306c00e/README.md) lists A2/A3 tests and GEMM / attention examples | B+C | Tracked separately by repo and hardware within the same ecosystem |
| Liger-Kernel, LinkedIn upstream | [Ascend install and backend](https://github.com/linkedin/Liger-Kernel/blob/42dc23c41dcaf1f95d858837aed5301fd4faa27a/README.md), [backend notes](https://github.com/linkedin/Liger-Kernel/blob/42dc23c41dcaf1f95d858837aed5301fd4faa27a/src/liger_kernel/ops/backends/README.md) | B+C | Mainline Ascend dispatch and HCCL; displays a CI badge (individual test logs unchecked) |
| FlagGems, flagos-ai upstream | [Ascend backend registration](https://github.com/flagos-ai/FlagGems/blob/4d3d9f70c9c92ae9adf004ed0202355fe26fd511/src/flag_gems/runtime/backend/_ascend/__init__.py), [BMM op](https://github.com/flagos-ai/FlagGems/blob/4d3d9f70c9c92ae9adf004ed0202355fe26fd511/src/flag_gems/runtime/backend/_ascend/ops/bmm.py) | B | Live Triton/CANN ops and NPU dispatch, with per-op exclusions |
| MMCV, OpenMMLab upstream | [Per-op Ascend matrix](https://github.com/open-mmlab/mmcv/blob/d2111bda571f3b3eb53954af6f9cff25f34e626f/docs/en/understand_mmcv/ops.md) and NPU C++ ops | B | Operator-level coverage; downstream MMDetection / 3D models need separate checks |
| DIOPI, DeepLink upstream | [Ascend build](https://github.com/DeepLink-org/DIOPI/blob/b179d61735ce26bcc6585f38d194455afe28d2dc/impl/ascend/CMakeLists.txt), [Ascend NPU impl](https://github.com/DeepLink-org/DIOPI/blob/b179d61735ce26bcc6585f38d194455afe28d2dc/impl/ascend_npu/CMakeLists.txt) | B | Third-party adaptation layer; per-op pass matrix unchecked |
| timm / pytorch-image-models, Hugging Face upstream | [NPU distributed code](https://github.com/huggingface/pytorch-image-models/blob/43b549bfe9d680bc94284cfd0b611152d18e97d7/timm/utils/distributed.py) | B | Changelog notes Ascend support phrased as "should work" |
| WeNet, wenet-e2e upstream | [AISHELL NPU training script](https://github.com/wenet-e2e/wenet/blob/be6ad97fdb512589df113042f7ff3a29d392fb38/examples/aishell/s0/run_npu.sh) and README install docs | B+C | Speech training entry point; hardware benchmark omitted |
| CogAgent, zai-org upstream | [Fine-tune docs](https://github.com/zai-org/CogAgent/blob/27498ca74268e05fdddd27f83c64671d50bc7146/finetune/README_en.md) show Atlas A2, `torch_npu`, and `transfer_to_npu` steps | C, in-repo example | Migration example only (no continuous hardware CI or original training info) |
| ContentV, ByteDance upstream | [demo.py](https://github.com/bytedance/ContentV/blob/8ad3ca206e4c9f0a29885de87476ce190a6c746d/demo.py) has `USE_ASCEND_NPU` and migration branches | B, demo scope | Provides an Ascend inference demo entry point |
| FunASR, ModelScope upstream | [Ascend notes](https://github.com/modelscope/FunASR/blob/2b4a0623613013b2b59ae289b189768426006cfa/docs/ascend_npu.md) log a contributor's partial 310P3 run; [deployment matrix](https://github.com/modelscope/FunASR/blob/2b4a0623613013b2b59ae289b189768426006cfa/docs/deployment_matrix_zh.md) lists limits | B+C, partial compat | Earlier contributor run diverges from later CPU checks; FunASR-Nano lacks an official production NPU runtime |

### Model inference and communication implementations found on follow-up

| Project and affiliation | Implementation or documentation | Grade | Scope of support |
|---|---|---|---|
| SemBlock, official TH-AI-Lab-PKU repo | [NPU device and precision handling](https://github.com/TH-AI-Lab-PKU/SemBlock/blob/c9507dbc82cbd17b900192596dfc1e80bc11cbea/llada/accelerator_utils.py), [environment and run guide](https://github.com/TH-AI-Lab-PKU/SemBlock/blob/c9507dbc82cbd17b900192596dfc1e80bc11cbea/README.md) | B+C | Train/eval paths call `torch_npu` plus device/BF16/cache helpers; SKU and Ascend benchmarks undisclosed. [Paper Section 5.1](https://arxiv.org/html/2606.04964v1) ran main tests on one NVIDIA H20 |
| SAID, official TH-AI-Lab-PKU repo | [Ascend-adapted guide](https://github.com/TH-AI-Lab-PKU/SAID/blob/792d6d3ec5d646262a11b2c7979bb46716af038e/README.md) walks through adding `torch_npu` and rewriting device/sync calls | C, manual edits | Default main-branch entry points stay on CUDA; the [paper](https://arxiv.org/html/2606.04974v1) lists no Ascend model or matching speedup |
| DeepInfer, official deepseek-ai repo | [Pinned support scope](https://github.com/deepseek-ai/DeepInfer/blob/a679bb86ce36e883a98a97733492b686e5b9a08e/README.md), [NPU attention call](https://github.com/deepseek-ai/DeepInfer/blob/a679bb86ce36e883a98a97733492b686e5b9a08e/deepinfer/npu_ops/vit_attn.py) | B+C | Names Ascend 950, CANN 9.2, and DeepSeek-V4.1-Flash. Ships an offline inference core; full serving needs KV management, disaggregation, and load balancing. README plots come from SM100 |
| DeepEP-Ascend, official deepseek-ai repo | [950DT validation config and limits](https://github.com/deepseek-ai/DeepEP-Ascend/blob/4dfccac4fc345519427e1019557301c9e59e9c76/README.md), [dispatch kernel launch](https://github.com/deepseek-ai/DeepEP-Ascend/blob/4dfccac4fc345519427e1019557301c9e59e9c76/csrc/kernels/ep/dispatch.hpp) | A+B, author comm microbenchmark | MoE dispatch/combine on Ascend 950DT and CANN 9.2.0, requiring a non-public PoC HDK and manual tuning; PP/Engram/Bucket remain experimental or unimplemented |
| Helios, official PKU-YuanGroup repo | [Pinned README](https://github.com/PKU-YuanGroup/Helios/blob/f1a8aadd7c42df29968b9ed73b5c3bc6ae2980c4/README.md) reports ~10 FPS video generation on one Ascend NPU | A, project-reported run; C | Omits 910 SKU; NPU repro path against the current CUDA/NCCL entry point remains unclear. 19.5 FPS and training opts came from H100 |
| LightX2V, ModelTC upstream | [Pinned dual-NPU launch script](https://github.com/ModelTC/LightX2V/blob/7d9cd357919478ee6f26b85f814595d6c3c06425/scripts/wan22/inference/distill/run_wan22_moe_i2v_distill_int8_4step_ulysses_npu.sh) for Ascend with Wan2.2 INT8/4step/Ulysses | B | Live deployment entry point; no public 910B/C perf or CI logs |
| vLLM-Omni / RainFusion, vllm-project integration | [Official RainFusion docs](https://docs.vllm.ai/projects/vllm-omni/en/latest/user_guide/diffusion/attention_backends/rainfusion/) invoke MindIE-SD sparse video attention on Ascend | C, official integration guide | Requires `mindiesd`; sequence parallelism uses Ulysses with `ring_degree=1`. [Source](https://github.com/vllm-project/vllm-omni/blob/c47ea33839041e6b835c4b39eb489123b15cd480/vllm_omni/diffusion/attention/backends/rainfusion_attn.py) excludes ring and AllGather-KV (runs with SP disabled). Warmup, skipped layers, and short clips fall back to dense |
| DeepGEMM-Ascend, official deepseek-ai repo | [Pinned README and benchmark](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/3a35326271b069b8b5bf1a754435acd6cc91575b/README.md), [numerical tests](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/3a35326271b069b8b5bf1a754435acd6cc91575b/tests/common.py) | A+B, author op microbenchmark | BF16/FP8/FP4 GEMM, MQA/MegaMoE, etc.; benchmark ran on 32-core 950DT (source writes CANN 9.20), reporting shape-specific utilization; scale layouts need platform adaptation |
| FlashMLA, deepseek-ai upstream | [Pinned support matrix](https://github.com/deepseek-ai/FlashMLA/blob/395cb3afbb331fef7b1b21e9340861b9436b42d8/README.md), [Ascend sparse prefill dispatch](https://github.com/deepseek-ai/FlashMLA/blob/395cb3afbb331fef7b1b21e9340861b9436b42d8/csrc/api/sparse_prefill.cpp) | A+B, author 950 op report | Ascend covers sparse prefill/decode; fused norm/RoPE and dense forward/backward are CUDA-only. Shape, cache, and ABI constraints vary by version |
| DeepSelect, deepseek-ai upstream | [Ascend TopK kernel](https://github.com/deepseek-ai/DeepSelect/blob/bfa4507d935f17ebfc3d0f00ff7d3c9a4d0e5c18/csrc/ascend_kernels/kernel.asc), [pinned README](https://github.com/deepseek-ai/DeepSelect/blob/bfa4507d935f17ebfc3d0f00ff7d3c9a4d0e5c18/README.md) | B+C | Ascend limits: BF16 input, int32 indices, topk≤4096, vocab/layout bounds, no sorting by value; FP32 sampling is CUDA-only; default build arch serves as compile config only |
| TileKernels, deepseek-ai upstream | [950 env requirements](https://github.com/deepseek-ai/TileKernels/blob/c1cf914a82e6901c679445f872051ce44ac2cc63/README.md), [Ascend Engram backward](https://github.com/deepseek-ai/TileKernels/blob/c1cf914a82e6901c679445f872051ce44ac2cc63/tile_kernels/engram/engram_gate_bwd_asc.py), [numerical reference test](https://github.com/deepseek-ai/TileKernels/blob/c1cf914a82e6901c679445f872051ce44ac2cc63/tests/engram/test_engram_gate_bwd.py) | B+C | Includes training backward ops; requires 950 and CANN≥9.2.0. Establishes library-level op support, with no full 950 training run published |

Keep an eye on reproducibility for this new batch too. A DeepGEMM-Ascend [maintainer comment](https://github.com/deepseek-ai/DeepGEMM-Ascend/issues/1#issuecomment-5907944599) scopes its performance numbers to 32-core 950DT, while "CANN 9.20" in the README sits in an open [typo discussion](https://github.com/deepseek-ai/DeepGEMM-Ascend/issues/29) with the exact build still pending. FlashMLA [#242](https://github.com/deepseek-ai/FlashMLA/issues/242) reports missing symbols during compilation on a specific 950DT/CANN setup, with no maintainer confirmation or official fix yet. Checking public Actions at the pinned commits of DeepGEMM-Ascend, FlashMLA, DeepSelect, and TileKernels turned up routine checks such as CodeQL and zero public 950 hardware correctness or performance runs (internal testing remains opaque).

### Historical run: profiling LLaDA2.1-flash on 910B

SGLang's generic NPU backend is already in the table above. Below is one community log broken out to examine the serving trace without double-counting the project. PR and issue states reflect November 11, 2026.

| Case and source | Actual configuration | Originally reported results | Evidence and context |
|---|---|---|---|
| LLaDA2.1-flash / SGLang historical run, April–August 2026 | [April 23 issue #23565](https://github.com/sgl-project/sglang/issues/23565): SGLang 0.5.10, TP=8, BF16, JointThreshold; 32 requests, 4096 input / 1536 output tokens, max concurrency 1; H20 on FlashInfer, 910B on Ascend backend | H20 / 910B output throughput 519.55 / 212.40 tok/s, mean TTFT 1355.06 / 3131.61 ms. [May 15 follow-up](https://github.com/sgl-project/sglang/issues/23565#issuecomment-4463490781) adds op and host-wait profiling using 2 requests, 4096 input, 100 output | Grade A firsthand community log. Backends, topologies, and generation traces were misaligned. [June 9 run](https://github.com/sgl-project/sglang/issues/23565#issuecomment-4661538231) switched to a fork, newer stack, and NPU FP16/online quant. Mini PRs [#27127](https://github.com/sgl-project/sglang/pull/27127), [#31772](https://github.com/sgl-project/sglang/pull/31772), and [#21094](https://github.com/sgl-project/sglang/pull/21094) merged; flash PR [#29433](https://github.com/sgl-project/sglang/pull/29433) closed unmerged; multiblock prefill [#31586](https://github.com/sgl-project/sglang/pull/31586) remains open and requires FlashInfer. Issue [auto-closed by bot for inactivity](https://github.com/sgl-project/sglang/issues/23565#issuecomment-5228946254) |

What makes this thread useful is that it breaks "it runs" down into debuggable bottleneck logs. Both April runs set BF16 and TP8, yet they ran different attention backends and mismatched total input and retokenized output counts, with no aligned generation trace, interconnect topology, or full stack dump. Logged output throughput and retokenized throughput measure different things, so that single gap cannot be pinned entirely on peak compute or memory bandwidth.

May and June were two separate measurement rounds. May 15 ran SGLang 0.5.10-post1 on CANN 8.5.0, torch/torch_npu 2.9.1, and sgl-kernel-npu 2026.04.15.rc4, with shorter profiling inputs/outputs than the serving benchmark; the suggested attention, MoE, host-scheduling, and memory fixes reflect the reporter's diagnosis. June 9 moved to a fork around SGLang 0.5.12 (mutable branch name only, no pinned SHA): NPU switched to CANN 9.0, torch 2.8.0, torch_npu 2.8.0.post4, FP16, and online quantization, while H20 stayed on BF16 and torch 2.11.0. NPU mean TTFT fell to 1367.51 ms, but precision, branch, stack, and batching all shifted together—hiding which change drove what, with no BF16 retest logged.

Merged code later focused on mini. On July 20, #27127 fused NPU QKV/RMSNorm/RoPE; on July 21, #31772 fixed memory handling after NZ weight conversion; on July 30, #21094 added vectorized decoding and skipped repeated attention init. Public model checks centered on LLaDA2.0/2.1-mini, pinned at [e856eae](https://github.com/sgl-project/sglang/commit/e856eae921980e58a38975fac36b0eb07e55f9b5), [c0ed009](https://github.com/sgl-project/sglang/commit/c0ed009f5b566be023661bd4e93065b8b4b8b31f), and [36afd44](https://github.com/sgl-project/sglang/commit/36afd442c7a96c4997f14fbc30058616581810b0). Flash PR #29433 posted branch numbers and closed unmerged on August 27; still-open #31586, pinned at [1859d14](https://github.com/sgl-project/sglang/blob/1859d14d5a424a733f42c676e2a4ec296c00d035/python/sglang/srt/dllm/config.py#L13-L22), requires FlashInfer for multiblock prefill, leaving Ascend out. The bot closed the issue for inactivity on August 9, unrelated to any verified fix.

### Huawei's foundational ecosystem

The base adaptation stack underpins everything else, so list it separately instead of counting shared components as separate enterprise adopters:

- TorchNPU / Ascend Extension for PyTorch registers Ascend devices, ops, memory, and distributed collectives. The official README says 2.5.1+ auto-registers, making explicit `import torch_npu` optional (though still recommended). Always search dependencies and device registration alongside imports. [Official docs](https://github.com/Ascend/pytorch/blob/master/README.md)
- MindSpeed and its LLM, RL, and MM suites supply training acceleration and specialized pipelines, tracked here under projects like Open-Sora-Plan and Haidass. Maintenance note: MindSpeed-RL's README says new feature integration paused in April 2026, keeping existing optimizations and issue handling while steering new work toward verl. [MindSpeed](https://github.com/Ascend/MindSpeed), [MindSpeed-LLM](https://github.com/Ascend/MindSpeed-LLM), [MindSpeed-RL](https://github.com/Ascend/MindSpeed-RL)
- TorchAir is the Ascend graph-compilation path within the execution stack. [Project](https://github.com/Ascend/torchair)
- MindSpore / MindFormers, MindIE, and ModelZoo cover the framework suite, inference engine ([MindIE-LLM](https://github.com/Ascend/MindIE-LLM)), and porting examples. Seeing a model in a sample repo tells you that version ships migration or run scripts; check the original paper for what trained it.

Look at the code layout: Ascend support now lives inside multiple non-Huawei upstream repos, wiring up device discovery, collectives, attention, MoE, and serving. The right summary is "auditable Ascend implementations now sit in mainstream open-source stacks," still short of full CUDA feature parity.

## 4. Materials kept outside the strong-evidence list

These leads stay documented with explicit reasons for exclusion.

| Entry or case | Current status | Reason and source |
|---|---|---|
| AcceLLM, 2024 | Simulation, listed separately | [Abstract](https://arxiv.org/abs/2411.05555) explicitly describes simulated evaluations with H100 and 910B2 |
| UNIT, NeurIPS 2024 | Conflicting author hardware text | [Final Appendix A.1](https://proceedings.neurips.cc/paper_files/paper/2024/file/dcfb4b195fe1ec750ef13312974b620e-Paper-Conference.pdf) writes both 128×910B 64GB (150 hours) and CUDA 11.7; conflict preserved without guessing |
| Parallel Scan on Ascend AI Accelerators | Candidate, full text pending | [OpenReview](https://openreview.net/forum?id=wPepcNWMhs) search snippet mentions 910B; direct access hit browser verification |
| AMLA, IndexSLM, A-IO, NPUMeter, AscQLUT | Needs deeper read | [AMLA](https://arxiv.org/abs/2509.25224), [IndexSLM](https://arxiv.org/abs/2607.09885), [A-IO](https://arxiv.org/abs/2604.09752), [NPUMeter](https://doi.org/10.1145/3820380), and [AscQLUT](https://www.sciencedirect.com/science/article/pii/S1383762126001578) remain at snippet depth pending full checks |
| Rethinking Expert Trajectory Utilization, RLKD | RL candidates, full text pending | [ACL entry](https://aclanthology.org/2026.acl-long.1528/) exceeded file-size limits; [RLKD PDF](https://ojs.aaai.org/index.php/AAAI/article/download/40710/44671) hit anti-bot blocking |
| LMGL-WD | Candidate, hardware and stage pending | [AAAI PDF](https://ojs.aaai.org/index.php/AAAI/article/download/38577/42539) unreadable directly; future checks still must split task training from base-LLM pretraining |
| Atmospheric and ocean model porting work | Candidate, config pending | [AAAI PDF](https://ojs.aaai.org/index.php/AAAI/article/download/41497/45458) unreadable directly; hardware specs withheld |
| MagicDrive-V2 | Compatibility lead, pending | [ICCV 2025 supplement](https://www.openaccess.thecvf.com/content/ICCV2025/supplemental/Gao_MagicDrive-V2_High-Resolution_Long_ICCV_2025_supplemental.pdf) returned 403 |
| AntAngelMed | Deployment guide only | [Official model card](https://huggingface.co/MedAIBase/AntAngelMed) documents 8×64GB 910B with vLLM-Ascend; training hardware and hospital rollout remain undisclosed |
| Third-party Ascend reproduction | Credited only to the reproducer | Third-party MindSpore / NPU ports stay separate from the original paper's hardware |
| MindIE / vLLM-Ascend guides for Qwen and others | Specific deployment path only | Tracked separately from original pretraining hardware or built-in NPU support in the model's repo |
| OpenRLHF | Unmerged upstream; fork leads exist | [Ascend PR #605](https://github.com/OpenRLHF/OpenRLHF/pull/605) closed unmerged; check any fork's version, path, and maintenance separately |
| HiFA4, 2026 | Analytical latency estimate | [Section 7 and Appendices B/J](https://arxiv.org/html/2607.04302v1) model instruction scheduling; target NPU unannounced, hardware timing deferred |
| HATA, 2025 | GPU paper vs later NPU RFC | [Original Section 5.1](https://arxiv.org/html/2506.02572v1) used CUDA/GPU; a [later vLLM-Ascend RFC](https://github.com/vllm-project/vllm-ascend/issues/5507) cites the method—track adaptation code separately |

News coverage works the same way. "Plans to adopt," "purchased hardware," "port finished," and "live in production" are four distinct milestones. Without verifiable code or experiment logs, procurement news, roadmaps, or anonymous tips provide no basis for crediting a company's full training stack to Ascend.

## 5. Interpreting the ecosystem map

### Real adoption is here, but entry counts measure nothing about market share

Vendor builds, joint research, external model experiments, and upstream open-source ports all appear side by side, putting Ascend well outside a single closed stack. The real shift is that more teams now publish checkable hardware and software configs.

Still, these records tell you nothing about installed base, revenue, market share, or cluster utilization. One model family produces multiple papers, one backend powers several frameworks, and multiple papers share one cluster. Papers, repositories, users, and chips are four different units—keep them unmixed.

### Migration difficulty lives across the stack, not in one import

A real port runs the entire chain: runtime and memory, operator coverage, autograd, distributed collectives, training parallelism, weight layout and sync, inference scheduling, and finally quality and serving SLOs.

Appendix D of Intern Lumina U2 is a textbook case: a migration shim barely scratched the surface—the team still had to fix grouped matmul, MoE backward, attention mask semantics, and memory caps. `transfer_to_npu` automates mechanical device renames, leaving operator semantics, speed, and numerical parity to engineers. The report also notes that leftover CUDA strings in code often persist in runs that actually execute on Ascend. [Adaptation details](https://arxiv.org/html/2610.20818v1)

Meanwhile, llama.cpp calls CANN directly, Paddle uses a custom device, and MindSpore runs its own stack. `torch_npu` is a great starting query and a terrible sole filter.

### Upstream integration is widening, while deployment hinges on the version matrix

Real code in Transformers, Accelerate, Diffusers, DeepSpeed, Ray, SGLang, and Liger beats any marketing page for auditability. Production reality still locks onto an exact tuple: chip subtype, driver, firmware, CANN, framework, plugin, model, precision, and parallel strategy. Change one piece and things break.

Four cases from this audit show why: LlamaFactory's older and newer docs disagree on QLoRA; ms-swift supports narrower Liger/SGLang slices than those upstreams; two LMDeploy pages for the same release disagree on A3 models; llama.cpp takes different precision paths on 310P versus 910B. "Supports Ascend" only becomes useful once pinned to an executable config matrix.

### Keep the original denominator in performance numbers

We skipped building a cross-paper "Ascend vs. GPU speedup table" because the comparisons rarely share a baseline:

- xLLM mostly compares serving frameworks on specified Ascend hardware, with version and SLO differences baked in.
- CloudMatrix384's system capacity, assigned experiment nodes, and idealized load-balancing projection are three distinct numbers.
- Intern Lumina U2's NVIDIA reference ran a smaller training budget, rather than an equal-budget shootout.
- DiC trained on 910B and measured throughput on A100; Attention Editing ran Figure 4 on H800.
- Op microbenchmarks, step time, end-to-end generation speed, serving goodput, energy, and TCO measure completely different things.

Whenever you cite a performance figure, keep the denominator intact: model and weight revision, precision, card count, software versions, input/output lengths, batch size, latency SLO, baseline, and whether the number is measured or projected. Drop one piece and the conclusion weakens fast.

## 6. Search coverage, method, and blind spots

### Why the first edition missed SemBlock and SAID

Both omissions were real. Searching full project names alongside `Ascend` turns up both official repos right away. SemBlock's [June 5, 2026 NPU commit](https://github.com/TH-AI-Lab-PKU/SemBlock/commit/ff1c3fde209682741f7b6742b601befe10fc535c) and SAID's [migration guide live by August 14](https://github.com/TH-AI-Lab-PKU/SAID/blob/a2d7f60dca8b5c1fb4d9defa9e5a9c296485cf5a/README.md) both predated the first edition, ruling out "unpublished" or "blocked by search engines."

The real gap sat in search structure: the first edition clustered around chip terms, major LLMs, and mainstream frameworks without bridging diffusion language models, paper companion repos, and sibling team projects. Neither SemBlock nor SAID highlights Ascend in its title or abstract. The evidence lives in the repo—wrapped inside `accelerator_utils.py` for SemBlock, and written as manual steps in the README for SAID. Scanning code imports misses README-only ports; paper testbeds and follow-on open-source adaptations need separate searches.

The first edition already included B/C adaptations and searched beyond `910B` or `import torch_npu`, so neither "no 910B run" nor "single-keyword filter" explains the miss. Without saved query logs, rankings, or screening records from round one, we can only document the coverage gap rather than reconstruct which exact query dropped them.

### How the follow-up changed the method

Beyond adding two entries, we added five cross-check paths:

- Expand by subfield: pair diffusion LMs, block decoding, KV cache/offload, long-context comm, quantization, sparse matrices, and GNNs with Ascend, Atlas, CANN, HCCL, and NPU disambiguation terms.
- Cross-check papers and repos both ways: trace papers to repos (README, deps, device wrappers, ops, entry points, tests), and repos back to papers so GPU paper numbers stay attached to GPU hardware.
- Follow teams and dependencies: trace sibling lab projects, related work, citations, and explicit dependencies (e.g., serving engines down to comm and kernel libraries), deduplicating library and caller.
- Widen past 910B: keep 910C, 950, Atlas box names, and unspecified Ascend entries separate without guessing SKUs.
- Log negative and incomplete findings: manual ports, unmerged PRs, GPU benchmarks, access blocks, and bare dependency mentions stay labeled honestly rather than padding the list.

Going forward, log each query's date, hits, keep/drop reason, and version read, separating abstract, full-text, and code checks. Zero Ctrl-F hits never substitute for reading the experiment section. PV-Decoding's conflicting HTML, PDF, and final specs show why contradictory primary sources belong side by side instead of picking whichever line looks most specific. Date newly found records by their primary source version, separate from the discovery date.

### Search scope and remaining blind spots

Searches ran in small batches by topic and source: find candidates via search engines, then verify against primary papers, appendices, model cards, and repo files. Alongside `import torch_npu`, code queries covered `torch.npu`, `npu_fusion_attention`, HCCL, CANN, AscendC, ACLNN, NPU backend directories, dependency lists, and CI configs, deduplicating mirrors, forks, and upstream/downstream packages.

Common query groups spanned five axes:

- Hardware terms: `Ascend`, its Chinese name, `Ascend 910`, `910B`, `910C`, `NPU`, plus Atlas / CANN context.
- Task terms: pretraining, fine-tuning, inference, serving, RL, GRPO, multimodal, diffusion, GNN, operator, compiler, scheduling, HPC.
- Sources and domains: arXiv, ACL Anthology, NeurIPS / ICLR / MLSys / USENIX proceedings, GitHub, Hugging Face, ModelScope, Gitee / GitCode, and official docs.
- Reverse tracing: following experimental setups, READMEs, porting guides, and run examples back to hardware and code.
- Branch and identity checks: tracking repo moves, renames, official dedicated branches, and release branches. AReaL's Ascend branch and FlagGems' upstream backend are easy to miss if you stick to old names or default paths.

We respected tool quotas and site access limits—no proxy rotation, CAPTCHA bypass, or aggressive crawling—and used aggregators, auto-summaries, and crawl dates purely as leads before checking primary sources.

Even so, large blind spots remain: unpublished enterprise clusters, private repos, unindexed new commits, full appendix coverage, and material shared only on GitCode/Gitee or Chinese-language forums. ONNX, TVM, JAX, classic CV/speech, small academic tasks, and edge deployments remain far from exhausted; any paper blocked by verification or download errors stays marked pending.

The four highest-value follow-ups: verify actual hardware CI run logs; collect public training logs and reproductions; align doc compatibility matrices to exact releases; and track missing SKU disclosures plus final venue versions and errata for pending papers. The rule stays simple: stop every claim right where the evidence stops.

## 7. How to use this map

If you want proof of real adoption, start with stage-by-stage hardware records for FRAME, CodeGeeX, Spark-Prover-X1, Open-Sora-Plan, Intern Lumina U2, and xLLM. If you are planning a port, check the compatibility matrix for your exact framework, inference backend, and release version rather than copying another model's recipe. If you are benchmarking or buying hardware, rerun your own workload under identical quality, latency, and cost constraints.

The bottom line is straightforward: Ascend runs inside real training and inference pipelines at multiple organizations, and open-source support now spans major upstream repositories. Maturity still comes down to the tuple of task, version, and hardware. Tightening evidence quality per entry matters far more than stuffing more names into the list.
