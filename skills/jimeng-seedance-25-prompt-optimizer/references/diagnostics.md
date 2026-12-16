# Diagnostic playbook

## Contents

1. Identity and anatomy
2. Motion and camera
3. Editing and reference failures
4. Long-video continuity
5. Text and audio contamination
6. Repair sequence

## 1. Identity and anatomy

| Symptom | Likely cause | Prompt repair |
|---|---|---|
| Different people look like twins | crowded reference, vague faces, no separate bindings | Assign one identity reference per character; add 3–4 distinct facial traits; require distinct faces and no face swapping. |
| Face drifts after a cut | identity described only once; excessive camera/style changes | Repeat the character reference at the affected beat; lock face, hair, age, and body proportions globally. |
| Hands or limbs deform | too many simultaneous actions, occlusion, fast motion | Reduce subjects and action complexity; stage one contact at a time; use a clearer angle; describe start and end pose. |
| Clothing or product structure changes | style language overwhelms geometry | Lock applicable appearance through its asset/reference block; keep shot wording focused on necessary grip, contact and motion, without repeating a style/color list. |
| Replacement leaves old colors, SKU or wardrobe in shots | appearance copied into timeline text or display names | Apply [shot scope and scene interaction](shot-scope-and-scene-interaction.md); use neutral names, remove redundant static details and verify grip/support compatibility after the swap. |
| Scene swap breaks action or makes props float | required support, storage or path treated as background decoration | Identify the functional anchor; verify existence, access, capacity/support, occlusion and state handoff before rewriting the affected beat. |

For modular jobs, first inspect `asset-contract.md` and the compiled reference manifest. A character swap must replace face and body together; a garment swap must not inherit its reference model's face. A product swap replaces its complete per-SKU image set, not one fixed image number. Check that unused catalog products were excluded and that selected multi-view pictures still belong to the correct item. A face-only photo is not evidence for body proportions.

## 2. Motion and camera

| Symptom | Likely cause | Prompt repair |
|---|---|---|
| Floating or rubbery motion | unclear contact, conflicting instructions, overloaded or over-scripted movement | Inspect the first failure; clarify the necessary contact or weight shift, and remove competing micro-actions rather than prescribing every joint. |
| Stiff or emotionally flat performance | expression checklist without intention; reaction delayed until speaking; identical delivery throughout | Establish intention, stimulus, and response; allow listening reactions and select a few meaningful vocal or physical cues. See `timing-and-performance.md`. |
| Jitter or camera drift | conflicting moves or too many camera commands | Choose one dominant move per beat; state stable horizon and focus target; remove redundant lens jargon. |
| Transition feels abrupt | transition name without visual bridge | Define scene A, the anchor that covers/matches/moves, and scene B; give the transition enough duration. |
| Action happens at wrong time | no timestamp or overloaded segment | Isolate the event in a dedicated time range and describe the prior and resulting states. |

## 3. Editing and reference failures

| Symptom | Likely cause | Prompt repair |
|---|---|---|
| Whole frame changes during local edit | no preserved-region instruction | Name the marked target and list identity, action, background, light, camera, and unedited objects to preserve. |
| Reference is ignored | unclear role or competing references | Give each reference one responsibility; reduce reference count; repeat the binding near the relevant beat. |
| White model appears in final style | control scope not stated | Say white model controls only camera, blocking, timing, and trajectory; explicitly request final materials and environment. |
| Removal leaves artifacts | fill behavior unspecified | State how background, texture, lighting, and occluded geometry should continue after removal. |

In LibTV, inspect the actual model key, all connected media types/order, node keys and live upstream connections. A planned `{{Mixed 1}}`, declared `input_order`, or populated `node-map` does not establish delivery. Native `prompt` uses Mixed numbering; the separate `cli_prompt` uses Node keys. Follow `model-adapters.md` and recompile after swaps, including offsets from still-connected unused materials.

## 4. Long-video continuity

| Symptom | Likely cause | Prompt repair |
|---|---|---|
| Story resets at every segment | each beat written as an independent scene | Carry forward positions, props, wardrobe, damage, time, and destination; write state A → action → state B. |
| Ending is missing or rushed | timeline fills all time with setup/action | Budget enough time to perceive the requested result, possibly under the final dialogue; redistribute soft beats without imposing a fixed closing percentage or moving locked anchors. |
| Too many random cuts | every timestamp requests a new angle | Group related action into longer beats; use a dominant camera grammar; name only motivated transitions. |
| Long output degrades | maximum duration, subjects, and references used together | Create a shorter stable master; reduce subjects/references; extend in controlled passes or simplify camera changes. |

## 5. Text and audio contamination

| Symptom | Likely cause | Prompt repair |
|---|---|---|
| Random subtitles or text | text-bearing references or no negative instruction | Exclude unrequested subtitles, captions, extra logos, watermarks and UI; preserve required product branding and user-requested visible text. Avoid unrelated signs/screens. |
| Unwanted BGM | audio policy omitted | State no BGM and list audio to retain: dialogue, ambience, and SFX. Repeat globally for long videos. |
| Dialogue assigned to wrong person | unnamed speaker or crowded scene | Name the speaker, location in frame, time range, voice, emotion, and exact line. |
| Lip-sync feels wrong | dialogue too long for the shot, delivery mismatch, or incorrect speaker assignment | Check wording, breathing, timing, and speaker binding. Redistribute soft beats or simplify actions first; change locked dialogue or duration only with user authorization. See `timing-and-performance.md`. |

## 6. Repair sequence

When diagnosing, change the smallest number of variables:

1. Identify the first timestamp where the output diverges.
2. Classify the failure: identity, geometry, motion, camera, timing, reference, edit scope, audio, or text.
3. Remove contradictory or decorative instructions near that point.
4. Add one positive lock and one relevant negative constraint.
5. Shorten or isolate the failing beat.
6. Reduce reference count or subject count if ambiguity remains.
7. Generate a short proof before restoring full duration or complexity.

Return a diagnosis with evidence from the user's prompt/output description, then provide a repaired copy-ready prompt. Do not claim certainty when no output artifact was supplied.
