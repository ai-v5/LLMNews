---
title: "Inside AI Scale-Out Networks: Packet Flow, Flow Control and Recovery in RoCEv2, veRoCE and UBG"
date: 2026-11-22T14:18:32+08:00
summary: "Tracing a 9,001-byte RDMA Write down to wire overhead, we compare packet headers, flow control, multipathing and fault recovery across RoCEv2, ByteDance veRoCE and Huawei UBG, with a fixed-budget acceptance test."
last_modified_at: "2026-12-22"
section: explainer
label: "AI cluster interconnects"
tags: [Scale-out, RoCEv2, veRoCE, UBG, RDMA, AI clusters]
demo: false
sources:
  - title: "IBTA InfiniBand Architecture Specification"
    url: "https://infinibandta.org/ibta-specification/"
  - title: "Volcengine veRoCE protocol specification"
    url: "https://volc-developer.tos-cn-beijing.volces.com/course/1765958096125_beb86bae351fa165dba84add1c01d92a.pdf"
  - title: "Huawei UBG / SF9300 announcement"
    url: "https://www.huawei.com/cn/news/2026/9/hc-ai-infra-aiwan-campus"
  - title: "IANA port registry"
    url: "https://www.iana.org/assignments/service-names-port-numbers?search=479"
permalink: /en/2026/11/22/ai-scale-out-rocev2-veroce-ubg/
translated_on: "2026-12-22"
source_sha256: "199798739e678cdf3f7bd5a1162efd06bd373870d805cb91d103d2ad323e10ac"
---

On the same 800G port, a single RDMA flow hugs line rate, yet MoE All-to-All backs up inside the switch and one flapping link can stall a whole training step. Port speed only tells you how fast bits leave the wire. Cluster efficiency turns on three other questions: **how packets spread across paths, how much gets replayed when one drops, and which layer keeps the collective in flight moving.**

RoCEv2 is the standardized wire protocol and multivendor procurement baseline. ByteDance veRoCE turns on out-of-order reception, selective retransmission and per-path rate control at the endpoints; it reuses parts of an existing Ethernet base, though endpoint NICs and stacks must change as well. Huawei UBG targets native UB endpoints across supernodes paired with high-radix switches. Public materials cover its software interface, product positioning and several vendor metrics; SF9300’s wire bitmap and retransmission state machine remain unpublished. Because the three sit at different layers, a single table of maximum accelerator counts will not rank them.

## 1. Three layers to separate: buses, back-end fabrics and APIs

