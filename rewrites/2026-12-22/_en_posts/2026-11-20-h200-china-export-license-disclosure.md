---
title: "U.S. H200 export license disclosure: 879,868 chips approved, and what stands before delivery"
permalink: /en/2026/11/20/h200-china-export-license-disclosure/
date: 2026-11-20T17:00:00+08:00
summary: "A U.S. House disclosure captures BIS export license decisions as of May 11, 2026: 879,868 of 3.44 million chips applied for were approved across NVIDIA H200 and AMD MI325X, with all 21 approved entries listed as unshipped at the time."
last_modified_at: "2026-12-22"
section: explainer
label: "Compute capacity and export controls"
tags: [H200, AMD, AI compute, Export controls]
demo: false
sources:
  - title: "U.S. House Foreign Affairs Committee disclosure, November 19"
    url: "https://foreignaffairs.house.gov/news/press-releases/chairman-brian-mast-exercises-legislative-authority-to-publicly-release-ai-chip-license-information-for-china"
  - title: "House Foreign Affairs Committee two-page summary"
    url: "https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-HFAC-Summary.pdf"
  - title: "BIS licensing decisions, four-page itemized table"
    url: "https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-of-BIS-License-Decisions.pdf"
  - title: "January 15 Federal Register: License review policy for advanced computing chips"
    url: "https://www.govinfo.gov/app/details/FR-2026-01-15/2026-00789"
  - title: "November 19 Federal Register: Separate interim final rule"
    url: "https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23529.pdf"
translated_on: "2026-12-22"
source_sha256: "cd715e245859956f8822a25a09c9674c502f0634e7f5c162f4ac6769941252d6"
---

On November 19, U.S. local time, the House Foreign Affairs Committee released itemized records of how the Commerce Department's Bureau of Industry and Security (BIS) handled China-related export license applications for the H200 and MI325X. What happened that day was the disclosure itself. BIS made the underlying decisions; the snapshot cuts off on May 11, 2026, covering 21 approved entries for nearly 880,000 chips, all listed as unshipped at the time. [Committee announcement](https://foreignaffairs.house.gov/news/press-releases/chairman-brian-mast-exercises-legislative-authority-to-publicly-release-ai-chip-license-information-for-china) · [November 19 committee meeting notice](https://democrats-foreignaffairs.house.gov/2026/11/meeks-delivers-remarks-during-hfac-disclosure-of-bis-licenses-of-nvidia-amd-chips-to-china/)

## Four buckets in the ledger: approved, returned, pending, and denied

