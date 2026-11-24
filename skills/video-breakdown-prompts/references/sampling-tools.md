# 采样工具与检查记录

## 工具与取帧职责

`scripts/sample_video.py` 是本技能自己的Python标准库脚本，依赖本机已有FFprobe/FFmpeg。它读取真实解码帧时间、选取源帧、可选生成分批拼图，并写采样manifest与检查索引。**不分析画面、不识别人脸、不听音轨、不自动检测镜头、不调用模型、不上传。**

脚本不需要安装H3技能、PySceneDetect或新的云服务。已有场景检测器可作为切点候选；没有时按总览和前后帧核对，不声称已运行检测器。

## 采样策略

| 用途 | 建议 |
|---|---|
| 全片总览 | 约1帧/秒；大于批次上限时分段，不静默减帧 |
| 精细动作分析 | 每批按约6帧/秒，建议每批8—10秒，再按场景边界调整 |
| 转身、换手、举货、遮挡等疑点 | 约12帧/秒，建议单批2—5秒 |
| 接触瞬间、快速变化、切镜边界仍不明 | 对短区间提取全部实际原帧 |
| 脸、产品、手指或小字 | 单看输出的清晰源帧，不仅看缩略图 |

以上是工作约定，不是模型质量保证。选取相近的真实源帧并去重，不补插帧；区间首尾另保留，因此数量可能比“频率×时长”略多。长视频不能只检查开头就复刻全片。

## 可执行示例

在技能目录中运行（Windows可用 `python`；其他环境使用可用的Python命令）：

```powershell
python scripts/sample_video.py "input.mp4" --out "analysis/overview" --fps 1 --sheets
python scripts/sample_video.py "input.mp4" --out "analysis/detail-00-08" --start 0 --end 8 --fps 6 --sheets
python scripts/sample_video.py "input.mp4" --out "analysis/detail-08-16" --start 8 --end 16 --fps 6 --sheets
python scripts/sample_video.py "input.mp4" --out "analysis/hand-05-07" --start 5 --end 7 --fps 12 --sheets
python scripts/sample_video.py "input.mp4" --out "analysis/cut-049-051" --start 4.9 --end 5.1 --all-frames --sheets
```

时间区间必须落在实际视频显示范围；示例时间按本次测量改。输出目录须新建，已有目录拒绝覆盖。默认每批最多96张，超过上限会报错，缩短区间后再抽；`--max-frames` 可显式修改，不能用容量上限悄悄删掉镜头或动作。

`--sheets` 每张拼图最多24格、四列、行优先，尾页空格忽略。用 `inspection-index.md` 中的序号、行列与真实时间对照查看；重要细节打开 `frames/` 下原分辨率JPEG。拼图仅供检查，不作为生成参考。

## 采样manifest与完成记录

`manifest.json` 保存源文件哈希、元数据、时间起点、视频范围、请求区间、实际帧号/PTS、各帧路径及哈希、拼图页与对应帧ID。默认 `visual_reviewed=false`、`audio_reviewed=false`，不由抽取程序自动改为完成。

另存简短检查记录：实际查看的拼图页/帧ID、覆盖区间、已核对切点、已解决疑点、仍缺的音频/帧。只登记实际看过的内容。0—8与8—16秒的采样是两个检查批次，不是要求生成两条视频。

源帧时间不是事件精确发生时刻；根据前后帧推断事件时写范围，需要时按原帧缩小范围。平均帧率仅用于元数据展示，不能代替真实PTS。

## 错误与可用性

FFprobe/FFmpeg不可用、时间无法解析、源文件损坏或帧时间不可靠时报告具体限制，换本机已可用的解码工具或可访问副本；不伪造时间。源文件与输出目录不能相同，不改写原片。

Python Store别名在受限环境里可能不可执行；先确认已有解释器及执行权限，不为分析任务修改系统Python或账户授权。本地脚本成功后仍需实际看图和核对声音，才能完成拆解。
