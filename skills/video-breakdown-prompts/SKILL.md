---
name: video-breakdown-prompts
description: Deeply break down videos, images, and short-form ad references, then compile the observed structure into production-ready Jimeng/Dreamina Seedance 2.5 prompts. Use for 拆解视频、分析图片、详细拆解、纯画面拆解、按模板输出、生成故事板、改成雨范产品脚本 or 分段生成 Seedance 2.5 提示词 from ads, product demonstrations, dialogue scenes, storyboard references, or local media. Do not use for unsupported claims about unseen media, generic marketing analysis without a visual breakdown, or Seedance 2.0 prompt delivery.
---

# Video Breakdown Prompts

## Core Output Style

Respond in Chinese unless the user requests English or bilingual output. Keep the user's preferred wording and formatting.

When the user says “按照我的模板”, output exactly:

```text
【风格画质】
【场景描述】
【音频要求】
【镜头描述】
【负面描述】
```

Do not add extra explanation before or after the template unless the user asks.

## Full Production Workflow

When the user wants to break down a source video and generate Seedance 2.5 prompts, use this pipeline:

1. 原片基础信息
2. 分段方案
3. 原片镜头/关键帧清单
4. 口播与字幕状态
5. 故事板图片生成信息
6. Seedance 2.5 模式与素材绑定
7. 将拆解与改编约束交给 Seedance 2.5 Skill，按其输出规范编写最终提示词

### 1. 原片基础信息

Inspect the source before writing:

- File name/path
- Duration
- Aspect ratio and resolution
- Frame rate
- Audio stream status
- Overall visual style
- Main characters/products/scenes
- Editing rhythm

Use `ffprobe` for duration, width, height, and frame rate.

### 2. 分段方案

Identify source shots and narrative beats first. Source shots, contact-sheet batches, and separate generation requests are different units. Let the Seedance 2.5 skill choose one complete generation or multiple generations based on user intent, current mode constraints, continuity, and scene complexity; do not impose a fixed split such as 8+7+6 seconds.

- Prefer natural 4–30 second standard-generation segments. Do not preserve an old 15-second ceiling unless the user or current interface requires it.
- Use shorter segments for fragile hand contact, product handling, multiple characters, dense dialogue, fast transitions, or identity-critical close-ups.
- Use ultra-long mode only when the user wants a continuous 30–180 second generation and the continuity burden is manageable.
- Preserve the original story rhythm and visual continuity.
- Do not force every segment to the maximum duration; cut at completed actions, motivated transitions, scene changes, or stable handoff states.
- Name each segment by function, such as “开场钩子”, “痛点展示”, “产品登场”, “效果对比”, “收尾种草”.

For each segment include:

```text
段落编号：
时间范围：
段落功能：
核心画面：
核心动作：
口播/字幕状态：
生成重点：
衔接方式：
```

### 3. 原片镜头/关键帧清单

For detailed source analysis, extract frames at about 6 frames per second:

```powershell
ffmpeg -hide_banner -y -i "input.mp4" -vf "fps=6,scale=216:-1,tile=6xN" -frames:v 1 "contact_fps6.jpg"
```

If the video is long, create per-segment contact sheets instead of one huge sheet.

For every meaningful shot or action change, output a table/list with:

```text
镜头：
段落：
段内编号：
时间范围：
关键帧时间点：
景别/机位：
镜头运动：
动作逻辑：
画面内容：
人物/产品状态：
画面字幕草稿：
口播状态：
复刻注意点：
```

Be precise about shot size: 全景, 中景, 中近景, 近景, 特写, 产品特写, 手部特写, 面部特写, 俯拍, 仰拍, 侧拍, 背拍, 第一人称手持.

### 4. 口播与字幕状态

Separate visible subtitles from inferred voiceover:

- If text is visible, transcribe as accurately as possible.
- If unclear, write “字幕疑似为...”.
- If audio is unclear, write “口播疑似为...” or “听不清”.
- Do not invent exact dialogue.
- If the user provides new dialogue, use the user's dialogue as final.

### 5. 故事板图片生成信息

When the user asks for storyboard images, or when the breakdown must support storyboard generation, include:

