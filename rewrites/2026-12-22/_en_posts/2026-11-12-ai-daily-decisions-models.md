---
title: "AI Daily | Decision models, the Qwen preview and cell-specific genomic prediction"
date: 2026-11-12T05:39:00+08:00
summary: "Gemini launches a closed-choice decision API, Qwen4-Max opens a limited preview, and AlphaGenome 2 opens a research API; plus DeepL's new voice model and progress on a vLLM Ascend fusion PR."
last_modified_at: "2026-12-22"
section: daily
label: "AI Daily"
tags: ["Models", "Agents", "Research", "Speech", "Inference systems", "Open source"]
demo: false
sources:
  - title: "Google: Gemini Decisions API"
    url: "https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/"
  - title: "Alibaba Cloud: Qwen4-Max-Preview"
    url: "https://help.aliyun.com/zh/model-studio/qwen4-max-preview"
  - title: "DeepMind: AlphaGenome 2"
    url: "https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/"
  - title: "DeepL: Aure"
    url: "https://www.prnewswire.com/news-releases/deepl-unveils-aure-its-most-lifelike-voice-ai-translation-model-yet-302935694.html"
  - title: "vLLM Ascend PR #20291"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20291"
permalink: /en/2026/11/12/ai-daily-decisions-models/
translated_on: "2026-12-22"
source_sha256: "c9cc0be275e2ed3868a869a363ff5922dd546f8d166c824c25811d09c9973b5e"
---

This edition covers 05:39 November 11 to 05:39 November 12, 2026, Beijing time. Scanning models, agents, chip systems, open source, and industry applications, we included five items with confirmed launches, access openings, or substantive updates inside that window.

## 1. Gemini Decisions API scores fixed options directly

[Google launched the Gemini Decisions API](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/), backed by `gemini-decision-1`; the announcement's `pubDate` in the [official Google RSS feed](https://blog.google/rss/) is 18:00 UTC on November 11 (02:00 Beijing time on November 12). It targets bounded decisions such as tool selection, model routing, and policy checks. Against a shared text, image, audio, video, or PDF input, you can submit up to 1,000 independent questions at once and get back candidate probabilities and confidence scores across yes/no, multiple-choice, and ordered-rating formats.

Pricing is $0.10 per million input tokens, with output tokens free. Because every question's instructions and choices count toward input tokens, costs on batched workloads hinge mainly on how verbose your prompts and options are.

Pulling "pick from known options" out of long-form generation should make agent routing noticeably cleaner. Before rolling it out, I would calibrate confidence thresholds on local tasks and keep human review in the loop for low-confidence cases. Vendor latency numbers apply to specific context lengths and test setups, so if your traffic leans toward long inputs or large question batches, benchmark against your actual load first.

## 2. Qwen4-Max opens a limited preview retiring November 25

[Alibaba Cloud's official documentation](https://help.aliyun.com/zh/model-studio/qwen4-max-preview) lays out the schedule for `qwen4-max-preview`: access opens at 10:00 Beijing time on November 11 and closes at 24:00 on November 25. The entry tracks the access-opening date inside our window, distinct from page updates or earlier mentions of the model name. It takes text, image, and video inputs and supports tool calling and web search. The preview stays frozen with no changes and goes offline when it ends. Access runs solely through Token Plan, with no pay-as-you-go billing.

What is open today is a hosted service preview without open weights, which fits controlled evaluation. Any production plan needs a fallback lined up before the November 25 shutdown. One detail worth watching during migration: in the OpenAI Chat Completions-compatible endpoint, `max_tokens` and `max_completion_tokens` are equivalent and cap the combined total for thinking and the final answer. Carrying over old limits as-is can let reasoning eat into the visible answer, so size the budget for both together.

## 3. AlphaGenome 2 predicts DNA variant effects by cell type and state

[DeepMind announced](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/) AlphaGenome 2; the original page lists both `article:published_time` and `datePublished` as 15:00 UTC on November 11 (23:00 Beijing time), with later edits. The model conditions on both a DNA sequence and a target cell type or state to predict how a variant affects the corresponding biological activity.

Access is currently limited to a research API: noncommercial research is live, commercial research is in private preview, and model weights remain closed. The product has yet to be validated or approved for clinical or diagnostic use. Conditioning on cell state helps researchers frame sharper experimental hypotheses, though causal links to disease still require follow-up experiments, and the tool is not ready for personal genetic-test diagnostics.

## 4. DeepL launches Aure to keep vocal expression in live speech translation

DeepL introduced the Aure voice AI model in a [company press release](https://www.prnewswire.com/news-releases/deepl-unveils-aure-its-most-lifelike-voice-ai-translation-model-yet-302935694.html) stamped 03:00 ET on November 11 (08:00 UTC, 16:00 Beijing time). Its focus is preserving how a speaker's expression shifts through a live conversation, beyond just keeping voice identity. The [original DeepL announcement](https://www.deepl.com/en/press-release/aure-voice-ai-model) states that Aure applies automatically to DeepL Voice for Meetings, face-to-face conversations, and the Voice API. The initial rollout covers eight languages—English, German, Spanish, French, Italian, Japanese, Portuguese, and Korean—without Chinese.

Tone and delivery certainly shape cross-language conversations, but natural-sounding audio and semantic accuracy are separate things. For high-stakes settings, keep checking transcripts and key numbers. Quality claims in the press release come from the vendor; because direct page retrieval failed, we verified this item against publicly searchable text from the official announcement and the distributed release.

## 5. vLLM Ascend PR #20291 adds test feedback while NPU CI awaits its label

[vLLM Ascend PR #20291](https://github.com/vllm-project/vllm-ascend/pull/20291) fuses metadata processing for DSA V4.1. The kernel rewrite predates this window; the recent activity is test feedback and code review. On November 11 at 01:49:23 UTC (09:49:23 Beijing time), the author posted a [new comment](https://github.com/vllm-project/vllm-ascend/pull/20291#issuecomment-6784605293) adding A2/A3 correctness and operator timing data. The PR remains open and unmerged at commit `9e75feb195a5c2e8691cb3674c9b09e31c6006ed`, with a [review approval](https://github.com/vllm-project/vllm-ascend/pull/20291#pullrequestreview-5852993099) explicitly tied to that head.

Per the public [event timeline](https://api.github.com/repos/vllm-project/vllm-ascend/issues/20291/timeline?per_page=100), two force-pushes landed after that comment, at 02:20:45 and 02:50:55 UTC. The new comment does not tie its runs to a candidate commit, so those numbers reflect code from before the pushes. By the same token, an [earlier report of an A3 regression and integer precision issue](https://github.com/vllm-project/vllm-ascend/pull/20291#issuecomment-6674437488) specifically targeted old commit `5474d7a`.

On the current head, only CPU checks have passed; the required precision/NPU CI has not started, and the [CI gate failed for a missing test-enablement label](https://github.com/vllm-project/vllm-ascend/actions/runs/42948787492/job/130294950097). Performance numbers also need separating: the author's latest timings come from eager-mode operators, whereas earlier data came from graph replay—different test boundaries, and both still at the operator level. To judge how much this fusion actually buys, I would wait for the test-enablement label to go on and look at NPU precision results alongside full-model serving throughput on the latest commit.
