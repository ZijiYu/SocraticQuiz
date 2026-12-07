<h1 align="center">SocraticQuiz</h1>

<p align="center">
  <b>把任意学科的笔记变成选择题练习网页。</b><br>
  引擎写一次，每份笔记只需要一个 <code>quiz.json</code>。
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#quizjson-格式">题库格式</a> ·
  <a href="#在-agent-里使用">Agent 用法</a> ·
  <a href="docs/obsidian-plugin.md">Obsidian 插件设计</a>
</p>

---

## 它解决什么问题

让 AI 根据笔记出一套练习题很容易，但每次都让它重新生成整个网页很浪费：几百行界面代码被反复输出，真正有价值的只有那几十道题。

SocraticQuiz 把这两件事拆开：

```mermaid
flowchart LR
    N[笔记<br>Markdown / PDF / 课件] -->|AI 只写这一个文件| J[quiz.json<br>题库]
    T[template/index.html<br>固定引擎] --> B
    J --> B[scripts/build.py<br>校验 + 注入]
    B --> H[index.html<br>自包含练习页]
    H -->|错题同步| R[错题总结<br>写回笔记]
```

| | 引擎 | 题库 |
| --- | --- | --- |
| 文件 | `template/index.html` | `quiz.json` |
| 内容 | 界面、打乱、错题本、AI 讲解、结果同步 | 题干、选项、答案、考点 |
| 谁来写 | 已经写好 | 每份笔记由 AI 写一个 |
| 多久变一次 | 很少 | 每次 |

## 功能

- **按章节练习**：每个 section 单独计分，记录最高分、上次得分和练习次数；多个 section 时可以混合练习。
- **每次都不一样**：题目顺序和选项顺序每次打乱，单题可以关闭选项打乱。
- **错题本**：答错的题自动保存，可以只练错题，也可以逐题查看和手动移出。
- **即时反馈**：选完立刻显示对错、正确答案和一句来自笔记的考点。
- **AI 错题分析**：发布为 Claude artifact 后，答题后可以让 Claude 讲解你错在哪。
- **理工科可用**：支持 `$LaTeX$` 公式、行内代码、代码块和题目配图。
- **键盘操作**：字母或数字键选择，Enter 进入下一题。
- **中英文界面**，自动适配深色和浅色主题。
- **没有依赖**：构建只需要 Python 3，产物是单个 HTML 文件。

## 快速开始

```bash
git clone https://github.com/ZijiYu/SocraticQuiz.git
cd SocraticQuiz

# 构建自带的 40 题示例（Laudon《管理信息系统》第 1–5 章）
python3 scripts/build.py examples/mis/quiz.json

# 在浏览器里打开
open dist/mis-laudon-ch1-5/index.html
```

想看公式、代码块和判断题的效果，构建另一个示例：

```bash
python3 scripts/build.py examples/demo-features/quiz.json
```

## quiz.json 格式

一个最小的题库：

```json
{
  "id": "os-ch3",
  "title": "操作系统 第 3 章",
  "uiLang": "zh",
  "explainLang": "简体中文",
  "questions": [
    {
      "id": "q01",
      "stem": "Which scheduling algorithm can cause starvation?",
      "options": ["Round robin", "Shortest job first", "First come, first served", "Lottery scheduling"],
      "answer": 1,
      "explain": "SJF 总是先运行最短的作业，长作业可能一直等不到 CPU。"
    }
  ]
}
```

<details>
<summary><b>全部字段</b></summary>

**题库**

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | 小写字母、数字、连字符。成绩和错题本按它分开保存 |
| `title` | 是 | 页面标题 |
| `description` | 否 | 标题下的说明 |
| `source` | 否 | 教材或笔记来源，AI 讲解时会用到 |
| `uiLang` | 否 | 界面语言，`zh` 或 `en`，默认 `en` |
| `explainLang` | 否 | AI 讲解使用的语言，例如 `简体中文` |
| `math` | 否 | 设为 `true` 时用 MathJax 渲染 `$...$` |
| `shuffleQuestions` | 否 | 默认 `true` |
| `shuffleOptions` | 否 | 默认 `true` |
| `sections[]` | 否 | 每项有 `id`、`title`、`subtitle`。不写则整份题库是一组 |
| `questions[]` | 是 | 见下表 |

