# 雨范AI视频复刻

统一入口，串联原片精细拆解、写实人物描述与雨范视频提示词工作台。

> 使用 `$rainfan-video-remake`，读取本次素材和要求，一次完整生成，不提供视频参考，只给完整提示词。

## 技能分工

| 技能 | 职责 |
|---|---|
| [雨范AI视频复刻](skills/rainfan-video-remake/SKILL.md) | 读取需求、按需调度、整理交接、检查最终交付 |
| [视频精细拆解](skills/video-breakdown-prompts/SKILL.md) | 核对原片镜头、连续动作、构图运镜、声音依据和时间轴 |
| [雨范标准提示词工作台](skills/jimeng-seedance-25-prompt-optimizer/SKILL.md) | 组织人物、商品、服装、场景与镜头，输出完整提示词 |
| [写实人物提示词](skills/realistic-character-prompt/SKILL.md) | 设计和修订人物的可见外貌、体态、妆发与神情 |

把 `skills/` 下四个目录一起复制到 Codex 技能目录，保留文件夹名称与相对位置。也可继续独立调用原来的两个技能。原始基线保存在 `legacy-original` 分支；`legacy-manifest.json` 的哈希描述该原始基线，不是当前新版文件。

## 工作流与约定

读取素材和要求 → 精细拆解 → 交接工作台 → 编写提示词 → 核对交付。

- 原视频用于分析和用于生成参考是不同职责；不提供视频参考时，原片与抽帧不占 Mixed 序号。
- 全片总览与精细分析分开；重要动作核对真实帧、接触、承重、遮挡和前后状态。
- 首尾仅1—2个原始帧的孤立变化默认排除出复刻内容，内部保留检查备注。
- 生成总时长为整数秒，非整数参考时长采用普通四舍五入，0.5进一。
- 每位出镜人物必须读取写实人物技能并完成框架检查，复用、改稿和压缩也适用；保留已确认身份，不以抽象审美词替代面部结构。
- 人物、商品、服装和场景职责独立；商品事实以实际商品图及确认资料为准。
- 默认 LibTV Wan 3.0，按需使用 Seedance 2.5；实际平台参数以技能约定及执行前核实为准。
- 最终输出沿用工作台的既有格式，锁定对白逐字保留。
- 借鉴 H3 的观察方法，来源与采用范围见 [方法来源](skills/video-breakdown-prompts/references/method-sources.md)。

## 本地验证

Python 3.9+ 用于工作台编译；采样工具还需本机已有 FFmpeg / FFprobe。编译器需要安装其依赖：

```bash
python -m pip install -r skills/jimeng-seedance-25-prompt-optimizer/scripts/requirements.txt
python -m unittest discover -s skills/jimeng-seedance-25-prompt-optimizer/tests -v
python -m unittest discover -s skills/video-breakdown-prompts/tests -v
```

编译示例中的媒体路径是合成占位，不代表上传或绑定。格式、抽帧和编译测试不替代实际生成质量验证。
