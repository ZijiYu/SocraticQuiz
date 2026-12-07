<h1 align="center">SocraticQuiz</h1>

<p align="center">
  <b>课件 → 课本 → 练习题 → 错题回到笔记。</b><br>
  两个给 AI agent 用的 skill，陪你从第一页课件复习到考前最后一晚。
</p>

---

## 复习流程

```mermaid
flowchart LR
    A["课件、练习题<br>复习提纲"] -->|study-textbook| B["一本课本<br>考点标红"]
    B -->|socratic-quiz| C["选择题<br>练习网页"]
    C -->|错题| D["错题总结<br>写回笔记"]
    D --> E["考前：<br>看红字 + 自测"]
```

**1. 先把资料丢进来。** 期末前手里通常有三样东西：课件 PDF、老师发的练习题、复习提纲。全部交给 Claude，说一句“帮我把这些写成课本”就行。

**2. study-textbook 写一本你看得懂的课本。** 它会把课件逐页读完，再把练习题和样题里考过的东西挑出来，然后按章节写：

- 每章开头一句话说清这一章要解决什么问题，然后讲直觉，再上公式和例题；
- 考过的结论、公式、答案全部标红，考前只看红字也能过一遍；
- 结构图、解题流程、算法决策树直接画出来，没答案的计算题它会自己算一遍；
- 最后附公式速查表和折叠起来的自测题。

如果你的笔记在 Obsidian 里，它会直接写成一篇 Obsidian 笔记，放在源笔记旁边。排版走 Obsidian 的逻辑：属性、callout、折叠目录、mermaid 图，只用原生语法，换主题、开深色模式都正常。不用 Obsidian 的话，它会写成 Claude Doc。

**3. socratic-quiz 让你边做题边查漏。** 课本写完，让 Claude 照着它出选择题。它只写一份 `quiz.json`，网页由固定的引擎生成，所以每次出题都不用重写界面。网页支持按章节练习；题目和选项每次都会打乱，答错的题自动进错题本，还可以让 AI 讲你错在哪。

**4. 错题写回笔记。** 练完一轮，说一句“把错题写回笔记”，错题总结就追加到笔记末尾。下次复习时，课本和错题都在同一个地方。

**5. 考前一晚。** 打开笔记，先只看红字和错题总结，再把自测题一题一题点开对答案。

## 怎么用

### 在 Claude 或其他 agent 里

把两个 skill 放进 agent 的 skills 目录。以 Claude Code 为例：

```bash
git clone https://github.com/ZijiYu/SocraticQuiz.git
cp -r SocraticQuiz/skills/study-textbook ~/.claude/skills/study-textbook
cp -r SocraticQuiz/skill ~/.claude/skills/socratic-quiz
```

然后直接说：

- “把这些课件和练习题写成课本，放进我的 Obsidian”
- “根据这份笔记出一套选择题”
- “把我的错题写回笔记”

在 Claude 里把练习页发布为 artifact，就能用 AI 错题讲解和错题同步；直接在本地打开 HTML 也能练，只是没有这两项。

### 只想在本地跑练习网页

```bash
cd SocraticQuiz
python3 scripts/build.py examples/mis/quiz.json
open dist/mis-laudon-ch1-5/index.html
```

构建只需要 Python 3，生成的是一个能离线打开的 HTML 文件。

## quiz.json 长什么样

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

`answer` 是正确选项的下标，从 0 开始。章节、公式、图片等其他字段见 [`schema/quiz.schema.json`](schema/quiz.schema.json)。构建前会自动校验：答案越界、题目重复、“以上都对”却没关闭选项打乱，这些都会直接报错。

## 仓库里有什么

```
skills/study-textbook/   写课本的 skill
skill/                   出题的 skill（socratic-quiz）
template/index.html      练习网页引擎，不用改
scripts/build.py         校验并生成练习网页
schema/quiz.schema.json  题库格式
examples/                示例题库：MIS 40 题，以及公式和代码示例
docs/obsidian-plugin.md  Obsidian 插件设计（还没实现）
```

## 几点说明

- 成绩和错题本存在浏览器里，换浏览器或设备不会同步。
- 目前只支持单选题；公式渲染需要联网。
- 课本和题目的质量取决于资料：课件里写错的地方，课本和题目也会跟着错。
