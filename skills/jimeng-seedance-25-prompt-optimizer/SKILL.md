---
name: jimeng-seedance-25-prompt-optimizer
description: Create, rewrite, compress, translate, and diagnose prompts for Jimeng/Dreamina Seedance 2.5 video generation. Use when a user asks for 即梦、Dreamina or Seedance 2.5 prompts, time-coded video scripts, 4–30 second videos, 30–180 second long videos, video extension, smart/advanced video editing, multimodal references, character consistency, voice reference, storyboard grids, transitions, green screen, white-model/previz rendering, or fixes for unstable, deformed, off-prompt, subtitle/BGM-contaminated outputs.
---

# Jimeng Seedance 2.5 Prompt Optimizer

Turn a creative brief, rough prompt, reference set, or failed generation into a prompt that Seedance 2.5 can execute with clear identities, timing, continuity, physical actions, audio, and constraints.

## Required workflow

1. Classify the request: create, optimize, compress, translate, extend, edit, diagnose, or adapt.
2. Select the generation mode from the routing table.
3. Extract explicit facts and separate them from safe assumptions. Do not invent unavailable reference media.
4. Assign one clear responsibility to every referenced image, video, or audio clip.
5. Lock global invariants before writing the timeline.
6. Check timing feasibility and performance intent, then write only the meaningful changes in each beat.
7. Add only failure constraints relevant to the scene.
8. Run the quality gate before returning the result.

Ask a question only when a missing choice materially changes the prompt, such as incompatible target durations or an absent reference the user explicitly requires. Otherwise state concise assumptions and proceed.

## Mode routing

| User intent | Mode | Read |
|---|---|---|
| New 4–30 second video | Standard generation | `references/prompt-patterns.md` |
| One-shot 30–180 second story | Ultra-long video | `references/prompt-patterns.md` and `references/parameters.md` |
| Continue an existing video | Video extension | `references/prompt-patterns.md` |
| Change or remove a local element | Smart/advanced/video editing | `references/prompt-patterns.md` |
| Use images, video, audio, voices, multiple people, storyboard grids, green screen, or white-model reference | Multimodal generation | `references/parameters.md` and `references/prompt-patterns.md` |
| Repair blur, jitter, deformation, identity drift, weak edits, bad transitions, random text, or unwanted BGM | Diagnosis | `references/diagnostics.md` |
| E-commerce, apparel, lingerie, product demonstration, or ad variants | Commercial product video | `references/ecommerce-apparel.md` plus the relevant mode reference |

Read only the referenced files needed for the selected route. Treat numeric limits in `references/parameters.md` as the source revision dated 2026-08-09. If the user asks for the latest limits or exact UI availability, verify current official product information before making a definitive claim.

For dialogue, emotional performance, tightly timed actions, or short inserts, also read `references/timing-and-performance.md`. For generation duration or minimum-length decisions, read `references/parameters.md`, including for short standard clips.

## Build the prompt

Use this order unless the selected mode requires a narrower edit command:

```text
【目标与参数】
【素材绑定】
【全局设定】
【时间轴 / 故事线】
【声音设计】
【连续性与禁止项】
```

### Target and parameters

State duration, aspect ratio, resolution, generation mode, and intended result when known. Do not invent unsupported controls, weights, seed syntax, camera hardware, or resolution options.

### Reference binding

Bind references by upload order and function:

```text
@图片1：人物面部、发型与体型
@图片2：服装或产品结构、颜色与纹理
@视频1：动作节奏与镜头轨迹
@音频1：旁白音色
```

Do not let one reference silently control unrelated properties. Repeat a reference near the segment where it matters when the timeline is long.

### Global invariants

Specify only observable, persistent properties:

- environment, time of day, visual style, lighting, and physical material behavior;
- character identity, face, hair, body proportions, wardrobe, and signature details;
- product geometry, color, texture, logo placement, and structural details;
- camera grammar and intended emotional progression;
- audio policy: dialogue, ambience, sound effects, voice, BGM, or silence.