**题目**

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | 题库内唯一。修订题库时保持不变，错题本靠它对应 |
| `section` | 有 `sections` 时必填 | 所属 section 的 `id` |
| `stem` | 是 | 题干。支持行内代码、围栏代码块和 `$LaTeX$` |
| `options` | 是 | 2–6 个选项 |
| `answer` | 是 | 正确选项的下标，从 0 开始 |
| `explain` | 建议 | 答题后显示的一句考点 |
| `shuffle` | 否 | 选项里出现"以上都对""Both A and C"时必须设为 `false` |
| `image` / `imageAlt` | 否 | 相对 `quiz.json` 的图片路径，构建时内联进页面 |

完整定义见 [`schema/quiz.schema.json`](schema/quiz.schema.json)。

</details>

构建前会自动校验。下面这些情况会直接报错，不会生成页面：

- 答案下标超出选项范围
- 题目 `id` 或题干重复
- 两个选项内容相同
- 选项按位置引用其他选项，却没有关闭打乱
- 某个 section 没有题目，或图片文件不存在

## 在 Agent 里使用

[`skill/SKILL.md`](skill/SKILL.md) 是给 AI agent 的操作说明。它是一份纯 Markdown 的流程，任何能读文件、运行 Python 的 agent 都能照着做：

1. 克隆本仓库，取得引擎（不需要读模板内容）。
2. 读笔记，按章节划分 section，决定题量和语言。
3. 只写 `quiz.json`。每道题的答案都要能对上笔记里的某一行。
4. 运行 `scripts/build.py`，修掉所有报错。
5. 发布页面；需要时读取错题，把总结追加到笔记末尾。

在 Claude 里发布为 artifact 并声明 `sample`、`db`、`user` 三个能力后，页面会多出两项功能：

| 能力 | 效果 |
| --- | --- |
| `sample` | 答题后出现"AI 错题分析"按钮 |
| `db` | 成绩和错题同步到 `results/latest`，agent 可以读取并写回笔记 |

本地直接打开 HTML 也能练习，只是没有这两项。

## 配套 skill：study-textbook

[`skills/study-textbook/SKILL.md`](skills/study-textbook/SKILL.md) 把课件、练习题和复习资料写成一本结构化的学习课本（Claude Doc）：

- 目录、知识结构图、按章讲解、公式速查表和考前自测题；
- 练习题、复习样题和 SocraticQuiz 题库里考过的知识点标红，只看红字也能复习；
- 按 Obsidian 的笔记逻辑美化：属性、语义 callout、折叠目录和自测题、`==高亮==`、mermaid 图、脚注和任务清单，只用原生语法；
- 资料来自 Obsidian 笔记库时直接写成 `<源笔记名> claude.md` 放在旁边，否则写成 Claude Doc。

先用 study-textbook 写课本，再用 SocraticQuiz 出题练习，错题写回笔记。

## Obsidian 插件（设计中）

计划让同一份 `quiz.json` 和同一个引擎也能在 Obsidian 里直接使用：在笔记上运行命令生成题库，在侧边栏里练习，用你自己的 AI 服务做讲解，错题总结自动写回当前笔记。

目前只有设计文档，还没有实现：[docs/obsidian-plugin.md](docs/obsidian-plugin.md)。

## 目录结构

```
template/index.html        引擎。不要按题库修改
scripts/build.py           校验、内联图片、生成 dist/<id>/index.html
scripts/validate.py        单独运行校验
schema/quiz.schema.json    题库的 JSON Schema
examples/mis/              40 题示例
examples/demo-features/    公式、代码块、固定选项顺序、判断题
skill/SKILL.md             agent 的操作说明
skills/study-textbook/     配套 skill：把课件写成学习课本
docs/obsidian-plugin.md    Obsidian 插件设计
```

## 数据保存在哪

成绩和错题本保存在浏览器的 localStorage 里，键为 `socraticquiz:<题库 id>`。换浏览器或换设备不会同步；作为 Claude artifact 发布时，另有一份副本同步给 agent 读取。

## 已知限制

- 只支持单选题。
- 每题最多一张图片，选项里不能放图片。
- 公式渲染需要联网加载 MathJax。
- 公式渲染和 AI 讲解只在真实浏览器里生效，目前的自动化测试没有覆盖这两项。
- 题目质量取决于笔记质量：笔记里写错的内容，题目会照着错。
