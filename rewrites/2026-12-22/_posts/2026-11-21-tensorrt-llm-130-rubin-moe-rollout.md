---
title: "TensorRT-LLM 1.3.0：Rubin MoE 开始管 die，RL 更新要卡策略边界"
date: 2026-11-21T05:33:00+08:00
summary: "Rubin SM107 仍是预览。这次升级真正要分开验收三件事：NVFP4 MoE 的 die 本地化、权重更新时的请求边界，以及旧 TensorRT engine 的硬迁移。"
last_modified_at: "2026-12-22"
section: explainer
label: "推理与强化学习系统"
tags: [NVIDIA, TensorRT-LLM, Rubin, MoE, 低精度, 强化学习]
demo: false
sources:
  - title: "NVIDIA：TensorRT-LLM v1.3.0 Release"
    url: "https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0"
  - title: "NVIDIA：旧 TensorRT 后端迁移指南（v1.3.0）"
    url: "https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/docs/source/legacy/tensorrt-backend-removal.md"
  - title: "NVIDIA：AsyncLLM 接口（v1.3.0）"
    url: "https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/_torch/async_llm.py"
  - title: "NVIDIA：RL 权重更新实现（v1.3.0）"
    url: "https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/llmapi/rlhf_utils.py"
  - title: "NVIDIA：在途请求权重更新测试（v1.3.0）"
    url: "https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tests/unittest/_torch/ray_orchestrator/multi_gpu/test_inflight_weight_update.py"
---

升级 [TensorRT-LLM v1.3.0](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)，真正要看的是三条底盘变化：MoE 数据摆放开始管到 Rubin GPU 内的 die，RL rollout 权重更新接进了请求调度，旧 TensorRT engine 路径彻底下线。NVIDIA 于北京时间 2026 年 11 月 20 日 10:45 公开这一版，标签指向提交 `c66df86`。三项变化各自影响不同的生产环节，分开验收才靠谱。

## 一、Rubin 仍是 SM107 Preview，先盯已知问题

发布说明给 Vera Rubin 标的是 SM107 Preview，点名支持的模型有 DeepSeek-V4 和 Kimi K3。Preview 阶段没有生产支持承诺，Blackwell 上调通的 MTP / NVFP4 配方搬到 Rubin 也得重新验证。建议分三关过：模型能加载、预期的量化和 kernel 真的被选中、线上负载能守住原来的 SLO。

这一版直接列了两个会卡验收的问题，据[版本说明](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)：

- Kimi-K3 NVFP4 的 tokenizer 在打包的 Transformers 版本下可能加载失败，卡在启动正确性。
- P/D 分离部署跑 DSpark 时，draft KV 没传给 generation worker，可能拉低接受率，直接抬高同模型的有效生成成本。聚合部署不受影响。

堆算力绕不开这两个问题，上线前必须单独回归。

## 二、MoE 不止看位宽，还要看权重落在哪个 die

### 先分清改动落在哪一层

| 变化 | 实际改的是哪一段 | 覆盖边界 |
|:--|:--|:--|
| Rubin NVFP4 MoE 的 locality domain（uGPU） | NVIDIA 描述为把该路径的内存访问留在对应 GPU die 内。默认开启，可用 `DISABLE_LOCALITY_DOMAINS=1` 做消融。 | 仅覆盖该路径；其他算子仍可能走远端 HBM，EP 的 dispatch / combine 照常通信，收益随 shape 变化。 |
| MXFP8 W8A8 linear / MoE | 计算时的权重与激活格式。发布说明以 MiniMax-M3 checkpoint 为例。 | 作用域在 linear 和 MoE 的计算格式；其他层类型、KV、累加和通信可保持原有精度。 |
| Marlin W4A16 NVFP4 | 4-bit 权重存储配合 16-bit 激活路径，面向 Hopper/Ada 部署。 | 读取 NVFP4 权重，实际计算走 16-bit 激活路径，拿不到原生 W4A4 峰值。 |
| NVFP4 冷页压缩 | 低精度存放部分冷 KV 页，需手动开启，活动 GPU KV dtype 保持不变。 | 压缩只覆盖选中的冷页，活跃 token 的 QK/PV 仍走活动 KV 精度；整网 KV 省多少取决于冷页占比，直接套 4× 会高估。 |