Training back-end scale-out networks carry cross-supernode DP gradient reductions, EP token dispatch/combine and CP KV/state exchanges, plus optional disaggregated prefill/decode KV transfers and RL weight refreshes. Scale-up domains favor high bandwidth, low latency and tight coupling. Crossing that boundary brings extra hops, failure domains, congestion and narrower cuts. Keeping EP local while running DP across domains validates that split specifically. Production operators typically separate front-end logging, data and checkpoint traffic from back-end collectives—Meta splits the two networks and budgets capacity differently inside an AI Zone versus across zones. [Meta SIGCOMM 2024](https://engineering.fb.com/wp-content/uploads/2024/08/sigcomm24-final246.pdf)

| Technology | What it is | Endpoint and switch pairing | Availability and prerequisites |
|---|---|---|---|
| RoCEv2 | IB transport over UDP/IP, typically on an L3 Ethernet Clos | RoCE RNIC/SuperNIC plus Ethernet switches; coordinate PFC, ECN, queues and routing | Public wire protocol; packet spraying, endpoint reordering and selective retransmission depend on silicon and devices |
| ByteDance veRoCE | Verbs-compatible RDMA transport with a different wire protocol | Both ends must support and negotiate the profile; source hashing uses standard ECMP, while switch spraying and trimming need switch support | Public technical PDF; verify card SKUs, profiles, production deployments and cross-vendor interop item by item |
| Huawei UBG | Unified Bus Gateway: native URMA path across supernodes with paired switches | Native NPU endpoints (EIDs), matching software stack and SF9300-class switches rather than ordinary RoCE RNICs | CANN interfaces, open-source patches and product announcements are public; product wire spec and third-party benchmarks remain undisclosed |

veRoCE is unrelated to Huawei Cloud EFI’s [vRoCE](https://support.huaweicloud.com/usermanual-ecs/ecs_03_4503.html) and distinct from VOQ. VOQ schedules switch input queues by destination egress to ease head-of-line blocking; it lives in the switch scheduler, separate from the endpoint wire protocol. [Cisco on VOQ](https://www.cisco.com/c/en/us/solutions/collateral/silicon-one/silicon-one-wp.html)

## 2. RoCEv2: walking a 9,001 B RDMA Write across the wire

An application posts a Work Request to the SQ, and the NIC uses QP context to emit SEND, WRITE, READ or an atomic. WRITE carries the remote address and rkey from the sender; SEND needs a pre-posted receive WQE at the destination; READ sends a request first and receives data in response. Reliability on connected RC traffic comes from the RDMA transport endpoints, since UDP delivers best-effort. RoCEv1 uses L2 Ethernet encapsulation (EtherType 0x8915). RoCEv2 rides IP/UDP to destination port 4791, typically varying the source port for ECMP entropy. [IBTA specification](https://infinibandta.org/ibta-specification/) · [IANA registry](https://www.iana.org/assignments/service-names-port-numbers?search=479)

```text
Ethernet [optional VLAN] | IPv4/IPv6 | UDP | BTH | opcode-specific extension headers
                         | RDMA data | Pad | ICRC | Ethernet FCS
```

The 12 B BTH holds the opcode, pad count and 24-bit destination QPN and PSN fields. The 16 B RETH carries an 8 B remote VA, 4 B rkey and 4 B total message length on the first packet only. In an ACK, the 4 B AETH reports syndrome and MSN. The table below models RC WRITE (no immediate), IPv4 without options, no VLAN and a 4096 B RDMA path MTU. With headers included, IP MTU must reach at least 4156 B—4096 B covers the RDMA payload alone. [Microchip RoCE IP guide](https://ww1.microchip.com/downloads/aemDocuments/documents/FPGA/ProductDocuments/UserGuides/ip_cores/directcores/roce_ug.pdf) · [Linux RXE opcode table](https://github.com/torvalds/linux/blob/master/drivers/infiniband/sw/rxe/rxe_opcode.c)

| Packet | Opcode / PSN | Payload + pad | Total IP length | Ethernet frame incl. FCS | Wire-time equivalent bytes |
|---|---|---:|---:|---:|---:|
| First | 0x06 / s | 4096 + 0 | 4156 | 4174 | 4194 |
| Middle | 0x07 / s+1 | 4096 + 0 | 4140 | 4158 | 4178 |
| Last | 0x08 / s+2 | 809 + 3 | 856 | 874 | 894 |

Base overhead is Ethernet 14 + IPv4 20 + UDP 8 + BTH 12 + ICRC 4 + FCS 4 = 62 B, plus 16 B RETH on the first packet; per-frame wire time adds 8 B preamble/SFD and 12 B IFG. Forward serialization efficiency is **9001 / 9266 = 97.14%**. Against 400GbE’s decimal 50 GB/s, that gives an ideal one-way ceiling of roughly 48.57 GB/s. Real throughput subtracts PHY/FEC, congestion, retransmissions, PCIe/DMA, reverse ACKs and competing flows. A typical cumulative ACK (0x11 + AETH) takes about 66 B on frame and 86 B of wire time, batched by the receiver’s coalescing policy.

**Two CRCs cover different spans.** Ethernet FCS checks each link hop. ICRC covers normalized IP/UDP/BTH, extension headers, payload and pad, skipping Ethernet/VLAN/FCS and the ICRC itself. TTL and the IP field carrying ECN are masked per spec so routing hops and ECN marks pass validation cleanly; source/destination IPs and UDP ports remain unmasked. ICRC handles integrity only, leaving authentication to security layers above. [Linux RXE ICRC implementation](https://github.com/torvalds/linux/blob/master/drivers/infiniband/sw/rxe/rxe_icrc.c)

**An ACK stops at the remote NIC.** A plain WRITE emits no remote receive CQE. When the remote side must be notified, switch to an operation like `WRITE_WITH_IMM` with a pre-posted receive WQE, then pair it with GPUDirect memory visibility and CUDA synchronization before consuming the data. [GPUDirect RDMA guide: memory ordering](https://docs.nvidia.com/cuda/gpudirect-rdma/)

## 3. Four control loops: flow control, congestion, reliability and routing

| Control loop | Signal / feedback | Action and engineering cost |
|---|---|---|
| PFC | Neighbor queue pressure → per-priority 802.1Qbb PAUSE | Pauses an entire priority class upstream rather than one flow. Size headroom for line rate, propagation, feedback delay and max frame size. Congestion spills across shared-priority traffic, and cyclic dependencies can lock pauses—configure and test watchdogs and fallbacks |
| ECN/CNP | Switch marks ECN packets CE → receiver NIC sends CNP | Sender NIC slows down, commonly via DCQCN (other algorithms exist). Slow thresholds or loops collide with PFC and loss; overly aggressive marking starves throughput |
| RC reliability | PSN, ACK/NAK, retries and timeouts | Basic stacks such as RXE drop out-of-order packets on a gap and send a sequence NAK, replaying a run from the gap; enhanced implementations vary. Lost ACKs/NAKs or severe congestion fall back to slower timers |
| ECMP / adaptive routing | Five-tuple, QP entropy, queue and link state | Chooses packet paths only. Static ECMP stays stable but hashes elephant flows together; flowlets need inter-burst gaps; per-packet spraying balances load while driving up reordering and receiver state |

[PFC documentation](https://networking-docs.nvidia.com/doca/sdk/flow-control) · [RoCEv2 ECN/CNP](https://enterprise-support.nvidia.com/s/article/understanding-rocev2-congestion-management) · [Original DCQCN paper](https://conferences.sigcomm.org/sigcomm/2015/pdf/papers/p523.pdf) · [Corresponding RXE implementation](https://github.com/torvalds/linux/blob/master/drivers/infiniband/sw/rxe/rxe_resp.c)

Start buffering budgets with port BDP. At 800 Gb/s (100 GB/s one way), assuming a **20 µs** closed feedback loop lets a sender inject about 2 MB before hearing back. PFC headroom needs the hop-by-hop delay plus many-to-one burst aggregation. When 64 ranks blast a hot expert simultaneously, average bandwidth barely flinches; tail latency follows burst size at the hot egress, loop reaction speed and queue dwell time. Meta’s production data shows real gains from extra QPs, wider ECMP hashing and traffic engineering, alongside aggressive ECN hurting certain collectives. Turn PFC on or off based on measured noise, traffic mix and buffer headroom.

## 4. veRoCE: tolerate reordering, retransmit only gaps

This section draws on the [Volcengine protocol PDF, §§3, 5, 7–8](https://volc-developer.tos-cn-beijing.volces.com/course/1765958096125_beb86bae351fa165dba84add1c01d92a.pdf). The December 2025 v2.0.4 draft listed port 4794 as a candidate; the [March 6, 2026 IANA registration](https://www.iana.org/assignments/service-names-port-numbers?search=479) formally assigns UDP **4794**. Under §9, connection setup (REQ/REP/RTU) stays on RoCEv2 port 4791 and negotiates via the existing CM Vendor ID field: success moves data and ACKs to 4794, failure falls back to RoCEv2. This is an IANA port registration separate from IETF/IBTA standards, so endpoints still need NIC hardware that parses the new headers.

- **Header changes.** Ethernet/IP/UDP and the core BTH frame remain, with selected flags, opcodes and extension headers redefined or added. In §3, MSNETH (message sequence), POETH (in-message packet offset for placement) and RQETH (receive-side message sequence for receive-queue matching) take 4 B each. SACKETH takes 20 B—a 24-bit starting PSN, 8-bit valid length and 128-bit bitmap—dedicated to missing packets, separate from cumulative completion ACKs. Each direction tracks separate 24-bit PSN spaces for request packets versus READ responses/AtomicAck. Headers shift with opcode and profile: §5.4.1.3 direct-placement WRITE puts a RETH on **every packet** pointing to its target subrange (standard RoCE includes it on First/Only). Those extra bytes buy a concrete property: later fragments place directly even when First arrives late or drops.
- **Placing while repairing gaps.** When s and s+2 arrive without s+1, the receiver logs the hole and places s+2 immediately instead of holding packets in the switch to sort later. SACK lets the sender replay just s+1 rather than everything after it. Early on, late packets look identical to lost ones; Lazy SACK, proper window sizing, deduplication and timeout fallbacks keep fast retransmission from misfiring. The 128-bit SACK bitmap sits separately from hardware reorder-window limits, and out-of-window packets can drop silently. Under the 800G, 20 µs estimate above, 2 MB in flight equals about 488 packets of 4 KiB; real reorder windows depend on path-rate delta, arrival skew, QP count and NIC buffering.
- **Two multipath control modes.** When the source NIC rotates UDP source ports, ordinary ECMP spreads packets while the endpoint knows which path each packet took—enabling connection- or path-level rate control. If switches spray per packet without giving endpoints path identity, the protocol limits that mode to connection-level control. FCC supports rate- or window-based loops, backed by RTT probes, ECN/CNP and ACK coalescing.
- **Packet trimming.** Under congestion, a trimming-capable switch strips payload, keeps the header, updates integrity fields and forwards the marker to the receiver, which sends a Drop NAK naming the exact PSN. Cut fiber, path black holes, dropped trim markers or exhausted windows still rely on timeouts, rerouting and upper-layer recovery.
- **Completion semantics.** Under §10.1, DDP remote WRITE/SEND and local READ offer no packet-order memory visibility. Observing the final byte does not mark completion, and an error CQE may appear alongside writes from later messages. Consumers must wait on CQEs with device synchronization and insert an explicit fence whenever overlapping cross-message writes depend on order.
- **Profile-by-profile hardware checks.** P0 is the RoCEv2 baseline; P1 requires veRoCE core features centered on WRITE and related ops; P2 adds selective ACK/retransmit, DDP, multipathing, per-path control and trimming endpoints; P3 extends to READ/SEND/atomic, shared receive queues and UD. Verify firmware, driver/provider, GPU/NPU Direct DMA, individual opcodes, PFC, switch load balancing/trimming and fallback behavior instead of assuming every NIC supports the top profile. An [upstream xsc driver email](https://lists.openwall.net/netdev/2026/11/04/494) reveals implementation clues for QP modes and remains in mailing-list discussion.

The [official Volcengine portal](https://developer.volcengine.com/resource/7584346532149723178) and [release write-up](https://developer.volcengine.com/articles/7641550136838520868) report +11.2% training, +48.4% All-to-All and 95.7% NIC bandwidth under 2% packet loss in Volcengine’s scenarios. Each figure reflects its own internal benchmark; comparing head-to-head against UBG or predicting restart-free fault recovery requires matching topology, traffic mix, random/bursty loss patterns, run variance and tail latencies.

## 5. UBG: clarify the data path before counting a million chips

Huawei’s [HC 2026 compute architecture announcement](https://www.huawei.com/cn/news/2026/9/hc-lingqu-agent-ai) splits in-rack/cross-rack UB from cross-supernode UBG. A [CANN HIXL patch](https://gitcode.com/cann/hixl/pull/612) names **Unified Bus Gateway**, native A5 URMA endpoints and EIDs. The official [HIXL guide](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/commlib/hixlug/llmcrv2_42_25.html) illustrates `protocol: ubg`, device-side placement and a 128-bit hex comm ID alongside UBoE and RoCE examples. A later [HIXL rename PR](https://gitcode.com/cann/hixl/pull/818) moved the external option to `ub_rtp` while keeping UBG inside hcomm; check your installed version. Public docs expose the API surface and software abstractions—URMA as the access model, Jetty and TP as endpoint abstractions—while wire-level field widths and packet formats remain separate.

- **UBC, UBoE and UBG are distinct.** UB/UBC handles scale-up inside a supernode. UBoE carries UnifiedBus over Ethernet, and Huawei’s [2025 announcement](https://www.huawei.com/en/news/2025/9/hc-xu-keynote-speech) notes it runs on existing Ethernet switches. UBG handles cross-supernode links and maps to the `UB_RTP/UBG` code path in CANN. [UB-Mesh](https://arxiv.org/abs/2503.20377) describes a hierarchical topology design rather than switch port maps or packet formats. A [vLLM Ascend PD heterogeneous wiring guide](https://github.com/vllm-project/vllm-ascend/blob/main/docs/source/tutorials/features/pd_disaggregation_mooncake_multi_node.md) routes intra-supernode traffic over the internal path and selects UBG, UBoE or RoCE per domain on the parameter plane as distinct networks. Dual-mode switch support and endpoint configuration rules are separate checks. [IANA 4792’s IP Routable Unified Bus](https://www.iana.org/assignments/service-names-port-numbers?search=479) entry is a separate registration; UBG’s actual port remains undisclosed.
- **Ports and shipments.** The [SF9300 announcement](https://www.huawei.com/cn/news/2026/9/hc-ai-infra-aiwan-campus) pairs the switch with Ascend A5/A6 in a two-tier, multiplane topology. The [data center network announcement](https://e.huawei.com/cn/news/2026/solutions/enterprise-network/xinghe-intelligent-data-center-network) cites roughly 30% lower networking investment and 40% lower end-to-end latency in vendor-selected comparisons. Up to 1024 radix headlines a high-fanout, million-accelerator architecture; translating that into 800G ports per ASIC, full bisection bandwidth or shipped scale requires hardware datasheets. On the same launch page, 176×1.6T, ~280T and 2 µs describe **a separate cross-rack scale-up switch**. The [CloudMatrix384 paper](https://arxiv.org/html/2506.12708v2#S3.SS2) documents deployed UB scale-up with RoCE scale-out.
- **Where disclosure stops.** The launch cites LLR for microsecond lossless recovery on transient link flaps; NIC, ToR and full-plane failures require separate verification. An [hcomm implementation PR](https://gitcode.com/cann/hcomm/pull/3968) exposes QoS/Jetty parameters, while credit units, ECN/PFC equivalents, congestion algorithms, reorder bitmaps, retransmission windows and timers stay private. Bit-level SF9300 wire headers, multivendor interop reports and a 2026 SKU wire spec remain unavailable publicly; Huawei’s earlier [UB technical paper](https://www-file.huawei.com/admin/asset/v1/pro/view/6ca306adab0a4852bacffce25f5573ec.pdf) covers architectural EID and congestion concepts.

## 6. Side-by-side: Spectrum-X, UEC, InfiniBand and MRC/MetaRoCE

| Technology | Verifiable addition | Distinctions and requirements |
|---|---|---|
| NVIDIA Spectrum-X | Spectrum switches coordinate with SuperNICs and endpoint reordering for packet-level adaptive routing, congestion control and telemetry | Ships as a paired hardware/software stack from one vendor. [Vendor architecture](https://developer.nvidia.com/blog/optimize-large-scale-ai-workloads-with-nvidia-spectrum-x/) |
| UEC / UET | Public specification **1.1**; end-to-end transport supports spraying, tunable ordering and trimming, plus 1.1 local scale-up profile and CSIG | Runs on UDP 4793, independent of RoCE; full multivendor interop continues to mature. [Version history](https://ultraethernet.org/specification-history/) · [1.1 release](https://ultraethernet.org/ultra-ethernet-consortium-releases-specification-1-1-advancing-ai-and-hpc-networking/) |
| InfiniBand | Dedicated fabric and RDMA ecosystem with virtual-lane hop-by-hop flow control, adaptive routing and select in-network collectives | Distinct from Ethernet PFC; SHARP coverage depends on switch, software and collective type. [Quantum-X800](https://www.nvidia.com/en-us/networking/products/infiniband/quantum-x800/) |
| OCP MRC / MetaRoCE | Public multipath specification (MRC) and Meta’s standalone transport design (MetaRoCE) | Each is its own stack, separate from veRoCE and generic RoCE switches. [OCP MRC 1.0](https://www.opencompute.org/documents/ocp-mrc-1-0-pdf) · [MetaRoCE](https://engineering.fb.com/2026/08/24/networking-traffic/metaroce-rdma-transport-ai-ethernet/) |

RoCEv2 anchors on multivendor procurement, deep Linux/verbs and diagnostic tooling, and documented large-scale production runs. veRoCE brings Volcengine workload results, a published spec, an IANA port and third-party driver clues inside a narrower ecosystem. UBG bets on a native NPU data path and high-radix compute-network co-design within the Ascend stack. Measure openness across three separate gates: **public API, public wire spec, and verified multivendor interop.**

## 7. Fault recovery: tracking from the first bad packet to the training step

Split recovery into four stages: fault detection, traffic rerouting, endpoint repair and upper-layer recovery. Stages often overlap, so report end-to-end duration alongside each component.

| Fault | Recovery owner | Acceptance metrics |
|---|---|---|
| Bit error / brief single-link flap | PHY/FEC, link-level replay or end-to-end selective retransmit | Affected packets and replayed bytes per event, time to first correct completion, tail stall |
| Single spine/uplink down or degraded | ECMP/AR or NIC path remapping onto a narrower cut | Post-remap **directional capacity**, PFC spill, path black holes and long tails |
| Port / full NIC / ToR / plane failure | Physically independent rails plus NIC/driver, MR, QP and CCL coordination | Whether the active collective continues or must rebuild its communicator |
| Rank, process, NPU/host or site failure | Elastic runtime, app idempotence, checkpointing and rescheduling | Lost steps, rejoin time and data validation (above the network layer) |

Ignore bare ACKs or port LEDs as sign-off proof. Track five numbers: **time to the first verified post-fault operation**, time to sustain 90% of surviving-link baseline throughput, step wall-time p95/p99/p99.9, abort/restart rate and output validation. Measure on the actual hardware and CCL version; the [NCCL ACK timeout](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html#nccl-ib-timeout) formula `4.096 µs × 2^timeout` sets a local timer step, distinct from path RTT.

## 8. Network budgeting and acceptance: cuts first, then controlled runs

**Find the tightest cut first.** An ideal completion lower bound for any batch is at least `max(max sender bytes / one-way send capacity, max receiver bytes / one-way receive capacity, busiest directional fabric cut bytes / directional cut capacity)`. Sends and receives overlap, so check each direction independently rather than masking a one-sided hotspot behind full-duplex headline rates. A 64×800G leaf at 32 down / 32 up gives 3.2 TB/s each way (1:1). At 48 down / 16 up (3:1), uniform cross-leaf traffic shares 1.6 TB/s—well below 100 GB/s per downlink. Lose one of those 16 uplinks and the cut shrinks to 1.5 TB/s, often with nonlinear congestion. Higher radix cuts tiers, trading against optics, cabling, independent power, blast radius and spare capacity.

**Keep bidirectional line rate separate from payload.** One full-duplex 800GbE link delivers **100 GB/s** one way and **200 GB/s** TX+RX theoretically. Targeting **190 GB/s bidirectional payload** per accelerator demands at least 95% line utilization even with balanced traffic; at the 97.14% packet efficiency above, ideal application throughput tops out around 194.3 GB/s before retransmissions and system losses. **300 GB/s bidirectional** exceeds one 800G link physically. Where multiple NPUs share a NIC, map injection topology, PCIe/on-device paths and rail assignments first.

Run two orthogonal comparisons across five steps:

1. **Match line rate, topology and semantics:** Lock per-accelerator directional injection, NIC-to-GPU/NPU binding, switch silicon and hop count, MTU, node count, oversubscription, CCL algorithm, protocol version, data type, routing distribution and load. Test vendor-tuned configs alongside an equal-cost production baseline, and call out any protocol that requires a different topology.
2. **Match total network budget:** Roll NICs, switch ports, optics, cabling, power and spare domains into one bill, comparing cluster scale attainable at identical training or inference SLOs.
3. **Ramp from small and clean to large and noisy:** Start with single/multi-flow runs, fixed-rate incast, reordering and mixed elephant/mice flows. Move to EP 64/128/256/512 variable-length A2Av, CP ring, DP SR/AR and H-FSDP prefetch, then layer KV transfer, RL refit and background traffic. Replay real expert skew and archive per-rank completion times plus the skew distribution.
4. **Pull redundancy one piece at a time in the lab:** At matching fault times and loads, test short link flaps, a dead spine, a host rail, a ToR and a rank separately. Log retransmissions, SACKs, NAKs, CNPs, ECN marking rate, PFC pause duration, peak queues, port rates/drops, RNIC/NPU reorder windows and checkpoint/abort counts. Report peaks and p99, signing off control plane, data plane and application separately.
5. **Keep one metric ledger:** Useful bytes/s per accelerator, directional switch-port wire bytes/s, collective completion time (CCT), exposed communication on the critical path, step MFU and SLO-compliant verified good steps/hour. NCCL bus bandwidth is a collective-normalized estimate, so sample port TX+RX separately. Adopt CCT and directional utilization from [UEC Collective Benchmark 1.0](https://ultraethernet.org/wp-content/uploads/sites/20/2026/10/UEC-Performance-Spec-v1.0.pdf), adding concurrent collectives, background load and fault cases yourself.

My selection order is straightforward: **default to RoCEv2 when multivendor procurement and operations lead; A/B-test veRoCE under existing budget when Ethernet elephant-flow hash collisions or occasional loss drive tail latency; compare UBG directly against RoCE/UBoE on identical load only when running primarily Ascend and pushing more EP/CP across supernodes.** Sign-off boils down to one line: after a given fault, how many ranks survive, and how fast do they finish the next correct collective on time?

## 9. From a few servers to 400,000 accelerators: campuses, fiber and switch tiers

### 9.1 What “400,000 accelerators” actually refers to

The closest public U.S. figure to 400,000 is **OpenAI/Oracle/Crusoe’s Stargate Abilene**. Press reports placed planned capacity across eight buildings near 400,000 Blackwell chips. [Oracle’s campus page](https://www.oracle.com/data-centers/abilene/) confirms eight buildings, 1,100 acres and roughly 4 million sq ft of floor space; [Crusoe’s phase-one announcement](https://www.crusoe.ai/resources/newsroom/crusoe-announces-flagship-abilene-data-center-is-live) reports phase one live on OCI and hundreds of thousands planned on an integrated network once all eight buildings finish; [OpenAI’s April 2026 post](https://openai.com/index/building-the-compute-infrastructure-for-the-intelligence-age/) confirms GPT-5.5 trained on GB200s on site. Read these figures across four distinct counts: **campus capacity, delivered buildings, live GPUs and GPUs inside one job.** [Press capacity report](https://www.theinformation.com/articles/pressure-rises-oracle-finish-openai-data-center)

| U.S. site | Disclosed first-party facts | Undisclosed details |
|---|---|---|
| **Stargate Abilene, Texas** | 8-building campus, OCI/GB200 live; OpenAI confirms MRC multipath deployment and published a two-tier multiplane derivation up to ~130,000 endpoints | Final 400K cabling map, interbuilding route lengths, GPUs per building, interbuilding cuts, whether one Clos spans all 400K |
| **Prometheus, Meta** | Hundreds of thousands of GPUs; up to **20,736 GPUs** per building on multitier Ethernet; separate multitier BAG across buildings spanning **2 km to 100+ km** with multi-Pb/s regional links; delay-sensitive traffic stays intra-replica while tolerant traffic crosses buildings | Whether buildings match in size, total pod switch tiers, fixed cross-building bandwidth per GPU, any single 400K job |
| **Fairwater, Microsoft** | [Wisconsin design](https://blogs.microsoft.com/blog/2025/09/18/inside-the-worlds-most-powerful-ai-datacenter/) details three buildings, two-story data halls and an 800G full fat tree per pod; [AI WAN](https://news.microsoft.com/source/features/ai/from-wisconsin-to-atlanta-microsoft-connects-datacenters-to-build-its-first-ai-superfactory/) links Wisconsin, Atlanta and other sites; OpenAI confirms MRC | 120,000 miles reflects cumulative dedicated fiber mileage; campus-to-campus distances and nonblocking scope remain separate (two stories describe building floors, not switch tiers) |
| **Colossus II, xAI** | [SpaceX SEC filing](https://www.sec.gov/Archives/edgar/data/1181412/000162828026042639/spaceexplorationtechnologi.htm) describes phased Memphis/Southaven rollouts across the state line: roughly 110K GB200s followed by roughly 110K GB300s | Whether both batches joined one synchronous job; [gen-1 Colossus Spectrum-X specs](https://nvidianews.nvidia.com/news/spectrum-x-ethernet-networking-xai-colossus) apply to generation one |

[Meta’s Prometheus write-up](https://engineering.fb.com/2026/10/19/data-center-engineering/inside-prometheus-meta-gigawatt-scale-supercluster/) lays out distance and tiering clearly: inside buildings Meta ran DSF (switch-side subpacket multipathing, VOQ, credits and reordering), later adding shallow-buffer NSF (adaptive routing in switches, endpoint reordering) once NICs handled out-of-order placement. Across buildings it built a deep-buffer BAG on Arista 7800 / Broadcom Jericho3; [Meta’s BAG post](https://engineering.fb.com/2026/02/09/data-center-engineering/building-prometheus-how-backend-aggregation-enables-gigawatt-scale-ai-clusters/) cites typical **4.5:1** oversubscription from in-building L2 to BAG, with separate ratios between BAGs. Optimizing halls for low latency and interbuilding fabrics for cuts, reach, bounded failure domains and isolation naturally drives distinct switch choices.

### 9.2 Port math: three tiers, four tiers or two-tier multiplane?

“Tier” counts topology levels. A two-tier leaf–spine cross-leaf hop crosses **leaf → spine → leaf** (3 switches); three-tier cross-pod hops usually hit 5; four-tier cross-domain hops hit 7. Those counts cover the scale-out Clos alone, setting aside in-node NVLink/UB, management and front-end networks.

Take a regular folded Clos model: **one equal-rate endpoint per GPU, effective switch radix r=2h, half down/half up ports below the top tier, equal link speeds, zero reserve and zero oversubscription.** Endpoint limits come out to **2h²** (two tiers), **2h³** (three) and **2h⁴** (four). In two tiers, spines expose r ports to r leaves carrying h endpoints each; in three tiers, leaves and aggregation switches form r pods (h leaves × h endpoints per pod), joined by core groups. That captures port-cut capacity; live balance still depends on ECMP hashing or adaptive routing. [Clos construction reference](https://doi.org/10.1145/1402958.1402967)

| Configuration | Reproducible endpoint cap | Engineering takeaway |
|---|---:|---|
| 4–16 servers, 8 GPUs each | 32–128 GPUs; single switch or two tiers | Redundancy and cabling push real device counts above the mathematical floor |
| 64×800G, 2 / 3 / 4 tiers | 2,048 / 65,536 / 2,097,152 | At 800G per GPU and radix 64, reaching 400K regularly requires 4 tiers or hierarchical domains |
| 128 effective equal-rate ports, 3 tiers | 524,288 | At 800G per port, each switch needs 102.4 Tb/s across silicon, ports and optics alike |
| 512×100G, eight 100G planes per GPU, 2 tiers | **131,072 GPUs**, all planes serving the same endpoints | Total is 131,072 GPUs (eight 100G planes split each GPU’s injection) |
| 1024×100G effective radix, multiplane 2 tiers | 524,288 (mathematical model) | Requires validating logical fanout, port/lane mapping, interbuilding optical budgets and fault isolation (worked example, separate from Abilene) |

Expansion normally follows “fill racks → fill leaf downlinks → add leaves under the same spines.” At 8 GPUs per server with one port per GPU, a radix-64 two-tier block holds 2,048 GPUs (256 servers). Past that point, group two-tier blocks into pods or split injection across planes to lift effective radix. Racks serve as convenient boundaries, while power, cooling, cabling zones and rank maps can align independently.

Apply row three to 400,000 equal-speed endpoints. At radix 128, each full pod holds 4,096 endpoints—98 regular pods, the last partially filled. Standard wiring without core compression yields 6,250 leaves (64 endpoints each), 6,272 aggregation switches and 4,096 cores: **16,618 logical switches** (before spares, front-end and management). Multi-switch chassis or ASIC modules alter physical counts; sharing external ports across GPUs lowers both endpoint counts and per-GPU injection.

The [OpenAI/collaborators MRC/SRv6 paper](https://arxiv.org/html/2605.04333v1#S2) and [deployment blog](https://openai.com/index/mrc-supercomputer-networking/) detail a production approach: slice an 800G **aggregate injection** into 8×100G planes, count a 51.2T switch as 512 effective 100G ports, and wire 256 downlinks × 512 leaves per plane to clear 100,000 endpoints in two tiers. MRC pairs packet spraying, endpoint out-of-order placement, selective retransmission and SRv6 routing to steer around faults while any path lives. Losing one of eight genuinely independent equal-bandwidth planes leaves **87.5%** injection, stretching full-load transfer time to at least 8/7 before recovery, congestion and scheduling overhead; optical paths sharing a NIC, conduit, power rail or firmware domain fail together. [Paper §5](https://arxiv.org/html/2605.04333v1#S5) cites an anonymous 50K-GPU pretraining cluster dipping ~25% in throughput during a 4×200G optical flap without restarting, plus a 75K-GPU job routing past a T1 outage—while losing all sublinks on one NIC module can still kill the QP.

### 9.3 Estimating distance and fiber latency from campus area

Abilene’s 1,100 acres equal about **4.45 km²**, or an equal-area square ~**2.11 km** on a side. Four million sq ft averages **46,500 m²** per building, or a single-story square ~**216 m** per side. Real runs wind through trays, patch panels, underground ducts and physically separated A/B paths; area simply anchors the order of magnitude.

| Location | Planning one-way fiber length | One-way fiber propagation only |
|---|---:|---:|
| Same or adjacent data hall | 100 / 500 m | 0.49 / 2.45 µs |
| Short / long campus interbuilding | 0.5 / 2 / 3 km | 2.45 / 9.8 / 14.7 µs |
| Cross-campus or metro sensitivity | 10 / 100 km | 49 / 490 µs |

Single-mode fiber has an effective group index near 1.468, giving **4.9 ns/m** (**4.9 µs/km**) of propagation; RTT doubles that floor before switching, retimer/FEC, NIC, queuing and transceiver delays. [Corning fiber spec](https://www.corning.com/media/worldwide/coc/documents/Fiber/PI1450_3-2015.pdf) Take a three-tier cross-pod path with four 100 m and two 500 m runs: **1.4 km total**, or ~6.9 µs one way—budget using actual routes. Short copper or active cables cover racks; example single-mode DR/FR optics reach **500 m / 2 km**. Longer spans call for checking module compatibility, MPO/LC connector loss, wavelengths and line gear: Meta uses 800G-ZR coherent optics past ~10 km, while shorter interbuilding hops use standard optics matched to their budget. [NVIDIA LinkX optics specs](https://docs.nvidia.com/networking/display/400g100gpam4ovdev/Transceivers-and-Fiber-Details-100G-PAM4)

**Distance reshapes flow control.** On 800G, assuming ACK/feedback takes at least one RTT, 2 km of fiber alone puts **1.96 MB** in flight; 100 km puts **98 MB** in flight before switch queues. Those figures are end-to-end BDPs for sizing endpoint windows, reorder buffers, loss feedback and deep buffers; per-hop PFC headroom continues to follow single-hop delay.

### 9.4 Building for 400,000 accelerators: fast domains, then hierarchical comms

Aiming at 400,000 accelerators, I favor composing **server/rack → data-hall unit → intra-/adjacent-building training domain → campus/metro aggregation**, then reserving zero oversubscription for domains the workload truly needs. Picture a budget scenario of **8 buildings × 50,000 accelerators**. At NVL72 density, 400K / 72 comes to ~**5,556 compute-rack equivalents** (~694 per building plus network racks). Using Meta’s published GB300 **135 kW/rack** as a magnitude check puts compute racks near **750 MW** before networking, storage and facility overhead.

Cross-building bandwidth is the easiest number to underestimate: 50,000 endpoints × 800G equals **40 Pb/s of one-way access**. If the interbuilding cut sits at 1/4 of access, that demands **10 Pb/s one way**—**12,500 full-rate 800G links** (or 6,250 at 1/8). Summed across 400K endpoints, theoretical one-way injection hits **320 Pb/s**, requiring **160 Pb/s** of one-way bisection under balanced all-to-all cross-half traffic. Practical designs lean on hierarchical reduction, locality, asymmetric injection and oversubscription, plus explicit reserve fiber and correlated-fault isolation.

- **Single large synchronous job:** Keep TP and the hottest EP inside NVLink/UB or low-latency domains, place long-sequence CP based on KV/state volume, and push more aggregatable DP or infrequent sync across domains. Cross-domain DP still warrants measuring volume, overlap, compression, post-aggregation trips and step tails after a link loss; widely spread EP All-to-All lacks natural in-building reduction, so hot experts spanning buildings saturate the cut first.
- **Schedulable compute pool:** Let each building or campus host independent jobs, using intersite links for replica placement, checkpoint migration, async sampling and weight pushes. That legitimately delivers a 400K-accelerator cluster, serving a different contract than a fine-grained synchronous fabric.
- **Press for five acceptance numbers:** actual ranks/GPUs in the largest successful sync job, one-way goodput per GPU in and out of each domain, usable bandwidth on the narrowest interbuilding cut, actual A/B fiber lengths and RTT, and job survival after losing the largest single domain. Total chips, total fiber, “two tiers” and peak rate leave all five unanswered. Anchor evaluations on disclosed topologies and fill gaps with the port model.
