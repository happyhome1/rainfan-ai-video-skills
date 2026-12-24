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
| Metal-cap store mannequin or back view leaks into front-only product shots | mannequin-bearing 4-view reference bound on a front-only template | Remove the 4-view slot from front-only workbench templates (keep clean front flat-lay slots only); when a template truly shows the back/side, limit total slots to 1–3 and lock product-only structure without conflicting soft-silicone mannequin specs. |
| Shoulder straps stick straight up or phantom bottom loop appears | flat-lay upward strap prior plus heavy negative ban patches | Remove stacked negative bans ("严禁解扣/严禁垂带/严禁竖立"); state clear positive geometry ("肩带与后背带自然收折藏于杯后不可见") and verify real grip/orientation from the 6-dim ledger. |
| Multi-panel prop box splits logo or opens with wrong folding mechanics | multi-grid diagram with arrows/labels used as the shared prop slot | Replace the shared prop-slot asset once with a single clean prop photo (reusable across all SKUs) or simplify the box-opening motion in the template to match what single-pass generation executes reliably. |
| Dramatic chiaroscuro collapses into flat studio lighting | mood adjectives used instead of light path | Specify explicit light direction, hard/soft quality, beam/shadow shape (e.g., diagonal slat shadow across collarbone), and dark-area ratio. |
| Repeated retries stay unstable with >1800-char prompt | patch bloat diluting attention under `extendPrompt=1` + >4 references overloaded in one template | Prune each shot to 1–2 concise positive geometric sentences (40–100 chars per shot, keeping required product/character/dialogue blocks intact and `extendPrompt=1` default), cut template slots to 1–3 clean refs (≤4 max), and adjust unreferenced-angle shots at template level so single-pass batch runs stay stable. |
| Front-only reference flips to unreferenced inner cup or loses embroidery on vertical single-cup shot | prompt mentions cup-back/backlighting or rotates horizontal flat-lay 90° into a single-cup closeup (breaking dual-cup anchor) | Rewrite closeup as front outer-cup embroidery macro (never mention cup-back/translucency without back ref); replace vertical single-cup turn with a horizontal 45° half-side dual-cup turn to preserve embroidery anchor. |
| Multi-color stack stretches like an accordion on entry then freezes static | prompting off-screen swing-in while maintaining layered colors, without continuous motion | Start the cut with the multi-color stack already centered and fully formed; assign the full beat to continuous gentle wrist swaying/bobbing so it neither morphs on entry nor freezes mid-shot. |
| Random sleeves/bracelets appear on bare-hand cuts, or text-only before/after bust contrast looks too mild | wrist continuity omitted, or text-only split-screen softens body-shape contrast | Lock bare wrists with no sleeves/jewelry globally in shot rules; for brand-agnostic clothed before/after comparisons needing stronger visual contrast, add 1 fixed cross-SKU comparison reference slot in the workbench template. |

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
