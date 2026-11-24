# E-commerce, apparel, and lingerie prompts

## Contents

1. Commercial priorities
2. Product invariants
3. Recommended timeline
4. Copy-ready template
5. Variant strategy

## 1. Commercial priorities

Prioritize product truth over cinematic novelty:

1. recognizable product silhouette and color;
2. stable fit and material behavior;
3. one visible proof per selling point;
4. readable pacing for mobile viewing;
5. platform-safe presentation and manual review.

Do not invent performance claims, certifications, medical effects, prices, discounts, or materials. Preserve user-provided brand and product facts exactly.

## 2. Product invariants

For apparel or lingerie, lock relevant details globally:

- color and color blocking;
- cup, neckline, straps, band, side wings, clasps, seams, lace or print pattern;
- fabric thickness, stretch, sheen, drape, compression, and rebound;
- logo position and orientation;
- model face, hair, body proportions, skin tone, and styling;
- coverage and platform-appropriate framing.

Common failure constraints:

```text
禁止肩带消失或增生；禁止杯型、侧翼、蕾丝花纹、缝线和颜色漂移；
禁止身体比例、胸型、手指或服装结构变形；禁止无关文字、字幕、Logo 和水印。
```

Use only the constraints relevant to the shot.

## 3. Recommended timeline

For a 15–30 second product video:

1. Hook: a clear wearing moment or comfort signal.
2. Material: macro proof of texture, stretch, softness, breathability, or rebound.
3. Fit: natural movement such as breathing, raising arms, turning, or walking.
4. Feature proof: one structural detail shown in use.
5. Closing: confident stable pose or product hero frame.

Avoid stacking several product claims into one action. A shoulder strap shot should prove strap behavior, not simultaneously demonstrate every fabric and support claim.

## 4. Copy-ready template

```text
【目标与参数】
生成 [时长]、[比例] 的高质量生活方式产品短片，使用 Seedance 2.5 [模式]。

【素材绑定】
@图片1 锁定模特面部、发型与体型；
@图片2 锁定产品的款式、颜色、结构、纹理和 Logo 位置；
@图片3 仅参考场景与光线。

【全局设定】
[品牌气质]，真实自然肤质与面料物理质感，[时间和场景]，[主色调与布光]。
全片保持模特身份和产品结构一致。镜头稳定克制，动作自然，符合真实穿着逻辑。

[00:00–00:04] 钩子
[主体初始状态] → [单一可见动作] → [卖点结果]。镜头 [景别与运动]。

[00:04–00:10] 材质
微距展示 [面料/蕾丝/缝线]；[触摸/拉伸/回弹] 符合真实物理行为，产品结构不变。

[00:10–00:18] 穿着体验
模特 [抬臂/转身/行走/呼吸]，产品 [贴合/稳定/轻盈] 的结果清楚可见。镜头 [运动]。

[00:18–00:25] 功能证明
聚焦 [肩带/侧翼/杯型/腰头/面料]，只证明 [一个具体卖点]。

[00:25–00:30] 收尾
模特自然停下并看向镜头，形成稳定品牌画面，预留后期文案空间但不生成文字。

【声音与约束】
[环境声/旁白/BGM 策略]。
保留：人物、产品、背景、光线和镜头连续性。
禁止：[与镜头相关的结构漂移、身体变形、文字、字幕、Logo 或水印问题]。
```

## 5. Variant strategy

- First generate one stable master with minimal subjects and camera changes.
- Use local editing for color or small product changes while explicitly preserving all other regions.
- Use extension for alternate endings or longer demonstrations.
- Change only one major variable per ad variant: hook, feature proof, scene, or closing.
- Keep a version table outside the prompt: reference set, prompt version, duration, mode, result, failure, and next change.

