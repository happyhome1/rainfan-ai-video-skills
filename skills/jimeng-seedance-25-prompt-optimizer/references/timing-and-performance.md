# Timing and performance

Use for dialogue scenes, performance revisions, tightly timed actions, and short inserts. These are directing heuristics, not verified model guarantees.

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

Consult `parameters.md` for the selected mode and respect applicable user-provided interface constraints. Its numeric limits are dated, not a claim about every current interface.

For an insert shorter than the applicable minimum, propose one of:

- a minimum-length generated take with useful leading or trailing action/holds, then trim;
- a combined generation containing separate short shots, with an explicit cut and clear state at each shot's start, then split in editing.

Choose based on continuity and edit needs. For example, two 2- and 3-second inserts can be generated as a 5-second two-shot clip where supported. Do not label either as an independently generatable 2- or 3-second request if the minimum is 4 seconds. Do not stretch a short action unnaturally just to fill time, or imply a new insert increases an already locked master duration when it merely covers existing footage.

## Intent-led performance

Plan each emotional turn as:

`current intention → heard/seen stimulus → interpretation → response → resulting attitude`

Characters react while listening, not only when their own line starts. Choose the response that fits their relationship and immediate purpose. Do not automatically turn teasing into anger, disappointment into shame, or product explanation into a constant sales smile.

Example: she wants to leave; the first remark earns a dismissive glance; a second accusation makes her engage; explaining her choice gives her confidence; addressing peers softens her delivery. This progression is specific to that scene, not a mandatory arc for all ads.

Translate intent into one or two high-value cues per emotional beat: a change of eye contact, a restrained gesture, an emphasized word, or a sharper/softer sentence ending. Leave ordinary blinking, walking mechanics, and facial transitions natural unless repairing a demonstrated failure. Avoid adding a nod, frown, head tilt, and hand gesture to every line.

Specify voice identity and overall delivery once. Add local direction only where it changes: what the line is doing to the listener, its main emphasis, and the relevant tonal turn. Accent should affect delivery without adding unsupplied words. Do not confuse loudness with anger or fast delivery with emotional energy.

When the user approves actions and requests only dialogue or emotion changes, preserve the established blocking, camera response, and object sequence. Adjust performance within those actions instead of rebuilding the scene.
