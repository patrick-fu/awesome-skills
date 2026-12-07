# Awesome Skills

[![skills.sh](https://skills.sh/b/patrick-fu/awesome-skills)](https://skills.sh/patrick-fu/awesome-skills)

**[English README](README.md)**

这是我的个人 Agent Skills 集合，覆盖编码、计划、知识沉淀、语音转写、slides 制作、多 Agent
协作和日常环境设置。

不打算把能装的 Skill 都挂满墙。这里只留我真的会反复用到的：值得占一个位置，也方便
随时翻一遍。🧰

## 🚀 安装完整集合

```bash
npx skills add patrick-fu/awesome-skills -g
```

后续更新：

```bash
npx skills update -g
```

## 🧩 单独安装某个 Skill

```bash
npx skills add patrick-fu/awesome-skills -g -s <skill-name>
```

`frontend-harness-slides`、`parallel-goal-workflows` 和 `llm-wiki-capture`
也有独立仓库，链接放在下方对应条目里。在同一个全局 scope 中从独立仓库安装，会替换
同名 Skill，不会多出第二份。

## ✨ Skills

### 🎨 Slides 与视觉交付

#### 🎞️ [`frontend-harness-slides`](./frontend-harness-slides/README.zh-CN.md)

![Frontend Harness Slides 效果展示](./frontend-harness-slides/assets/showcase.zh-CN.webp)

用前端 harness 制作 HTML slides：稳定 scene 地址、registry、固定 stage、测试、视觉检查
和经过验证的交付链路都在流程里。反复改稿仍然可控，不会悄悄改坏前面的页面。

适合既要好看、能动，又要支持线上链接、PDF、静态导出或多种形式一起交付的 slides。

> 🖥️ Live Demo：体验
> [动态 Workbench Demo](https://frontend-harness-slides-workbench.vercel.app/)。
> 各种风格展示的是能力范围；真正的价值是 harness-backed 迭代，而不是脆弱的单体
> HTML。

📦 独立仓库：[`patrick-fu/frontend-harness-slides`](https://github.com/patrick-fu/frontend-harness-slides)

#### 🖌️ [`paper-ink-style`](./paper-ink-style/SKILL.md)

![Paper Ink Style 效果展示](./paper-ink-style/assets/showcase.zh-CN.webp)

我的个人视觉风格：纸面画布、铅笔线卡片、荧光笔高亮、便签与胶带、手写批注图示。

任何页面、报告、讲解页、工作台或 deck 想用这套风格时加载它。

#### 🎬 [`motion-explainer`](./motion-explainer/SKILL.md)

![Motion Explainer 效果展示](./motion-explainer/assets/showcase.zh-CN.webp)

把概念讲解、代码变更或参考材料编排为可编辑分镜，再导出带配音、逐词同步字幕和纸笔白板
连续动画的讲解视频（`video.mp4`）。分镜、画面模板、音频与字词时间全部保留为可修改源文件。

完全自闭环、不依赖其他 Skill：内置豆包 Seed-TTS 2.0 注册配置引导（默认首推最佳效果）、
可选 Apple Silicon 本地离线 MLX 链路（`Qwen3-TTS 1.7B` + `Qwen3-ForcedAligner 0.6B`）、
免 Key 跨平台在线 `edge-tts` 以及已有录音导入。成片语言以用户显式声明为准，否则跟随对话
语言推断；正式合成与渲染前会统一与用户确认模型、版面、制作思路和最终语言。

MIT 仅覆盖本 Skill 自身代码与模板。内置 LXGW WenKai Lite 字体（SIL OFL 1.1）、可选
Qwen3 模型（Apache-2.0）与在线语音服务仍适用各自许可证与条款，详见
[`NOTICE.md`](./motion-explainer/NOTICE.md)。

#### 🖍️ [`clumsy-doodle`](./clumsy-doodle/SKILL.md)

![Clumsy Doodle 效果展示](./clumsy-doodle/assets/showcase.zh-CN.webp)

不调用生图模型，把想法、UI/设备隐喻或参考照片画成微软画图手残风、两岁幼儿蜡笔涂鸦，
或往回收一收的半拟真铅笔速写。由 Agent 提炼出声明式 JSON 规格，再通过两个正交旋钮——
`fidelity`（`toddler` / `clumsy` / `sketch`）× `medium`（`mspaint` / `pencil` /
`crayon`）加配色开关 `color`（`full` / `accent` / `mono`）——渲染为高清 PNG 或独立 HTML。

适合复刻 "Scribblification / 小孩丑画风" 照片重绘、梗图配图，或画带清晰文字与搞笑手绘
批注的手机/电脑窗口示意图。完全自闭环、零第三方依赖，仅需标准库 Python 3（PNG 模式内置
英文/数字点阵字库，需要中文文字或交互换种子时用 `--html` 导出单文件 Canvas）。

### 🧠 知识与记忆

#### 🗂️ [`llm-wiki-capture`](./llm-wiki-capture/README.zh-CN.md)

![LLM Wiki Capture 知识路由示意](./llm-wiki-capture/assets/showcase.zh-CN.webp)

把 Session 中可复用的经验和外部资料整理成持续维护的 LLM Wiki，保留原始依据、知识归属
和相互链接。通过显式请求完成 capture、ingest、现有 Wiki 审计或从零初始化。

Wiki 可以是独立 Git 仓库，也可以内嵌在共享 Context 仓库中。内容规范由 Wiki 自己维护，
提交和同步沿用所在仓库的协议。

📦 独立仓库：[`patrick-fu/llm-wiki-capture`](https://github.com/patrick-fu/llm-wiki-capture)

#### 🗞️ [`x-twitter-reader`](./x-twitter-reader/SKILL.md)

![X Twitter Reader 忠实抓取对比](./x-twitter-reader/assets/showcase.zh-CN.webp)

在总结、翻译、引用或归档之前，先忠实抓取 X/Twitter 帖子、回复串、长文 Article、
元数据、链接和媒体。抽取阶段不改写原文，下游加工等内容到手后再做。

适合页面要求登录、只露出预览，或者无法可靠提供完整内容的情况。

依赖 `uv` 和 Python 3.10+。固定版本的 `twitter-cli` 可能在授权后复用本地 X 会话；Jina
fallback 只会显式启用。

#### 🧭 [`work-context`](./work-context/SKILL.md)

![Work Context 单入口跨仓路由](./work-context/assets/showcase.zh-CN.webp)

把一个仓库设为所有任务的起点，让多个项目、Agent 和 Harness 共用同一个入口。
所有会话可以从同一个 Project 进入，也可以在任意仓库通过本地规则找到共享 Context。
跨多个仓库的任务仍在同一处维护目标、当前决定、来源与恢复点；Context 还可以包含
LLM Wiki，存放跨任务复用的知识。

Skill 负责初始化和调整环境，名称、路径由用户选择，并把路由与日常规则写进全局和
Context 层的 `AGENTS.md`。此后日常工作沿用本地规则，直到配置变化才需要再次调用。
它可以独立使用，也可由 `git-task-workspace` 配置代码现场和产物存放位置；通过显式
调用 `llm-wiki-capture` 初始化或维护 Wiki。

### ✍️ 沟通与写作

#### 🔎 [`explain`](./explain/SKILL.md)

重新解释当前话题、讲解代码或设计、用图说明关系、恢复指定任务的上下文，或撰写
PR/MR、issue 回复和 QA 交接。遵循用户要求的语言，保留关键事实、限定与不确定性。

理解与续接、交付写作、图示三个分支按需加载。普通实现与例行收尾沿用原有流程。
可以显式调用 `$explain`，模型也可以在请求匹配时选择它。

#### 🧹 [`deslop`](./deslop/README.zh-CN.md)

![Deslop 编辑部红笔去油腻对照](./deslop/assets/showcase.zh-CN.webp)

改写或审查中文、英文和中英混排文本，去掉模板化 AI 味，同时保留事实、意图、立场、
语域和作者声音。

适合已经写出来、但读起来太像模板或过度加工的文本；不该成为所有写作任务的通用触发器。

#### 🧼 [`clean-technical-writing`](./clean-technical-writing/SKILL.md)

![Clean Technical Writing 三条技术写作规范](./clean-technical-writing/assets/showcase.zh-CN.webp)

让研究报告、复盘总结、讲解用 HTML、公开技术文章和 prompt description 保持中性、
直接且单层表达，适用于中文、英文及混排内容。

只陈述以系统与机制为主语的客观事实，不出现具体人名或针对性指派；直接写出已知
边界，去掉防御性兜底句式与黑话；主标题和标签能独立表达时，不附加解释性副标题
或次级说明。

### 🤖 Agent 编排

#### 🧩 [`parallel-goal-workflows`](./parallel-goal-workflows/README.zh-CN.md)

![Parallel Goal Workflows 协作结构](./parallel-goal-workflows/assets/showcase.zh-CN.webp)

每个顶层目标交给一个 Goal Owner，再配一份干净的任务本地 brief。Owner 负责执行、按需
派出聚焦 helper、review、repair、验证和最终报告，不让主会话被所有子任务淹没。

适合代码审计、复杂调研、修复循环，或任何需要独立检查的任务。

📦 独立仓库：[`patrick-fu/parallel-goal-workflows`](https://github.com/patrick-fu/parallel-goal-workflows)

#### 🎯 [`long-task-control`](./long-task-control/SKILL.md)

![Long Task Control 对抗式纠偏回路](./long-task-control/assets/showcase.zh-CN.webp)

对长任务跑一个对抗式控制回路：每到一个阶段边界，由 Design Challenger 和 Drift
Watchdog 检查 ROI、方案膨胀，以及与原始意图的漂移。它保留已经验证的工作，剪掉不再
服务于目标的动作，只在出现新的验收证据时才继续推进。

适合任务真的开始跑偏时，而不是仅仅因为它很长。

#### 🧭 [`attention-frontier`](./attention-frontier/SKILL.md)

![Attention Frontier 个人跟进工作台预览](./attention-frontier/assets/showcase.zh-CN.webp)

跨项目、跨 Agent 会话维护个人跟进工作台。核实真正待你决策、验收或协调的事项，
按业务优先级排列，同时保留完整的未结队列。说明每项的主线、背景和未结支线，
推荐下一步动作，并提供一句可直接发给原会话的简短提示词。

适合减少手动查进度和恢复上下文的负担。默认持续更新 HTML 工作台，通知只简述有意义
的变化。Skill 提供判断指导，具体平台和呈现工具由 Agent 适配，附可选 Codex App 指引。

在专门维护工作台的会话中显式调用 `$attention-frontier`，后续按该会话约定的任务定时续跑。

### 🎛️ 会话与线程

#### ⏰ [`codex-async-followup`](./codex-async-followup/SKILL.md)

![Codex Async Follow-up 定时唤醒对比](./codex-async-followup/assets/showcase.zh-CN.webp)

减少主 agent 在等待异步任务时的空轮询。派出 subagent、启动后台编译、测试或外部任务后，
Codex 有时会反复查询状态：任务还没跑完，也没有新信息，却持续消耗工具调用和推理 token。
这个 skill 让主 agent 约好时间再回来，避免把等待变成一连串无效检查。

机制很简单：设一次定时唤醒，结束当前 turn；到时沿用原会话上下文继续工作。
唤醒 prompt 只需一个 `continue`。任务还需要时间，就再约一次；不再需要续跑时，清理自动化。
无需另写 checkpoint 文档或维护额外记录。

目的是减少无效轮询和 token 消耗，同时让主 agent 记得回来把事情做完。
支持 model invocation，由模型按场景自动调用；专用于 Codex App 的定时唤醒能力。
本地续跑需要电脑和应用保持运行。

#### 🎛️ [`thread-controller`](./thread-controller/SKILL.md)

![Thread Controller 跨宿主主控薄控制面](./thread-controller/assets/showcase.zh-CN.webp)

把一个顶层 thread 或会话设为跨宿主主控（适配 T3 Code、Codex App 及独立 CLI
harness），作为统一用户入口与薄控制面。主控在控制索引或外部任务账本中维护目标、
权限、owner、依赖、等待和回报节奏，支持跨环境与跨模型路由、交付证据验收、
`settle` 收口及接力 handoff；研究、实现和测试仍由 worker 承担。

#### 🏷️ [`thread-naming`](./thread-naming/SKILL.md)

![Thread Naming 侧边栏状态对照](./thread-naming/assets/showcase.zh-CN.webp)

跨 Agent 宿主维护用户可见顶层线程与会话的生命周期标题，让当前动作、next gate、等待、
checkpoint、handoff 和最终完成一眼可见。固定控制信号结合灵活的动作与领域 emoji，避免
把单轮回复结束误标为任务完成。

### 🧑‍💻 外部编码代理

![外部编码代理统一执行协议](./assets/coding-agents-showcase.zh-CN.webp)

这五个 coding-agent 指南共用一套流程：保留选定的 CLI wrapper、发现当前模型和推理
控制、监控语义输出、尊重 permission 与 sandbox，并由宿主验证 diff 和测试。每个 Skill
只在对应 CLI 被明确选为执行器时触发。

#### 🟣 [`claude-code-coding-agent`](./claude-code-coding-agent/SKILL.md)

把 Claude Code CLI 作为明确选择的外部编码执行器来运行。它会保留给定的 wrapper，从
当前 CLI 发现可用选项，并通过 verbose streaming JSON 监控耗时任务。

#### 🟢 [`codex-coding-agent`](./codex-coding-agent/SKILL.md)

把 Codex CLI 作为明确选择的外部编码执行器来运行。它使用 `codex exec --json`，review
时显式选择 read-only sandbox，已批准的实现则使用 workspace-write sandbox。

#### 🔵 [`cursor-coding-agent`](./cursor-coding-agent/SKILL.md)

把 Cursor CLI 作为明确选择的外部编码执行器来运行。由于通用的 `agent` launcher 可能
指向其他产品，流程会先验证身份，再决定是否信任它。

#### ⚡ [`grok-coding-agent`](./grok-coding-agent/SKILL.md)

把 Grok Build CLI 作为明确选择的外部编码执行器来运行。它把 approval policy 和 sandbox
访问视为两项独立控制，并显式选择合适的 read-only 或 workspace sandbox。

#### 🛰️ [`antigravity-coding-agent`](./antigravity-coding-agent/SKILL.md)

把 Google Antigravity CLI（`agy`）作为明确选择的外部编码执行器来运行。它保留给定的
wrapper，从当前 CLI 发现可用选项，并通过语义流式 JSON 监控耗时任务；账号 OAuth 与
API key 两种认证模式都支持。

### 🧭 思考与规划

#### 💡 [`brainstorm`](./brainstorm/SKILL.md)

把想法或开放问题展开成一张覆盖不同维度的可能性地图，再决定往哪里深入。

适合方案空间还没有收窄、先看广面比过早下结论更有价值的阶段。

#### 🗺️ [`explore-and-plan`](./explore-and-plan/SKILL.md)

把基本确定的方向变成可执行计划：暴露阻塞决策、梳理受影响面、按依赖排序步骤，并把
验证绑定到每个结果上。

适合方向已经足够明确，执行者不该再重新猜一遍意图的时候。

#### 🎓 [`faster-learning-coach`](./faster-learning-coach/SKILL.md)

![Faster Learning Coach 主动学习闭环](./faster-learning-coach/assets/showcase.zh-CN.webp)

用练习、teach-back 和复习组成短而主动的学习循环，而不是默认给一篇长解释。每轮会
根据学习目标、当前证据和可用时间调整。

适合真正目标是理解和留存，而不只是拿到答案的场景。

#### 🚀 [`be-ambitious`](./be-ambitious/SKILL.md)

![Be Ambitious 效果展示](./be-ambitious/assets/showcase.zh-CN.webp)

保留任务或计划的原始目标，按专家标准重新设计，争取数量级提升或大幅简化。
删减前先测试必须保留的行为契约。遇到真实上限，就用可复现的证据确认能做到哪一步，并在此止步。

仅在明确调用 `be-ambitious` 或说 “be ambitious” 时使用。直接给出具体的重设计方案、
改动和验收方法。

灵感来自 [Lauren Tan（@poteto）](https://x.com/poteto/status/2126754224843473374)、
[Dan McAteer（DannyMac180/skills）](https://github.com/DannyMac180/skills) 和 Felix Rieseberg。

### 🛠️ 工程工作流

#### 🧪 [`tdd`](./tdd/SKILL.md)

围绕真实需求编写和维护测试，覆盖日常开发、bug 回归和红绿重构。根据改动选择合适的
测试层级，结合项目现有工具验证关键行为。

适合新增功能、修复问题或整理测试集，让测试成为持续迭代时可信赖的反馈。

#### 🔦 [`debugging`](./debugging/SKILL.md)

从症状追到根因，定位难查的 bug 和性能回归。结合问题复现、定向观测、运行记录分析
和偶发失败调查，并用原始场景验证修复结果。

适合静态检查卡住、多次修复失败，或需要解释运行时证据的任务。

#### 🛠️ [`build-verifier`](./build-verifier/SKILL.md)

![Build Verifier 可复用验收技能封装](./build-verifier/assets/showcase.zh-CN.webp)

把项目的构建入口、功能路径和验收方法整理成可复用的 `verify-<app>` skill，让新接手的
Agent 能直接运行检查、保留结果，并随着项目变化更新验证流程。

适合需要反复验收的产品项目，把每次摸索出的操作经验留在代码旁，方便后续开发、回归和交接。

#### 🔄 [`review-and-improve`](./review-and-improve/SKILL.md)

![Review and Improve 三棱镜复盘](./review-and-improve/assets/showcase.zh-CN.webp)

从 Agent 会话、代码变更和实际执行结果中复盘工作方式，通过判断、工具和反例三个独立视角，
找出值得改进的流程、检查和指令。

适合在复杂任务收尾或同类问题反复出现时显式调用，把一次任务的经验转化为后续可复用的工具和规则。

#### 🔬 [`reverse-engineer`](./reverse-engineer/SKILL.md)

![Reverse Engineer 三层递进逆向](./reverse-engineer/assets/showcase.zh-CN.webp)

三层递进的逆向工作流：原生 Unix 工具做快速侦察，REA CLI 获取结构化
Evidence，Ghidra 生成函数级伪代码。零 MCP，零硬编码子命令，零版本锁死。

适用于没有源码的场景。

#### 📝 [`generate-commit-message`](./generate-commit-message/SKILL.md)

草拟精简的英文 commit message：sentence-case 标题、不加 conventional prefix，重要改动
可以用可选 bullet 补充。

适合改动已经完成，但能直接复制使用的 commit message 还没写出来的时候。

#### 🗂️ [`git-task-workspace`](./git-task-workspace/SKILL.md)

![Git Task Workspace 目录拓扑](./git-task-workspace/assets/showcase.zh-CN.webp)

配置一个共享源码池，以及每个任务自己的 Workspace。先为当前需要的仓库检出 worktree，
任务推进后再动态加仓。任务目录同时存放下载包、截图、录屏、调研材料和端到端测试证据，
跨会话保留，直到任务收尾时处理。

Skill 负责初始化和调整布局，把创建、扩展、恢复、保护材料和清理的日常规则写进全局、
source 与 workspace 层的 `AGENTS.md`。名称和路径沿用用户的选择。持久上下文可以保存在
既有 issue、笔记或 `work-context` 环境中；Workspace 产物保存在本机，通常不纳入 Git。

### 🏠 个人环境

#### 🔄 [`home-config-sync`](./home-config-sync/SKILL.md)

![Home Config Sync 裸仓安全护栏](./home-config-sync/assets/showcase.zh-CN.webp)

维护个人 `~/.dotfiles` bare-repository 工作流：首次设置、新机器部署、安全 pull/merge 和
push。它的 work tree 是整个 home 目录，所以安全边界本身就是功能的一部分。

适合希望把 dotfiles 纳入版本管理，又不想让便利脚本随便对待整个家目录的场景。

#### 🗂️ [`local-file-organizer`](./local-file-organizer/SKILL.md)

![Local File Organizer 可回滚账本重组](./local-file-organizer/assets/showcase.zh-CN.webp)

逐文件盘点混乱目录，按真实用途重分类，并在移动、重命名或去重前建立可回滚账本。

适合需要安全、可解释地重组目录，而不是盲目“清理一下”的场景。

### 🎧 音频与媒体

#### 🎙️ [`audio-transcription`](./audio-transcription/SKILL.md)

![Audio Transcription 离线双模型转写](./audio-transcription/assets/showcase.zh-CN.webp)

转写本地音频和视频文件，默认同时使用两个相互独立的本地模型：Qwen3-ASR 负责语音识别，
MOSS 负责带说话人区分的转写。默认流程完全离线，两个模型的结果分开保留以便交叉核对，
不会上传你的媒体。

仅支持 macOS Apple Silicon (arm64)。首次使用会下载固定版本的模型到应用管理的 runtime；
之后转写过程不访问网络。可选豆包（火山引擎）云端转写只有在用户明确要求在线或上传后才执行，
并且会上传一份转换后的媒体副本。

适合你明确要求 Agent 转写或提取本地音视频逐字稿时使用。Agent 报告 `SETUP_REQUIRED` 后，
需要你主动批准一次性本地 runtime 安装。

MIT 只覆盖本 Skill 自身代码。第三方模型和豆包 API 仍适用各自的许可证与条款，详见
[`NOTICE.md`](./audio-transcription/NOTICE.md)。

## 📄 License

采用 MIT License，详见 [`LICENSE`](./LICENSE)。若子目录中存在独立 `LICENSE` 或第三方
notice，对其覆盖文件以该说明为准。