计算后端和通信实现同样要分开看。v1.3.0 新增了多个 MoE 计算后端和 NCCL-EP 后端，其中 `CUTEDSL_FC12` 标为 Rubin 专用。一个后端进了备选列表，具体模型和 shape 默认是否选中还得现查。跑测试时建议把 W/A/KV 精度、实际 kernel 名、scale 方案、专家分片和传输精度一并记下来（[版本说明](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)）。

建议用一组固定的真实路由，在低并发 decode 和高吞吐 prefill 下分别开关 die-local 路径对比。只看 GPU 总 HBM 吞吐太粗，得拆到专家 GEMM、dispatch / combine、跨 die 流量、每 rank 活跃专家数和 token 数：die 内省下的流量，可能被热门专家拖慢最慢 rank 的等待时间吃掉。倍率得自己测，发布说明给不出这个数；最终只看固定 TTFT/ITL 门槛下的合格输出吞吐。

## 三、RL rollout 重点：先定清每批 token 归哪版策略

v1.3.0 公告了在途权重更新和 MoE Router Replay。Router Replay 返回的是 token 级专家路由；要复现一条完整 rollout，还得自己存好采样配置、策略版本、token 和 logprob。

翻一下这版的源码：[`AsyncLLM`](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/_torch/async_llm.py) 把 RL 接口绑在 Ray 编排上；默认 [`WorkerExtension`](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tensorrt_llm/llmapi/rlhf_utils.py) 从进程间共享句柄（IPC）加载权重，更新走等待请求排空的控制路径，同时也留了显式的非排空模式。

随版自带的[单元测试](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/tests/unittest/_torch/ray_orchestrator/multi_gpu/test_inflight_weight_update.py)跑在定制 worker、TP=2 的单层 TinyLlama 上，测通了两件事：更新前提交的请求能正常结束，更新后的新请求 logits 对得上 Hugging Face 参考。这个测试关掉了 KV 块复用。至于开着前缀复用时旧缓存怎么隔离、更新前的请求是否全程只跑在同一版策略上，以及非排空模式下究竟有多少暂停和重算开销，都得进自己的验收清单。

验收建议把两种策略拆开跑。要严格版本边界，就排空旧策略请求再切权重。允许在途更新，就得把暂停、重算和丢弃比例测出来，同时校验 KV 和轨迹上的权重版本。做法是固定 prompts、生成长度分布和 trainer/rollout 拓扑，分四段计时：

1. trainer 完成参数导出，到 rollout 副本可取；
2. 跨进程或跨机传输、重分片、量化及加载；
3. 临界区内的暂停、缓存失效或重算；
4. 全部 rank 完成新版本校验，到首个合格 rollout 返回。

最后按四项指标比方案：合格 rollout tokens / 整个更新周期、p95 更新停顿、策略滞后，以及打到同等质量目标所需的加速器小时。IPC 拷贝时长和稳定期 decode TPS 各只切到周期里的一小段，单机 IPC 接口覆盖的也是本机共享路径；跨机权重分发单独验证。

## 四、旧 engine 彻底下线，这是硬迁移

[迁移指南](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/v1.3.0/docs/source/legacy/tensorrt-backend-removal.md)写得很直白：PyTorch 现在是 TensorRT-LLM 唯一的执行后端。旧 TensorRT engine 的构建、转换和运行链路全部退役，包括 `trtllm-build`、`TrtLlmArgs`、`trtllm-bench --engine_dir`；旧 C++ Executor 和运行时 API 一并移除；Triton 集成只保留 `llmapi` 模型。下线的是 TensorRT-LLM 里的 engine 后端本身，NVIDIA TensorRT 产品还在，新的 PyTorch 路径也会继续调用定制 CUDA kernel。新部署直接加载受支持的 checkpoint 就行。

迁移时建议先留好可回滚的旧服务，用同一份 checkpoint 跑影子对照。顺序是先对齐模型与 tokenizer、输出和 logprobs、工具接口契约，再测冷启动、显存、长上下文和 SLO goodput。还有两个隐蔽的配置变更容易让 A/B 失真：显式 CLI 参数现在优先于 YAML，P/D 的 KV 传输默认超时改成了 60 秒（[版本说明](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)）。照抄旧参数，实际生效的配置可能已经变了，对照前先核一遍解析后的配置。

落实到排期，我的建议很明确：存量线上服务先清旧 engine 兼容账；新采购和跨平台调优，把 die 本地性单列成独立变量去测；RL 团队最先卡死策略版本边界——更新完跑得再快，产出的轨迹不符合训练规则，就没有净收益。
