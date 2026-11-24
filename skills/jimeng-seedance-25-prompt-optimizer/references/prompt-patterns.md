# Prompt patterns

## Contents

1. Base generation
2. Character design
3. Thirty-second video
4. Ultra-long video
5. Video extension
6. Smart or advanced editing
7. Transitions
8. Storyboard grids
9. White-model reference
10. Audio

## 1. Base generation

```text
Complete prompt = reference description + one-sentence concept + detailed events + global closing constraints
```

- Reference description: reference number and sole intended function.
- Concept: subject + location + event + genre/style + distinctive camera behavior.
- Events: causal story beats containing only the action, performance, camera, or sound changes needed at that point; the available categories are not mandatory per-beat fields.
- Closing constraints: repeat only the invariants that must persist through the whole video.

## 2. Character design

```text
Character = age/ethnicity
          + skin tone and texture
          + 3–4 facial identifiers
          + gaze and underlying emotion
          + hair color/style/state
          + clothing cut/material/condition
          + body frame/posture/temperament
```

Use observable features. “Beautiful, cinematic, realistic” cannot replace face geometry, skin texture, hair behavior, fabric, posture, and gaze.

For multiple people, define each character separately and assign a reference. State that their faces remain distinct and never swap.

## 3. Thirty-second video

Use three layers:

```text
Summary title
+ Multimodal reference layer
+ Global setting and anti-drift rules
+ Timestamped script
```

Global setting:

```text
environment/material reality + visual style + camera grammar
+ character/product design + performance core + relevant prohibitions
```

Timestamp pattern:

```text
[00:00–00:06] Setup
Visible action and resulting state.
Camera and transition behavior.
Emotional/narrative purpose.
Audio.
```

Four to six beats can be a useful starting point for a 30-second video, not a quota. Choose beats around meaningful turns and fragile action chains. Leave enough time to read the ending, which may overlap the final dialogue rather than requiring a separate freeze or pose. Use `timing-and-performance.md` for dialogue and tightly timed actions.

## 4. Ultra-long video

```text
global parameters + reference map + one-sentence story
+ 6–10 second timeline beats + global closing constraints
```

Open with target duration and aspect ratio. Repeat reference bindings near distant timeline segments when necessary. Track persistent story state such as carried props, wardrobe, injuries, weather, time of day, and destination.

Use sound or visual anchors to connect beats: a voice recording, vehicle noise, a recurring object, a light source, a door, a screen, or matched motion.

## 5. Video extension

Always state direction, duration, continuity, and new action:

```text
参考 @视频1，向后延长 5 秒。延续原视频的人物、动作方向、机位、镜头速度、光线与环境声。动作自然衔接，禁止生硬切镜，禁止物体凭空出现。新增内容：……
```

For a deliberate transition:

```text
参考 @视频1，向后延长 10 秒。在原动作完成后，使用[转场类型]：
画面 A 为……；[视觉锚点]完全遮挡/匹配/带动画面；
画面 B 自然显现为……。景别由……变为……，保持时长和镜头呼吸感协调。
```

## 6. Smart or advanced editing

Use this structure:

```text
Edit target: exact person/object/marked region and applicable time range.
Requested change: one observable change.
Preserve: identity, all unedited wardrobe/product parts, action, composition, camera, background, lighting, subtitles, and audio as applicable.
Consistency: the edited property stays stable for the requested range or whole video.
```

Split unrelated edits into separate passes. For removal, specify what should plausibly fill the vacated area.

## 7. Transitions

```text
Transition = named transition + base continuity constraints + A-to-anchor-to-B logic
```

| Type | Best use | Required anchor |
|---|---|---|
| Natural cut | General narrative | completed action, gaze, or clean pause |
| Fade | time passage or emotional close | light/opacity change |
| White/black flash | beat hit or impact | flash tied to an event or sound |
| Wipe | clear location shift | directional edge |
| Occlusion/mask | spatial jump | object fully covers frame |
| Match cut | montage | shared shape, color, or outline |
| Whip/action | action, travel, outfit change | same direction and momentum |
| Dynamic relay | cross-location character action | action exits A and enters B |
| Push in/pull out | nested worlds or scale shift | eye, keyhole, screen, or small detail |
| Ink wash | historical, poetic, memory | spreading ink that reveals B |

Never write only “use a smooth/high-end transition.” Name A, the physical visual anchor, and B.

## 8. Storyboard grids

1. State whether each panel is a complete shot, a character view, or a scene reference.
2. Bind character, prop, and environment references separately.
3. Fill causal gaps between panels.
4. Describe each shot's composition, shot size, camera movement, action, and duration.
5. Lock character appearance, geography, lighting, and timeline continuity.

Prefer simple line drawings or stick-figure boards when the goal is blocking rather than final art direction.

## 9. White-model reference

State what the white model controls:

```text
@视频1 only controls camera path, blocking, positions, timing, and motion trajectory.
Do not reproduce the gray/white preview appearance.
Render final characters, environment, materials, lighting, VFX, and audio according to the following art direction: …
```

If creative variation is desired, say which motion or camera constraints are hard locks and which may be reinterpreted.

## 10. Audio

- Give dialogue to a named character; set language and overall delivery once. Use approximate timing except for explicit user anchors, and add local performance direction only at meaningful emotional changes.
- Bind a reference voice explicitly; do not assume an audio clip controls story timing unless stated.
- Say `无字幕、无 BGM，仅保留对白与环境声` when clean production audio is required.
- For BGM removal edits, explicitly retain speech, picture, and existing subtitles if they must remain.
- Check the actual spoken wording, breathing, and concurrent actions against the available window using `timing-and-performance.md`. Do not silently shorten locked dialogue or claim that a speed multiplier guarantees fit.
