# LibTV 模型适配

默认 `wan3.0` → LibTV `model=wanx3.0`；备用 `seedance2.5` → `model=star-video2.5`。切换保持资产、剧情和镜头，校验目标设置；不自动花费额度重跑。其他模型版本按用户指定另查。

## 两层引用

成品原生稿使用 `{{Mixed 1}}`、`{{Mixed 2}}`……，按当前**全部接入素材**的顺序编号，包括图片、视频、音频。产品从实际序号开始，不固定占第一个位置。没有接入时仅声明待接入规划，不称已绑定。

`input_order` 记录调用方声明的完整接入顺序，未使用但仍接入的素材也占位；没有此字段时按所选资产和执行参考推导规划。资产库的未选素材不自动进入规划。见 [工作台接口](workbench-integration.md)。

官方 CLI 的引用语法是 `{{Node nodeKey}}`。`--node-map` 只生成独立 `cli_prompt`，`prompt` 仍是 Mixed 原生稿。执行方通过官方 CLI 在同一明确画布核对节点及入边，再使用 CLI 稿；不能把 Node 语法写进用户要复制的原生提示词。

源路径、`input_order` 或节点映射都不证明素材已投送；编译器的 `live_connections_verified` 始终为 `false`。任何写画布和实际生成按用户当前授权进行。

### CLI 写入后的时间轴与排版核对

编译器本身已生成秒段和真实换行；手动写入也必须沿用 [输出合同](output-contract.md#成品秒段与换行)。先把完整多行稿保存为UTF-8文本，通过 PowerShell here-string 或 `Get-Content -Raw -Encoding UTF8` 读成一个字符串，再作为单个 `--prompt` 参数交给官方 CLI；不要手工拼成一行，也不要把字面量 `\n` 当成换行。

新建/更新后，用官方 CLI 读回目标节点的 `data.params.prompt` 并解析JSON。检查解析后的字符串是否有真实换行、独立模块标题、从0连续覆盖总时长的秒段，以及正确的实际入边；核对本地稿与读回稿（仅忽略CRLF/LF差异和已确认的引用规范化）。JSON显示中的 `\n` 可能只是序列化表示，必须在解析后判断，不能凭终端JSON外观断言换行丢失。有缺失先修正并再次读回，再执行已授权的生成。

## 模型与模式

Wan 3.0 保留总体意图、参考职责、连续事件/分镜、表演、摄影与声音；素材只控制明确分配的属性。清晰度实际值 `480P/720P/1080P`。Seedance 2.5 复用同一主稿，实际值 `480p/720p/1080p/4k`。

两者用 `enableSound=on/off` 控制声音总开关。有对白或环境声时仍需开启；在镜头声音策略中指定是否需要 BGM。不要静默更改平台扩写、搜索或真人校验设置，也不用未经支持的权重语法保证一致性。

有参考时本编译器使用标准 `mixed2video`，无参考时 `text2video`。纯图片原生稿称“图文参考模式”，含视频/音频时称“全能参考模式”，以实际素材为准。编辑、延长、首尾帧或其他任务需另查实时模式，不能只换一个名称就称已支持执行。

时长、比例与混合素材容量见 [参数边界](parameters.md)。容量不足返回冲突，不删图、换款或自动换模型。`prompt.maxLength=0` 不解读为只能零字，也不承诺无限字数。

## 来源与验证范围

2026-11-23 经官方 CLI `libtv model wanx3.0`、`libtv model star-video2.5` 重新读取，快照见 [`model-profiles.json`](../assets/model-profiles.json)。真实生成前复查当下 schema；快照不是永久服务承诺。

节点语法依据 LibTV CLI Skill 的 `node-relation/mention.md`。模型写作参考：[阿里云 Wan 3.0 提示词指南](https://www.alibabacloud.com/help/en/model-studio/wan3-video-generation-prompt-guide)，页面修订 2026-10-16，核实于 2026-11-22；公开指南不替代 LibTV 平台参数。

验证仅涉及模型 schema 和本地模板编译；没有发起媒体生成，不据此声称画质、口型或商品保持率已经通过。