```text
【角色风格参考】
Describe each character: age range, gender, body type, temperament, hairstyle, makeup, clothing, color palette, and role relationship.

【产品设定参考】
Describe product category, color, shape, structure, material, key visual features, and how it should appear in hand/on body/in scene.

【场景与机位设置】
Describe environment, props, background layers, camera position, shot size, lens feeling, and composition.

【机位动线俯视图】
Describe top-down blocking in words: character positions, product position, camera start/end, movement path, entry/exit direction.

【故事板】
List X panels or shots. Each panel includes frame label, shot size, camera angle, action, expression, product visibility, subtitle/voiceover state, and transition.

【灯光/情绪/风格】
Describe key light, fill light, backlight, color temperature, contrast, atmosphere, realism level, and reference mood.

【情绪关键词】
List concise emotional and visual keywords.

【电影摄影笔记】
Describe lens style, camera movement, depth of field, pacing, focus changes, handheld/stabilized feel, and final frame.
```

If the user wants an image prompt for a storyboard grid, state the board ratio, number of panels, drawing style, annotation colors, and final strong image.

### 6. Seedance 2.5 模式与素材绑定

When the deliverable includes generation prompts, use `$jimeng-seedance-25-prompt-optimizer` as the prompt-compilation authority. Keep this skill responsible for evidence-based source breakdown and adaptation decisions; use the 2.5 skill for mode selection, parameter compatibility, reference binding, timing feasibility, continuity, audio, and final prompt quality.

Read the available installed 2.5 SKILL.md and its task-relevant references before compiling the final prompt. Pass it observed source beats, evidence uncertainties, supplied media, requested replacements, confirmed product claims, fixed anchors, and desired deliverable. Its prompt structure and writing rules govern the final prompt unless the user explicitly requests another format. Merely checking a five-part breakdown template against 2.5 rules is not sufficient. If the dependency is unavailable, disclose that limitation instead of claiming it was used.

Before writing prompts, determine:

```text
生成模式：标准生成 / 超长视频 / 视频延长 / 智能编辑 / 多模态参考
目标时长与比例：
素材绑定：@图片、@视频、@音频分别只控制什么
全局锁定：人物身份、产品结构、场景、光线、镜头语法、声音策略
允许改编：品牌、产品、角色、场景、对白、节奏中的哪些部分
必须保留：原片的时间锚点、动作因果、构图、转场或表演节点
```

Do not invent uploaded references. If the user has not supplied the referenced media, use a clearly marked placeholder or describe what should be uploaded.

### 7. 由 Seedance 2.5 Skill 编写最终提示词

Default to the 2.5 skill's output contract and scene-driven writing. Include complete scene, text, and audio directions when the requested outcome is a complete advertisement. Decide generated versus post-produced typography and audio from the user's goal and actual constraints; do not automatically remove them, insert blank cards, or require post-production. State any material adaptation of the source rhythm. Do not claim a prompt has been generation-tested unless actual output was inspected.

Only when the user explicitly requests the five-part template, format the compiled prompt as follows:

```text
【第X段｜段落名｜时长】

【风格画质】
...

【场景描述】
...

【音频要求】
...

【镜头描述】
0.00-...
...

【负面描述】
...
```

Use local segment time starting at `0.00` for each generated segment unless the user asks to keep original source timecodes.

For that explicit five-part request only, map the 2.5 prompt content as follows:

- `风格画质`：写全片稳定的视觉材质、真实感、色彩与布光，不堆砌空泛画质词。
- `场景描述`：写初始状态、人物和产品身份、空间关系、可见物件及本段结果。
- `音频要求`：明确对白说话人、语言、语气、环境声、音效和 BGM 状态；没有证据时不编造原片台词。
- `镜头描述`：用本段本地时间码写“状态 A → 动作/反应 → 状态 B”，只写此时发生的变化；保留固定时间锚点，其他边界按自然表演处理。
- `负面描述`：只写本段高风险失败及对应保留项，不复制通用负面词库。

For dialogue or tightly timed actions, check speech, breathing, hand use, prop handoffs, and serial actions before finalizing timestamps. Do not solve an impossible timing conflict only by requesting faster speech.

## Local Video Tooling

Use these defaults:

- Under 8 seconds: use `fps=6` for detailed frame extraction.
- 8-40 seconds: first `fps=1` for overview, then `fps=6` for detailed segment analysis.
- Over 40 seconds: create an overview sheet, then make manageable detailed contact sheets around natural action or scene boundaries. These inspection batches do not prescribe generation lengths; select generation units with the 2.5 skill after analysis.

Use individual frame grabs when a key action or subtitle is hard to read.

## Image Workflow

For images, describe:

- Overall style, lighting, color palette, mood.
- Main object/product structure/material/texture/position.
- Hand/body action if present.
- Background, props, depth of field, composition.
- A prompt-ready action description.

For “这个动作怎么描述”, answer briefly:

1. Natural action description.
2. Prompt-ready version.

## Common Detailed Breakdown Format

When the user only asks “详细拆解”, provide:

```text
【视频概览】
【基础信息】
【分段方案】
【原片镜头/关键帧清单】
【口播与字幕状态】
【镜头语言】
【动作拆解】
【声音拆解】
【可复刻关键词】
```

If the user asks for “纯画面内容拆解”, do not analyze marketing logic, conversion strategy, or selling points. Only describe real visuals, people, actions, subtitles, voiceover, sound, and camera language.

## Seedance 2.5 Prompt Generation Rules

When converting a reference into Seedance 2.5 prompts:

- Preserve the original rhythm, camera logic, composition, action order, and emotional beat.
- Replace only requested brand, product, scene, color, character, or dialogue.
- Use source-time breakdown to prevent hallucinated scenes.
- Separate observations from adaptations: do not present a newly invented selling point, dialogue, material, or product effect as something visible in the source.
- Bind each reference to one explicit responsibility and repeat the binding near distant beats when needed.
- Define persistent identity, wardrobe, product structure, spatial geography, light, and audio once; do not restate unchanged settings in every timestamp.
- Make each beat express a meaningful action, reaction, camera/sound change, or held result. A quiet reaction or stable product frame is valid; do not invent filler motion.
- Pair local edits with preserved regions, such as “only change the product color; preserve face, body, pose, garment structure, camera, background, light, subtitles, and audio.”
- For transitions, name scene A, the physical visual anchor, and scene B; “高级丝滑转场” alone is not executable.
- Treat platform maximums as capacity rather than a reliability recommendation. Prefer a stable short master before extensions or complex variants.
- Keep generated prompts direct, copy-ready, and specific to Seedance 2.5.

Before returning, verify:

- the selected 2.5 mode matches the task;
- segment duration and local timestamps agree;
- every supplied reference has one explicit role;
- dialogue and serial actions plausibly fit;
- character and product invariants survive cuts;
- no unsupported controls, fabricated media, generic negative dump, or conflict remains.

For 雨范 product rewrites, use language around:

- 雨范
- 文胸
- 内搭
- 聚拢
- 无痕
- 轻薄
- 凉感
- 透气
- 侧收
- 不空杯
- 不跑杯
- 穿搭有型

Use “文胸” if the user asks to avoid “内衣”.

## Safety and Platform-Friendly Wording

For lingerie/body-comparison prompts:

- Keep all models adult.
- Frame content as normal product display or normal穿搭展示.
- Prefer “身形线条”, “穿搭效果”, “自然聚拢”, “有型不空杯”, “轻薄贴合”.
- Avoid low俗, voyeuristic angles, undressing, clothing malfunction, and body-only close-ups.
- If platform rules reject wording, soften “透视/透明/暴露” into “轻盈透光感/清透高光/薄感”.
- Prefer “不拍换衣过程 / 转场后展示” for before-after transformations.

## Brand Rewrite Patterns

When changing competitor labels:

- OEING -> YUFAN
- 欧因 -> 雨范
- Product label examples: “YUFAN”, “AiR”, “超薄凉感文胸”, “雨范”, “凉感·聚拢·舒适”

When adapting competitor scripts:

- Keep the visual structure.
- Replace competitor names and claims with 雨范 positioning.
- Remove mismatched pain points. For small-bust聚拢 products, avoid产后下垂/大胸下垂 unless the user asks for them.

## Final Response Discipline

Do not over-explain tool usage in final answers. The user usually wants the usable breakdown, storyboard information, or prompt directly.

If the user gives a word limit, obey it closely.

If the user says “完整版”, provide the complete requested structure, not a summary.
