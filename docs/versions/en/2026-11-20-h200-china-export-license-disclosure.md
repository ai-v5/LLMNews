---
title: "U.S. disclosure on H200 export licenses: Why approval for nearly 880,000 chips does not establish delivery"
permalink: /en/2026/11/20/h200-china-export-license-disclosure/v1/
date: 2026-11-20T17:00:00+08:00
summary: "A U.S. House disclosure captures license decisions as of May 11. The 54 entries cover applications for 3.44 million NVIDIA H200 and AMD MI325X chips. Of those, 879,868 chips were approved across 21 entries, all listed as unshipped."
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
translated_on: "2026-12-03"
source_sha256: b1a24d9cd0c98197fe8acb9b3a6df20666d38b3c46fa0a5d9c49c535ee72d0a1
layout: post
lang: en
version_of: /en/2026/11/20/h200-china-export-license-disclosure/
alternate: /2026/11/20/h200-china-export-license-disclosure/v1/
---

**On November 19, U.S. local time, the House Foreign Affairs Committee published records of how the Commerce Department's Bureau of Industry and Security (BIS) handled China-related export license applications for the H200 and MI325X. The itemized disclosure was new. The approvals for nearly 880,000 chips predate it, and the documents do not show Chinese companies buying, receiving or bringing those chips online.** The committee disclosed the records. BIS made the decisions. [Committee announcement](https://foreignaffairs.house.gov/news/press-releases/chairman-brian-mast-exercises-legislative-authority-to-publicly-release-ai-chip-license-information-for-china) · [November 19 committee meeting notice](https://democrats-foreignaffairs.house.gov/2026/11/meeks-delivers-remarks-during-hfac-disclosure-of-bis-licenses-of-nvidia-amd-chips-to-china/)

## Four categories in the records: Submitted, returned, denied and approved but unshipped

