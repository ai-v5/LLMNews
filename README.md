# LLMNews

把公开、非敏感的每日 AI 新闻、每周 AI 专题和论文与开源项目解读，整理成可追溯的阅读体验。站点使用 GitHub Pages 和 Jekyll 构建；搜索和栏目筛选在浏览器中运行，不需要服务端或数据库。

站点：[中文](https://ai-v5.github.io/LLMNews/) · [English edition](https://ai-v5.github.io/LLMNews/en/) · [English RSS](https://ai-v5.github.io/LLMNews/en/feed.xml)

[AI V5 项目导航](https://ai-v5.github.io/)收录本项目及其他公开项目。

编辑与公开边界见 [AGENTS.md](AGENTS.md)，可直接交给 Dot 的任务说明见 [DOT_INSTRUCTIONS.md](DOT_INSTRUCTIONS.md)。

## 添加一篇内容

1. 在 GitHub 打开 `docs/_posts/`，选择 **Add file → Create new file**。也可以在本地编辑后提交。
2. 文件名使用 `YYYY-MM-DD-英文短标题.md`，例如 `2026-11-03-open-model-update.md`。日期和文件名共同决定文章链接；发布后尽量保持不变。
3. 复制下面的模板，填写元数据和 Markdown 正文。来源使用可公开访问的原始页面；没有来源的内容不要伪装成事实报道。
4. 检查内容、链接、图片及其使用权限，确认全部适合公开，再将变更合入 `main`。GitHub Pages 会构建并发布，完成时间取决于构建队列。

```markdown
---
title: "文章标题"
date: 2026-11-03T09:00:00+08:00
summary: "一两句话说明发生了什么，以及为什么值得关注。"
section: daily
label: "AI 动态"
tags: [模型, 开源]
demo: false
sources:
  - title: "原始资料标题"
    url: "https://example.com/original-source"
---

## 发生了什么

用自己的话说明已经核实的事实，并链接公开来源。

## 我们的分析

说明推断、依据和适用边界；无法核实的信息标记为未知。
```

`section` 决定所属栏目：`daily` 为「每日AI新闻」，`weekly` 为「每周 AI 大专题」，`explainer` 为「解读专题」（如论文、开源项目、公开文章、发布会和视频解读）。每日新闻可将多条消息整理在一篇日报中；每个周专题或解读单独写成一篇文章，同一周可以发布多篇专题，数量按内容价值决定。`label` 可填写具体主题；`tags` 可按主题填写。`sources` 可以省略，填写时请使用公开的 HTTPS 链接。图片如有必要，放在 `docs/assets/` 下，使用 `![图片描述]({{ '/assets/文件名.png' | relative_url }})` 引用，以兼容项目站点的子路径；确认版权和公开范围。

日期用于展示和排序，不是定时发布开关。内容合入公开仓库后即已公开，未来日期的文章也可能在构建时直接出现在站点中；需要定时发布时，应另行设计并验证发布流程。

发布后可在仓库的 **Actions** 查看 Pages 构建状态；成功后访问文章和首页，检查链接、筛选及内容。Git 历史和公开 Pages 都是公开的，内部材料、个人敏感数据以及任何凭证都不应进入仓库。

`last_modified_at` 是可选字段。已知实际发布日期时，可填入该日期。此后正文、相关链接或结构化数据有实质变更时更新该字段。请使用带引号的 `"YYYY-MM-DD"`，站点地图会将其作为 `lastmod` 输出。

## 中英文配对发布

中文稿仍按上面的模板写入 `docs/_posts/`。每篇英文全文放在 `docs/_en_posts/` 下的同名文件。保留原稿的 `date`、`section`、`demo` 和来源 URL，翻译标题、摘要、标签、来源说明、正文、表格和图注。含中文标注的图表及下载表格放在 `docs/assets/en/` 的对应相对位置。英文正文链接到其他本站文章时，使用该文章的英文地址。

英文稿还需填写以下字段。日期为英文版实际发布或实质修订日期。原文指纹取当前中文 Markdown 文件的 SHA-256，统一以 LF 换行编码。中文稿修订后，先核对对应译文，再更新指纹。

```yaml
permalink: /en/YYYY/MM/DD/slug/
translated_on: "YYYY-MM-DD"
source_sha256: "<reviewed Chinese source hash>"
```

安装 Python 和 `PyYAML` 后运行以下命令。第一条输出指定文章的指纹，第二条核对全站配对、日期、栏目和来源。CI 还会用 GitHub Pages 构建器实际生成站点，检查文章访问路径、语言切换、canonical、RSS、站点地图与内部链接。

```text
python tools/check_editions.py --source-hash YYYY-MM-DD-slug.md
python tools/check_editions.py
```

中文订阅保留在 `/LLMNews/feed.xml`，英文订阅位于 `/LLMNews/en/feed.xml`。两种语言的首页和订阅都按原稿日期排列。英文文章页另外标出英文版日期。

## 编辑版本：v2 默认，v1 供对照

每次发布先完成事实核验和中英文原稿（v1），再读取公开的 [LLMPrompt · 文章改写](https://github.com/ai-v5/LLMPrompt/blob/main/prompt.md)，按 core 与 zh/en 对应要求独立生成两份 v2。只改写表达，不增加事实或修改数字、日期、单位、表格、图片、代码、链接、引证和结论强弱；精简与保真冲突时保真优先。须复核语义，机械检查通过并不证明事实完整。

每篇文章在同一 PR 提交四份 Markdown：

- 默认 v2 中文与英文分别置于 `docs/_posts/`、`docs/_en_posts/`，沿用原日期、栏目、标题、摘要、公开来源和既有 canonical 链接，填写 `editorial_version: v2`。
- 将原始中英文 v1 正文及原元数据保留于 `docs/versions/zh/`、`docs/versions/en/` 同名文件，增加 `layout: post`、`lang: zh-CN`（英文 `en`）、`version_of`（同语言默认文章路径）、`permalink`（默认路径后追加 `v1/`）、`alternate`（另一语言 v1 路径）。English v1 的 `source_sha256` 对应中文 v1 文件。
- 中文默认路径登记进 `docs/_data/article_versions.yml`；英文 v2 的 `source_sha256` 对应中文 v2。
- 首页、栏目、RSS、站点地图和已有文章地址只展示 v2；导航上的 v1 链接打开保留原稿，语言切换保持版本；v1 canonical 指回 v2，并标记 noindex，避免重复索引。

提交前运行 `python tools/check_editions.py`，校验四份内容、结构保护项、配对与版本登记；CI 实际构建并核对语言和版本导航、索引、文章地址等。发布后检查默认 v2 和 v1、两种语言及站点入口。

## 托管与交互边界

GitHub Pages 提供静态文件托管：Jekyll 在发布时把 Markdown 生成 HTML，读者访问时不运行服务端代码。首页的搜索和筛选由浏览器对已发布文章执行；RSS 提供订阅。新增文章要提交并等待重新发布，不能通过网页直接写入服务器。

如果以后需要用户登录、评论、实时采集或多人在线编辑，需要另接经评估的服务，或将站点迁移至支持后端的平台；浏览器代码中不能放入私有 API 密钥。站点本身不自动抓取内容，外部任务发布的文章仍通过 Git 提交触发更新。