### Timeline

Write long or tightly controlled videos with timestamps. Define persistent settings once; each beat should describe its meaningful action or performance change. The following fields are a planning aid, not mandatory output slots:

```text
[start–end] Stage name
Visible action: subject state → action → resulting state.
Camera: shot size, angle, movement, focus, and transition anchor.
Environment/physics: contact, inertia, cloth, fluid, particles, or light response.
Emotion or narrative purpose: what this beat communicates.
Audio: dialogue, ambience, SFX, BGM state.
```

Maintain causal continuity. Do not reset positions, props, wardrobe, lighting, or damage state at each timestamp unless the story explicitly changes them.

Omit unchanged lighting, wardrobe, audio policy, lens details, and decorative micro-actions from individual beats. Expand contact, occlusion, handoffs, and object handling only where the causal sequence is fragile. A quiet reaction or held result can be a complete beat; do not invent movement merely to fill a template.

Distinguish user-required time anchors from approximate beat boundaries. Estimate speech and action duration before fitting the timeline; a faster-speech instruction is not a timing check. Distinguish the edited insert length from the platform's generation length. See `references/timing-and-performance.md` for the decision procedure.

For emotional dialogue, establish what the character wants, what triggers a change, and how they respond. Select a small number of expressive cues per emotional beat rather than prescribing a separate facial and bodily gesture for every sentence.

### Constraints

Pair each negative instruction with the intended preserved result where possible:

```text
仅把裤子改为黑色；保留人物面部、发型、上衣、动作、构图、背景、光线和镜头运动不变。
```

Avoid dumping generic negatives. Prioritize constraints that prevent likely failures in the current scene.

## Output contract

Unless the user requests another format, return:

1. `可直接使用的提示词` — one clean copy-ready prompt.
2. `建议设置` — mode, duration, aspect ratio, resolution, and reference order when relevant.
3. `优化说明` — at most five concise bullets explaining material changes; omit for users who asked for prompt only.
4. `风险提示` — only concrete risks such as too many subjects, excessive duration, conflicting references, or IP/likeness concerns.

If optimizing an existing prompt, preserve the user's story, brand facts, product claims, dialogue, and desired style unless they explicitly authorize creative changes. Do not silently replace their concept with a different one.

If information is missing, use bracketed placeholders only for genuinely user-specific facts, such as `[产品颜色]` or `[旁白文案]`. Prefer reasonable defaults for camera and pacing.

## Quality gate

Before returning, verify:

- Every reference has a unique, explicit role.
- Duration and timestamps agree; fixed anchors are preserved and approximate boundaries allow natural phrasing. Generation duration and intended edit length are checked separately against the selected mode.
- Each beat has a meaningful action, reaction, or held result; unchanged settings and obligatory filler gestures are omitted.
- Character, wardrobe, product, space, light, and audio continuity are explicit where needed.
- Camera instructions are physically compatible and not over-specified.
- Speech, breathing, handoffs, and serial actions plausibly fit the allotted time; overlap is used only where physically possible. Estimates are not presented as measured or guaranteed timing.
- Emotional changes follow character intent and a stimulus, with selective vocal or physical cues rather than a checklist of expressions.
- Transition A, visual anchor, and resulting B are all named.
- Editing prompts identify both the changed region and preserved regions.
- No unsupported parameter, fabricated reference, or conflicting instruction remains.
- No named copyrighted style or living-person likeness is introduced unless supplied and appropriate; prefer descriptive visual traits.

## Core principles

- Direct the scene; do not merely decorate it with adjectives.
- Describe observable motion and physical consequences.
- Lock identities and product structure before adding cinematic flourish.
- Use the fewest references that reliably control the result.
- Treat maximum platform limits as capacity, not a stability recommendation.
- For difficult scenes, produce a stable short master first, then extend or edit variants.