The [committee's two-page summary](https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-HFAC-Summary.pdf) gives the totals. The [four-page BIS decision table](https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-of-BIS-License-Decisions.pdf) identifies the exporter, data center operator or ultimate consignee, chip count, status and final location for individual entries. Dates in the table are **submission dates**. Status is as of **May 11, 2026**. Summing the 54 visible entries reproduces the summary.

| Status on May 11 | Entries | Chips | Interpretation |
| --- | ---: | ---: | --- |
| Approved, not yet shipped | 21 | 879,868 | BIS approved the transactions. No shipment was recorded for these entries. |
| Returned without action (RWA) | 9 | 1,888,950 | No license was issued. A return does not constitute a substantive denial. |
| Submitted | 23 | 600,342 | The table records neither approval nor denial. |
| Denied | 1 | 75,000 | Counted separately from RWA. |
| Total | 54 | 3,444,160 | Number of chips covered by the disclosed applications. |

[BIS's explanation of RWA](https://www.bis.gov/media/documents/snapr-faqs.pdf) lists reasons including applicant cancellation or failure to supply additional information in time. The public table does not give a reason for each return. Approved chips represent **25.55%** of the total, roughly 879,900 divided by 3.4442 million. That is a **chip-weighted approval share** in this snapshot, neither a case approval rate nor a shipping rate. The remaining 74.45% cannot all be called denials. Application volume also does not measure unique purchase orders.

## Which companies appear? Separate the exporter from the final location

This table names some companies in the 21 approved entries. The summary defines the product scope. The detailed breakdown groups entries by exporter. Board type, full server configuration and delivery volumes are not individually disclosed.

| Company or group | NVIDIA entries, chips | AMD entries, chips | Total approved chips |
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

Three details are easily lost in retellings.

1. **Tencent's 445,000 figure is an application quantity.** The committee says a separate NVIDIA application for 445,000 H200 chips for Tencent was not fully reflected in the May 11 summary. Adding it to the 150,000 chips approved for Tencent would be unjustified, as would assuming no overlap. Only 75,000 of those 150,000 approved chips appear under NVIDIA.
2. **A Chinese company may deploy elsewhere.** The summary defines Chinese companies by location, headquarters or ultimate parent. Of the applications for 948,950 chips for Alibaba and subsidiaries, two name Malaysia as the final location. Both were RWA. The table also mentions two approved Lenovo licenses covering chips including H200, for overseas server manufacturing and R&D. Those licenses do not authorize shipment to a location in China.
3. **A list entry, a transaction role and a violation finding are distinct.** The committee compared the records with the June 2026 1260H list it cites to raise oversight questions. That list postdates the May snapshot. Inclusion is different from inclusion on the BIS Entity List or a finding that a particular transaction violated rules. A company named as a possible installation site in an application is not necessarily the ultimate consignee. Its mention does not establish diversion.

## What case-by-case review requires

The [BIS final rule effective January 15, 2026](https://www.govinfo.gov/content/pkg/FR-2026-01-15/pdf/2026-00789.pdf) moved qualifying applications for exports from the U.S. to end users in China or Macau from a presumption of denial to case-by-case review, subject to technical and documentation requirements. Both thresholds apply: **TPP below 21,000 and total DRAM bandwidth below 6,500 GB/s**. TPP is a regulatory technical metric. It does not report measured model FLOPS, MFU or tokens/s.

- **Supply and capacity.** Applicants must show that U.S. customer orders will not be delayed and that comparable or more advanced foundry capacity otherwise available to U.S. end users will not be diverted. They must also show that aggregate TPP for the relevant exports to China and Macau does not exceed 50% of aggregate TPP already shipped to U.S. end users for the same products in the specified window. This percentage does not set a general approval rate for purchase orders.
- **End users, end uses and remote access.** The rule requires screening, physical security measures and certifications. Additional conditions apply to some remote IaaS users and uses. Meeting the chip thresholds is only one condition for this review.
- **Pre-shipment validation.** Even after approval, qualifying batches exported from the U.S. require technical specification checks by a qualified U.S. third-party laboratory. Shipping, importing and accepting delivery are subsequent milestones.

A **separate document** took effect on the same U.S. date as the disclosure. The [November 19 BIS interim final rule](https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23529.pdf) retains the eligible China/Macau case-by-case thresholds in amended Section 742.6. Section 744.24 adds data center end-use restrictions covering defined circumstances where a single data center or interconnected centers give enterprises headquartered, or ultimately parented, in specified locations access to over 12 million TPP in aggregate. **That is 12 million aggregate TPP**, distinct from a chip count and from January's per-chip threshold. The May records disclosed by Congress cannot settle how the November rule applies to a specific transaction.

## What does this tell us about compute supply?

**U.S. approval, vendor shipment, delivery and an available cluster are four separate milestones.** An unshipped status in May does not establish zero shipments through November. On its November earnings call, NVIDIA said it sold $2.4 billion in licensed Hopper data center products to China in the previous quarter but was no longer shipping such products there at the time. Its next-quarter guidance also excluded China data center compute revenue. Revenue cannot be converted directly to H200 units. The shipment statement establishes neither blanket revocation of earlier licenses nor AMD's delivery status. [NVIDIA earnings](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/) · [Reuters coverage of the earnings call](https://www.reuters.com/world/china/nvidia-stops-shipping-us-approved-ai-chips-china-2026-11-18/)

For training or inference capacity planning, treat **licensed units without confirmed delivery** as a scenario. A baseline needs at least receipts for batch delivery and acceptance, followed by confirmation of SKU, inter-node fabric, power, cooling, software stack and available machine time. For example, [NVIDIA's HGX H200 specifications](https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory-h100-h200-b200/latest/components.html) list 141 GB HBM3e and 4.8 TB/s per GPU. These numbers inform long-context and low-batch decode estimates. Actual tokens/s and the ability to build a large synchronous training pool also depend on parallelism, topology and end-to-end efficiency. **The disclosure quantifies potential supply previously approved by the United States. It cannot quantify the additional compute that users in China can schedule today.**
