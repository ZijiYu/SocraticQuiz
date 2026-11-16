# SocraticQuiz

把任意学科的笔记变成选择题练习网页。网页引擎是固定的，每份笔记只需要写一个 `quiz.json`。

## 为什么这样设计

生成一个完整网页要输出几百行 HTML/JS，每换一份笔记就重写一遍很浪费。SocraticQuiz 把两部分拆开：

| 部分 | 文件 | 谁来写 | 多久变一次 |
| --- | --- | --- | --- |
| 引擎：界面、打乱、错题本、AI 讲解、结果同步 | `template/index.html` | 写一次 | 很少 |
| 题库：题目、选项、答案、考点 | `quiz.json` | 每份笔记写一个 | 每次 |

`scripts/build.py` 把题库注入模板，产出一个自包含的 `index.html`。

## 目录

```
template/index.html      引擎，不要按题库修改
scripts/validate.py      检查 quiz.json
scripts/build.py         校验 + 内联图片 + 生成 dist/<id>/index.html
schema/quiz.schema.json  quiz.json 的 JSON Schema
examples/mis/            40 题示例（Laudon MIS 第 1–5 章）
examples/demo-features/  公式、代码块、固定选项顺序、判断题的示例
skill/SKILL.md           给 Claude 用的 skill 说明
```

## 用法

```
python3 scripts/build.py examples/mis/quiz.json
open dist/mis-laudon-ch1-5/index.html
```

只需要 Python 3，没有第三方依赖。

## quiz.json

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | 小写字母、数字、连字符。错题本按它分开保存 |
| `title` | 是 | 页面标题 |
| `description` | 否 | 标题下的说明 |
| `source` | 否 | 教材或笔记来源，AI 讲解时会用到 |
| `uiLang` | 否 | 界面语言，`zh` 或 `en`，默认 `en` |
| `explainLang` | 否 | AI 讲解用的语言，例如 `简体中文` |
| `math` | 否 | `true` 时用 MathJax 渲染 `$...$` |
| `shuffleQuestions` / `shuffleOptions` | 否 | 默认都打乱，设为 `false` 关闭 |
| `sections[]` | 否 | `id`、`title`、`subtitle`。不写则整份题库是一组 |
| `questions[]` | 是 | 见下 |

每道题：

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | 题库内唯一，修订题库时保持不变 |
| `section` | 有 sections 时必填 | 所属 section 的 `id` |
| `stem` | 是 | 题干。支持 `` `行内代码` ``、围栏代码块、`$LaTeX$` |
| `options` | 是 | 2–6 个选项 |
| `answer` | 是 | 正确选项的下标，从 0 开始 |
| `explain` | 建议 | 答题后显示的一句考点 |
| `shuffle` | 否 | 选项里有"以上都对""Both A and C"时必须设为 `false` |
| `image` / `imageAlt` | 否 | 相对 `quiz.json` 的图片路径，构建时内联 |

## 发布成 Claude artifact

发布 `dist/<id>/index.html` 后声明 `sample`、`db`、`user` 三个能力：

- `sample`：答题后出现"AI 错题分析"按钮。
- `db`：错题和成绩同步到 `results/latest`，Claude 可以读取并把错题总结写回笔记。

本地直接打开也能用，只是没有 AI 讲解和同步。公式需要联网加载 MathJax。

## 数据保存在哪

成绩和错题本保存在浏览器的 localStorage 里（键为 `socraticquiz:<id>`），换浏览器或设备不会同步。

## 已知限制

- 只支持单选题。
- 每题最多一张图片，选项里不能放图片。
- 公式渲染（MathJax）和 AI 讲解只在浏览器里生效，自动化测试没有覆盖这两项。
