# Obsidian 插件设计

> 状态：设计稿，尚未实现。本文描述目标、架构和分阶段计划，供实现前讨论。

## 1. 目标

让 SocraticQuiz 有两个入口，共用同一份题库格式和同一个练习引擎：

| 入口 | 谁来出题 | 在哪练习 | AI 从哪来 |
| --- | --- | --- | --- |
| **Agent 客户端**（已有） | Claude 等 agent 按 `skill/SKILL.md` 操作 | 发布出来的网页 | 宿主提供（Claude artifact 的 `sample`） |
| **Obsidian 插件**（本文） | 插件直接调用 AI 接口 | Obsidian 侧边栏或标签页 | 用户自己配置的服务和密钥 |

两个入口必须可以互换：agent 生成的 `quiz.json` 放进 vault 就能在插件里打开；插件生成的 `quiz.json` 也能用 `scripts/build.py` 构建成网页。

不做的事：

- 不做题库市场、账号或云同步。
- 不做间隔重复算法。错题本之外的复习调度交给现有的间隔重复插件。
- 第一版不支持多选题和填空题。

## 2. 用户流程

```mermaid
flowchart TD
    A[打开一篇笔记] --> B[命令：从当前笔记生成题库]
    B --> C[按二级标题切分<br>逐节调用 AI 出题]
    C --> D[校验并保存<br>笔记名.quiz.json]
    D --> E[命令：打开练习]
    E --> F[侧边栏练习<br>答题、看考点、AI 讲解]
    F --> G[命令：把错题总结写回笔记]
    G --> A
```

命令面板里的四条命令：

1. **从当前笔记生成题库**：生成或更新与笔记同名的 `.quiz.json`。
2. **打开练习**：对当前笔记的题库，或从列表里选一个题库。
3. **练错题**：直接进入错题练习。
4. **把错题总结写回笔记**：在笔记末尾追加或更新"错题总结"一节。

## 3. 架构

核心改动是把现在的单文件引擎拆成"引擎"和"宿主适配层"。引擎只负责界面和练习逻辑，所有和环境有关的事交给宿主。

```mermaid
flowchart TB
    subgraph shared[共享]
        S[quiz.schema.json]
        V[校验规则]
        E[engine.js<br>mount 到任意 DOM 节点]
    end
    subgraph web[网页宿主]
        W1[localStorage]
        W2[claude.use sample]
        W3[claude.use db]
    end
    subgraph obs[Obsidian 宿主]
        O1[插件数据文件]
        O2[用户配置的 AI 服务]
        O3[Vault API 写回笔记]
    end
    E --- web
    E --- obs
```

### 3.1 宿主接口

引擎通过一个对象拿到它需要的全部环境能力：

```ts
interface QuizHost {
  // 成绩和错题本
  loadState(quizId: string): Promise<QuizState | null>;
  saveState(quizId: string, state: QuizState): Promise<void>;

  // AI 讲解。返回 null 表示这个环境没有 AI，引擎隐藏按钮
  explain: null | ((prompt: string, onText: (text: string) => void, signal: AbortSignal) => Promise<string>);

  // 富文本渲染。网页用内置的简易渲染 + MathJax；Obsidian 用 MarkdownRenderer
  renderRich(el: HTMLElement, text: string): void;

  // 错题变化时通知宿主（网页：同步到 db；Obsidian：可选的自动写回）
  onResults?(summary: ResultsSummary): void;
}

function mount(root: HTMLElement, quiz: Quiz, host: QuizHost): { destroy(): void };
```

网页版的 `template/index.html` 变成"引擎 + 网页宿主"的打包产物，对外行为不变。

### 3.2 插件模块

| 模块 | 职责 |
| --- | --- |
| `main.ts` | 注册命令、视图和设置页 |
| `QuizView` | 一个 `ItemView`，在里面调用 `mount()` |
| `generator.ts` | 切分笔记、调用 AI、合并并校验题库 |
| `providers/` | 各 AI 服务的适配：Anthropic、OpenAI 兼容接口、本地 Ollama |
| `validate.ts` | `scripts/validate.py` 的 TypeScript 移植，规则保持一致 |
| `writeback.ts` | 生成错题总结并写回笔记 |
| `settings.ts` | 服务、模型、密钥、题量、语言等设置 |

## 4. 出题

### 4.1 控制成本

一次把整篇长笔记丢给模型既贵又容易漏。插件按下面的方式出题：

- **按节切分**：以二级标题为界，每节一次请求，对应题库里的一个 section。
- **结构化输出**：要求模型按 `quiz.schema.json` 返回 JSON，不接受自由文本。
- **只重做变化的部分**：对每节正文计算哈希，保存在题库的 `sections[].sourceHash` 里。再次生成时，哈希没变的节直接跳过。
- **题目 id 稳定**：重做某一节时，题干相同的题沿用原 id，错题本不会丢。

### 4.2 质量规则

出题提示词沿用 `skill/SKILL.md` 里的规则：每题答案能对上笔记里的某一行并写进 `explain`；干扰项来自同一份笔记里的相邻概念；优先出情景应用题；笔记标注为"未核实"的内容跳过。

校验不通过的题目不写入题库，并在通知里列出被丢弃的数量和原因。