The [committee's two-page summary](https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-HFAC-Summary.pdf) gives the totals. The [four-page BIS decision table](https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-of-BIS-License-Decisions.pdf) lists each entry's exporter, data center operator or ultimate consignee, chip count, status, and final location. Dates in the table are submission dates, and statuses cut off on May 11, 2026. Summing the 54 visible rows matches the summary totals:

| Status on May 11 | Entries | Chips | What it means |
| --- | ---: | ---: | --- |
| Approved, not yet shipped | 21 | 879,868 | BIS cleared the transaction; no shipment logged in the table |
| Returned without action (RWA) | 9 | 1,888,950 | No license issued; tracked separately from substantive denials |
| Submitted | 23 | 600,342 | Still in the queue, with no approval or denial logged |
| Denied | 1 | 75,000 | Explicitly denied; counted separately from RWA |
| Total | 54 | 3,444,160 | Total application volume covered by the disclosed table |

Per [BIS's official RWA guidance](https://www.bis.gov/media/documents/snapr-faqs.pdf), returns stem from cases like applicant cancellation or missing a deadline to supply additional information. The public table omits the reason for each individual return. Dividing 879,868 by 3,444,160 gives roughly 25.55%, the chip-weighted approval share in this snapshot. The remaining 74.45% splits across returned, pending, and denied entries, with only 1 entry—75,000 chips—explicitly denied. These figures track volume submitted to BIS, which is a separate metric from deduplicated purchase orders.

## Which companies appear: separate exporter from final location

The table below lists selected companies from the 21 approved entries. Product scope follows the summary, while rows are grouped by exporter. Board variants, full server configurations, and delivery volumes stay out of the public table.

| Company or group | NVIDIA | AMD | Total approved chips |
| --- | ---: | ---: | ---: |
| Tencent and listed subsidiaries | 75,000 | 75,000 | 150,000 |
| ByteDance and listed subsidiaries | 75,000 | 75,000 | 150,000 |
| DiDi | 24,780 | 75,000 | 99,780 |
| Alibaba | 75,000 | 0 | 75,000 |
| Kuaishou | 0 | 75,000 | 75,000 |
| Baidu | 43,000 | 0 | 43,000 |
| JD.com | 41,300 | 0 | 41,300 |
| BYD | 4,000 | 0 | 4,000 |
| **All 21 entries** | **579,868 (17 entries)** | **300,000 (4 entries)** | **879,868** |

Three details tend to get muddled in second-hand summaries:

1. **Tencent's 445,000 figure sits on a separate application line.** The committee notes a separate NVIDIA application for 445,000 H200 chips for Tencent that was not fully reflected in the May 11 summary. Inside the approved table, Tencent's 150,000 chips split evenly: 75,000 from NVIDIA and 75,000 from AMD. The public documents leave any overlap between the 445,000-chip filing and the table entries unstated, so keep it on its own line separate from the 150,000 approved chips.
2. **"Chinese company" follows corporate ownership, separate from deployment site.** The summary defines the label by location, headquarters, or ultimate parent. Out of 948,950 chips applied for under Alibaba and its subsidiaries, two entries list Malaysia as the final location, both marked RWA. A note at the end of the table also cites two approved Lenovo licenses covering chips including H200 for overseas server manufacturing and R&D, authorized strictly for destinations outside China.
3. **Lists, filing roles, and violation findings are three separate tracks.** The committee cross-checked these May records against the June 2026 1260H list to raise oversight questions. That list postdates the snapshot and operates independently of the BIS Entity List or any finding of a transaction violation. Likewise, a company named in a filing as a potential server installation site is listed separately from the ultimate consignee; establishing diversion requires separate evidence.

## How the rules review them: case-by-case is only the entry gate

The [BIS final rule effective January 15, 2026](https://www.govinfo.gov/content/pkg/FR-2026-01-15/pdf/2026-00789.pdf) shifted qualifying exports to end users in China or Macau from a presumption of denial to case-by-case review. Hardware has to clear both thresholds at once: TPP below 21,000 and total DRAM bandwidth below 6,500 GB/s. TPP is a regulatory metric; actual model throughput still needs to be measured in FLOPS, MFU, and tokens/s.

- **Supply and capacity:** Applicants must show U.S. customer orders stay on schedule and that comparable or more advanced foundry capacity reserved for U.S. end users goes unaffected. Exports to China and Macau also face a 50% cap: cumulative TPP must stay within half of the cumulative TPP already shipped to U.S. end users for the same product during the specified window. That cap anchors export volume to U.S. shipments of the same product.
- **End users, end uses, and remote access:** Applicants go through screening, physical security checks, and certifications, with extra conditions covering certain remote IaaS users and uses. Clearing the two chip thresholds is one requirement to enter that review.
- **Pre-shipment validation:** Even after approval, qualifying batches exported from the U.S. undergo technical verification at a qualified U.S. third-party lab before shipping, import, and acceptance follow.

A separate rule took effect the same U.S. date: the [November 19 BIS interim final rule](https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23529.pdf). Amended Section 742.6 keeps the existing case-by-case thresholds for eligible China and Macau exports. New Section 744.24 adds data center end-use restrictions covering defined scenarios where a single facility or interconnected centers give companies headquartered or ultimately parented in specified locations access to more than 12 million TPP in aggregate. That 12 million figure measures aggregate TPP, on a separate scale from January's per-chip threshold and raw chip counts. Congress's May archive captures an earlier snapshot; assessing how the November rule applies to any specific transaction requires checking it directly against the new text.

## What this actually means for compute supply

Between policy approval and usable capacity sit four distinct milestones: a U.S. license, vendor shipment, delivery at destination, and an online cluster.

The May table's "unshipped" status fixes the picture on May 11. On its November earnings call, NVIDIA reported $2.4 billion in licensed Hopper data center sales to China during the prior quarter, said it had stopped shipping those products there at the time, and excluded China data center compute revenue from next-quarter guidance. [NVIDIA earnings](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/) · [Reuters coverage of the earnings call](https://www.reuters.com/world/china/nvidia-stops-shipping-us-approved-ai-chips-china-2026-11-18/) That $2.4 billion figure is revenue—converting it into H200 units requires pricing and product mix. Halting shipments reflects NVIDIA's shipping call at that point; the status of prior licenses and AMD's deliveries need their own evidence.

For training or inference capacity planning, I would put approved-but-unconfirmed licenses in a scenario column and build the baseline only from hardware backed by batch delivery and acceptance receipts—paired with verified SKU, inter-node fabric, power, cooling, software stack, and available machine hours. Taking [NVIDIA's HGX H200 specifications](https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory-h100-h200-b200/latest/components.html) as an anchor (141 GB HBM3e and 4.8 TB/s per GPU), those numbers let you frame initial memory and bandwidth bounds for long-context and low-batch decode. Actual tokens/s and large synchronous training pools still hinge on parallelism, network topology, and end-to-end efficiency.

This disclosure puts a number on the potential supply the U.S. approved through May. How much schedulable compute actually reached users in China is a ledger that starts after delivery, acceptance, and cluster bring-up.
