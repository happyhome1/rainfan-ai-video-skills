# Timing and performance

Use for dialogue scenes, performance revisions, tightly timed actions, and short inserts. These are directing heuristics, not verified model guarantees.

## Integer total duration and rounding

提示词与生成设置中的**总时长一律使用整数秒**。用户明确指定的目标时长作为取值依据；未另指定、要求参考原片时，使用拆解记录的参考视频实测总时长。源测量、有效主体范围和生成总时长分别保存，排除头尾1—2帧的无意义变化默认只影响复刻内容，不另改参考时长；用户明确指定裁剪后范围时遵从其范围。

对非负秒数采用普通四舍五入：小数部分小于0.5舍去，达到0.5进一。十进制实现可用 `Decimal(str(D)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)` 再转整数；不要直接用Python `round()` 的银行家舍入。例：15.139→15、15.49→15、15.5→16、14.5→15。

常规取整直接执行，不重复确认；总体描述、生成设置和镜头最终结束时间必须一致。原片分析时间与内部节拍仍保留必要精度，不能把每个边界独立取整造成重叠、空隙或动作丢失。先调整软节拍、留白或稳定停留，使整条时间轴从0连续覆盖所选整秒；锁定台词和关键动作顺序保持。

取整后超出已核实的平台时长范围、或与硬性时间锚点/台词冲突时，指出具体冲突，不擅自另选时长、删句或改分段。结构化任务在写入 `task.duration_seconds` 前完成此映射；现有编译器继续严格验证整数与平台范围，不承担静默改时长和重排动作的工作。

## Deliver the timed beats

可行性检查后，将选定的镜头/连续节拍起止时间显式写进成品【镜头】，不能只设置生成总时长或写动作先后。秒段排版、台词归属和手动写入要求统一遵循 [输出合同](output-contract.md#成品秒段与换行)。局部修订时保留已确认时间锚点，并检查旧稿是否遗漏时间轴；新分配的时间标为估计。对齐硬性锚点不等于模型执行已通过，成片仍需对照验收。

## Timing before timestamps

1. Identify the requested final duration, the selected generation mode, and explicit anchors such as "the box first appears at 15 seconds." Preserve an anchor as a prompt requirement without promising frame-accurate model execution. Treat other beat boundaries as approximate unless the user locks them.
2. Estimate speech using the actual wording and requested delivery. For Chinese dialogue, count spoken characters as a rough syllable proxy; account for numbers, product names, emphasis, turn-taking, and breaths. Prefer a supplied voice sample or recorded read when available. Neither a universal characters-per-second rate nor "1.2x speed" establishes feasibility.
3. Identify the action chain. Walking while speaking may overlap; setting a box down, freeing the hands, grasping straps, and lifting the product have serial dependencies. Judge the available time against the full chain, not just the number of verbs. Allow time for the audience to see the required result.
4. For work that can overlap, budget the longer simultaneous track, plus serial transitions and pauses; do not add all speech and action times indiscriminately. Do not double-book a hand, gaze, or body orientation needed for another action.
5. Redistribute soft boundaries, remove unnecessary pauses or embellishments, and overlap compatible actions before changing user-approved dialogue or essential actions. Preserve explicitly locked wording and anchors. If they cannot plausibly coexist, state the concrete conflict and offer a minimal alternative without silently applying it.

Keep this feasibility work internal unless a tradeoff matters to the user. Mark timing as estimated unless an actual read or media measurement was performed. Do not claim that a prompt alone ensures exact duration or lip-sync.

### Example: a fixed reveal

If a product must first enter frame at 15 seconds, keep earlier framing on the speaker. Let the camera reveal it in response to the reaching hand at that anchor. Adjacent phrases may cross soft action boundaries if the user did not require word-exact synchronization. Do not shift the reveal earlier just to make the copy fit.

If setting down an open box and extracting its contents is crowded, simplify unnecessary display gestures or redistribute time after the reveal. Do not rely only on faster speech: the physical handling still takes time.

## Edited length versus generation length

Consult `parameters.md` and `model-adapters.md` for the selected LibTV model and mode. Current standard minimums differ: Wan 3.0 is 2 seconds; Seedance 2.5 is 4 seconds in the 2026-11-23 schema snapshot. Recheck the live schema for execution; another platform's limits do not transfer automatically.

For an insert shorter than the applicable minimum, propose one of:

- a minimum-length generated take with useful leading or trailing action/holds, then trim;
- a combined generation containing separate short shots, with an explicit cut and clear state at each shot's start, then split in editing.

Choose based on continuity and edit needs. Two 2- and 3-second inserts fit Wan's currently verified standard range, while Seedance's 4-second minimum needs a longer take or a combined clip where supported. Do not stretch an action unnaturally to fill time, or imply a new insert increases an already locked master duration when it merely covers existing footage. The modular compiler reports an incompatible duration instead of automatically changing it.

## Intent-led performance

Plan each emotional turn as:

`current intention → heard/seen stimulus → interpretation → response → resulting attitude`

Characters react while listening, not only when their own line starts. Choose the response that fits their relationship and immediate purpose. Do not automatically turn teasing into anger, disappointment into shame, or product explanation into a constant sales smile.

Example: she wants to leave; the first remark earns a dismissive glance; a second accusation makes her engage; explaining her choice gives her confidence; addressing peers softens her delivery. This progression is specific to that scene, not a mandatory arc for all ads.

Translate intent into one or two high-value cues per emotional beat: a change of eye contact, a restrained gesture, an emphasized word, or a sharper/softer sentence ending. Leave ordinary blinking, walking mechanics, and facial transitions natural unless repairing a demonstrated failure. Avoid adding a nod, frown, head tilt, and hand gesture to every line.

Specify voice identity and overall delivery once. Add local direction only where it changes: what the line is doing to the listener, its main emphasis, and the relevant tonal turn. Accent should affect delivery without adding unsupplied words. Do not confuse loudness with anger or fast delivery with emotional energy.

When the user approves actions and requests only dialogue or emotion changes, preserve the established blocking, camera response, and object sequence. Adjust performance within those actions instead of rebuilding the scene.