## 5. AI 服务

设置页里选择一种：

| 服务 | 需要填写 | 说明 |
| --- | --- | --- |
| Anthropic | API key、模型名 | 直接调用 Messages API |
| OpenAI 兼容接口 | Base URL、API key、模型名 | 覆盖 OpenAI、各类中转服务和自建网关 |
| Ollama | 本机地址、模型名 | 完全离线，不需要密钥 |

实现要点：

- 请求用 Obsidian 的 `requestUrl` 发出，绕开浏览器的跨域限制。它不支持流式返回，所以讲解是一次性显示的；之后可以对允许跨域的服务改用 `fetch` 做流式。
- **密钥安全**：密钥保存在插件的 `data.json` 里，是明文。如果 vault 通过 iCloud、Git 或其他同步服务同步，密钥会跟着走。设置页要明确写出这一点，并提供"从环境变量读取"的选项（仅桌面端）。
- 出题和讲解可以分别指定模型：出题用强一些的，讲解用快一些的。

## 6. 练习界面

- 在右侧边栏或新标签页里打开，沿用网页版的界面和交互。
- 颜色改用 Obsidian 的主题变量，跟随用户的主题。
- 公式、代码和内部链接交给 Obsidian 的 `MarkdownRenderer`，所以笔记里能渲染的内容，题目里也能渲染，不需要 MathJax。
- 每道题的考点旁加一个"跳到笔记"的链接，定位到题目来源的那一节。这需要出题时在题目里记录来源标题（新增可选字段 `sourceHeading`）。

### 苏格拉底模式

项目叫 SocraticQuiz，但现在的引擎是"选完立刻公布答案"。计划新增一个设置项：

| 模式 | 答错后 |
| --- | --- |
| 立即公布（现在的行为） | 显示正确答案和考点 |
| 苏格拉底 | 只划掉错项并给一条提示，再选一次；答对后才显示考点。AI 讲解在答对前只给引导，不透露答案 |

这个模式放在引擎里，网页版同样可用。它需要题库新增可选字段 `hint`。

## 7. 错题写回

- 在笔记末尾维护一节"错题总结"，内容包括：总览表、逐题的题干与选项、错因、考点、区分方法，以及这些错题的共性。
- 用注释标记包住这一节，插件只改标记之间的内容，不碰笔记其他部分：

  ```
  %% socraticquiz:start %%
  ## 错题总结
  ...
  %% socraticquiz:end %%
  ```

- 写入用 `vault.process()`，在写入瞬间读取最新内容，避免覆盖用户刚做的修改。
- "错因"和"共性"需要调用 AI；没有配置 AI 时只写总览表和考点。

## 8. 数据存放

| 数据 | 位置 | 理由 |
| --- | --- | --- |
| 题库 | 与笔记同目录的 `<笔记名>.quiz.json`，可在设置里改成统一文件夹 | 可见、可版本管理、agent 能直接读写 |
| 成绩和错题本 | 插件的 `data.json`，按题库 `id` 分开 | 不污染 vault 的文件列表 |
| 设置和密钥 | 插件的 `data.json` | Obsidian 的标准做法 |

和 agent 入口的衔接：agent 把 `quiz.json` 写进 vault 后，插件可以直接打开；插件里的错题也可以导出成 `results.json`，供 agent 读取后写总结。

## 9. 仓库布局的变化

```
engine/                  引擎源码（拆出宿主接口后）
  src/engine.ts
  src/host-web.ts
template/index.html      由 engine/ 打包生成，不再手写
obsidian-plugin/
  manifest.json
  src/main.ts ...
scripts/                 不变
schema/                  不变，新增 hint、sourceHeading、sourceHash 三个可选字段
```

## 10. 分阶段计划

| 阶段 | 内容 | 完成标志 |
| --- | --- | --- |
| M0 | 把引擎拆成 `mount(root, quiz, host)`，网页版改为由它打包生成 | 两个示例构建出的页面和现在行为一致 |
| M1 | 插件只读版：打开 vault 里已有的 `quiz.json` 练习，成绩和错题本可用 | 用 agent 生成的 MIS 题库能在 Obsidian 里完整练一遍 |
| M2 | 接入 AI：设置页、讲解、从笔记生成题库 | 对一篇新笔记，不离开 Obsidian 就能生成并练习 |
| M3 | 错题写回、增量重新生成、苏格拉底模式 | 修改笔记的一节后只重做那一节，错题本不丢 |

## 11. 风险和待定问题

- **移动端**：`requestUrl` 在移动端可用，但环境变量读取密钥不可用。第一版是否声明只支持桌面端？
- **打包方式**：引擎拆分后需要一个打包步骤（esbuild）。这会给仓库引入 Node 依赖，而现在只需要 Python。
- **题库放哪**：和笔记放一起直观，但会让文件列表变长。默认值需要试用后再定。
- **结构化输出的差异**：不同服务对 JSON Schema 输出的支持程度不同，Ollama 上的小模型可能经常校验失败。需要一个"重试并附上错误信息"的回路，并设上限。
- **讲解的可信度**：AI 讲解可能和笔记不一致。界面上要把"来自笔记的考点"和"AI 生成的讲解"明确区分开。
