# 工作台接口与替换示例

输入是模型无关 JSON：`assets` 为四类资产库，`media` 为素材目录，`selection` 为本次选择，`wearing` 为穿着关系，`task` / `shots` 为当前片段。字段合同见 [`workbench.schema.json`](../assets/workbench.schema.json)，空表单见 [`asset-templates.json`](../assets/asset-templates.json)。表单原型不是已确认输入，必须填写后才能编译。

生成新成品前先确认产品图数量及每张用途，再补齐人物/场景/服装有图或文字设计、视频与台词要求；复用已有答案。编译器接收已填写数据，不负责与用户对话。商品只提供有图模式；人物、服装、场景可以文字设计。

编写层先排除参考片首尾1—2个原始帧的孤立无意义变化，再组织有效主体动作。`task.duration_seconds` 一律整数；参考视频时长非整数时采用普通四舍五入（0.5进一，例如15.139→15、15.5→16），并使 `shots` 从0连续覆盖目标总时长。原始时长和被排除帧留在分析侧车，不增设schema字段；现有编译器保持严格校验，不静默取整或改写动作。详见 [时序与表演](timing-and-performance.md)。

## 数据分层

含出镜人物的成品在编译前先读 [写实人物提示词](../../realistic-character-prompt/SKILL.md)，按 [人物融合规则](character-integration.md) 设计或核对沿用的角色，映射到 `assets.characters` 的 `description`、`face`、`body`、`hair`、`skin`。衣着、表演、场景和摄影各归原字段。编译器不调用模型设计人物，保留现有输入 schema 和输出字段。

```json
{
  "selection": {
    "characters": {"lead": "person-a"},
    "products": {"hero": "cup-a"},
    "garments": {"look": "look-a"},
    "scenes": {"location": "studio-a"}
  },
  "wearing": {"lead": "look"}
}
```

镜头用 `{{character.lead}}`、`{{product.hero}}`、`{{garment.look}}`、`{{scene.location}}` 引用所选资产名称。脸与身材不能拆成两个身份槽。商品槽位编译为产品A、产品B等。后台 ID 和源路径不写入成品正文。

成品准备同时执行 [镜头去重与场景互动](shot-scope-and-scene-interaction.md)：按 [通用换款规则](reusable-product.md) 将商品库外观与真实模板隔离。商品从选择的第一个独立 ID 开始编号为产品A、产品B等，仅通过穿着关联补入的商品排在后面。相同 ID 沿用同一代号。商品主图可在任意实际输入位置。原库 `name`、`variant`、`attributes` 保留，只在任务副本改写商品和同源服装的可见称呼。`shots`、`presentations.description`、参考`note`与`camera_plan`仅写执行信息和已检查合理的空间锚点。编译器不自动清理旧数据中的自然语言重复，也不判断场景互动；编译前准备、编译后读回整稿，保持接口与确定性编译行为不变。

| 字段 | 合同 |
|---|---|
| 产品 `references[].role` | 每款恰好一张 `primary`；其余为 `views` 或 `detail`，按确认的用途填写，不按数组位置猜 |
| 产品 `reference_template` | `generic` 默认跨品类短段，`bra` 为已确认的文胸三段；见 [`product-reference-text.json`](../assets/product-reference-text.json) |
| 参考 `view_label` | 明确视角，例如“三视图”或“背面”；`primary` 默认正面，主图非正面时显式更名；未声明的 `views` 只称“其他视角” |
| 产品 `description` / `attributes` / 图片 `note` | 只在库内和清单保留。`locks` 不得重新写入商品颜色、款号或装饰清单 |
| 人物 `presence` | 默认 `onscreen`；`offscreen` 是不出镜的声音角色，仅需文字角色说明，不需要五官、身材和服装 |
| `media[].kind` | `image` / `video` / `audio`，省略时兼容图片；`source` 是交接路径或资源地址，不证明已经上传 |
| `other_references` | 动作、机位、调度、节奏、音色或风格素材的 `media_id`、`scope`、`note`；四类外观资产只直接绑定图片 |
| `presentations` | 指定产品槽位、`quantity`、`mode=handheld/worn/placed`，可用 `holders` 分配到出镜人物，件数之和须一致；`description` 存姿态和持物 |
| `task.production_style` / `overview_constraints` | 总述的简短拍摄说明与必要要求；详细画面、节奏、声音分别放 `visual_style`、`emotion`、`audio` |
| `task.shot_mode` | `single_take` 输出连续节拍；`multi_shot` 输出多镜头；未填时不擅自选择 |
| `task.camera_plan` | 可选全段构图与运镜总则 |
| `task.negative` | 本条必要的一两行排除项；编译器原样保留用户显式输入，不自动堆叠或截断 |

每段 `shots[]` 必填 `start`、`end`、`position`、`composition`、`action`、`camera`。从0连续覆盖总时长，不重叠或留空；多场景任务逐段指定 `scene` 槽位。一镜到底的数据段是表演节拍，不能据段数推断切镜。

对白每句必填 `speaker`（人物槽位）、`text`（原句）、`delivery`（语气与说法）；可指定 `voice_type=onscreen/offscreen/voiceover/inner`。默认出镜角色画内口型同步，仅声音角色画外现场声。不能把镜头后丈夫绑定为画内口型，也不能为他分配服装或出镜持物。

## Mixed 顺序与素材清单

所有实际接入素材共用一个序列，包括图片、视频、音频。动作视频先接入时，它是 `{{Mixed 1}}`，随后的两张商品图是 `{{Mixed 2}}`、`{{Mixed 3}}`，不重启商品编号。

- 有 `input_order`：显式列出当前接入的全部素材 ID，编译器按此编号，输出 `reference_order_status=declared`。仍是用户/调用方声明，不证明画布状态。
- 无 `input_order`：按当前选中资产、同源服装产品依赖和 `other_references` 收集素材，再依 `media` 目录顺序去重编号，输出 `planned`。这只是待接入规划，投送前需核对实际顺序。
- 显式接入但本次未引用的素材也占序号、占容量，清单中 `uses=[]`。不能过滤后继续声称编号对应当前画布；若移除无用入边，需同步更新 `input_order` 并重编。
- 实际选中/使用的素材缺少接入位置时报错；超出图片、视频、音频或总容量时也报错，不自动丢弃。

替换产品后不带入旧款图片；若原 `input_order` 仍来自旧任务，须按新接入更新，不能用旧顺序假装新素材已连接。

## 本地编译

Python 3.9+。以下命令从本工作台技能目录运行。仅写原生提示词或做 [文件复核](review-interface.md) 时无需编译器依赖。

在 Windows PowerShell 中优先复用已配置好的独立环境，只在首次使用且缺少依赖时安装。命令中的示例只输出本地演示结果。

```powershell
$envRoot = Join-Path $HOME '.rainfan\venvs\video-workbench'
$py = Join-Path $envRoot 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) {
    python -X utf8 -m venv $envRoot
}
& $py -X utf8 -c "import jsonschema"
if ($LASTEXITCODE -ne 0) {
    & $py -X utf8 -m pip install -r scripts/requirements.txt
}
& $py -X utf8 scripts/compile_prompt.py assets/examples/modular-demo.json
```

macOS 和 Linux 可使用下列命令。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
.venv/bin/python scripts/compile_prompt.py assets/examples/modular-demo.json --output /tmp/wan-bundle.json
```

换商品、人物、服装、场景：

```bash
.venv/bin/python scripts/compile_prompt.py assets/examples/modular-demo.json \
  --select product.hero=bag-b \
  --select character.lead=person-b \
  --select garment.look=look-b \
  --select scene.location=studio-b \
  --output /tmp/replaced-bundle.json
```

备用模型用 `--model seedance2.5`。`--select product.companion=bag-b` 可加另一商品槽，再在镜头中交代其位置和动作，不能只添加选择就假定展示顺序。编译器能发现遗留槽位，无法识别自然语言里旧颜色/动作与新资产的所有语义冲突，工作台应展示成品供核对。

三个可运行的**合成数据示例**：

- [`modular-demo.json`](../assets/examples/modular-demo.json)：杯具/箱包替换、人物五官身材整体替换、服装与场景有图/文字切换、同源商品服装。
- [`single-take-shopping.json`](../assets/examples/single-take-shopping.json)：脸图＋文字身材、场景图、两张产品图、白裙文字设计、镜头后丈夫、一镜到底。对白是为示例新写的，不替换用户锁定台词。
- [`motion-three-presenters.json`](../assets/examples/motion-three-presenters.json)：动作白膜视频先接入、两张产品图、三人各持一件同款样品、独立人物服装块、连续表演节拍。

图源为 `examples-only/...` 占位路径，没有附带/上传媒体，没有真实节点或账户数据。这些示例验证结构与编译行为，不是已绑定的可生成任务。

## 输出与 CLI 交接

| 输出字段 | 用途 |
|---|---|
| `prompt` | 干净原生稿，始终使用 `{{Mixed n}}`；短总体描述→产品→场景→分角色人物/服装→镜头→短负面 |
| `cli_prompt` | 传入完整 `--node-map` 后另行提供的 CLI 稿，用 `{{Node nodeKey}}`；无映射为 `null`，不改变原生稿 |
| `settings` | 目标 `model`、`modeType`、时长、比例、实际清晰度值、声音开关 |
| `reference_manifest` | 输入序号、素材 ID、来源、类型和各处职责；商品含已确认的 role / view_label |
| `reference_order_status` | `planned` 或 `declared`，均不等于核实当前画布 |
| `required_upstream_nodes` | 已映射的全部接入节点，需由执行方核对并连接 |
| `binding_status` | `unbound`、`node_keys_assigned` 或纯文任务 `not_needed` |
| `live_connections_verified` | 始终 `false`，编译器不访问画布 |
| `model_schema_verified_at` | 当前参数快照日期 |

如需通过 LibTV CLI 写入，用官方 CLI 上传或查询节点，再保存 `media_id -> nodeKey` 的 JSON 映射：

```bash
.venv/bin/python scripts/compile_prompt.py actual-job.json \
  --node-map actual-node-map.json --output /tmp/libtv-bundle.json
```

映射须覆盖全部本次输入，不接受半绑定或不同素材 ID 冒充同一节点。按同一明确画布核对节点存在性、类型和入边后，执行方才将 `settings` 和 **`cli_prompt`** 写入目标；手动在 LibTV 使用原生素材序号时用 **`prompt`** 并核对接入顺序。不能把两种引用混在同一稿，也不能仅凭有节点 key 就称已连接。

本工具只做 `text2video` / `mixed2video` 的本地编译与静态校验，支持素材类型和职责声明；不上传、鉴权、写画布或运行生成。编辑、延长、首尾帧等任务另查实时模式，见 [提示词模式](prompt-patterns.md)。文件格式/大小、真实图像职责、声音可用性、台词时长和生成质量仍需执行阶段另验。

## 限定道具与检查

用原有 assets 数据。仅当某个选中产品 ID 的图只负责道具造型时，给该产品配置明确的 `locks`，例如“仅按参考图确定初始外观。薄壳被压开，内部软泥留在桌面。”编译时显式传 `--prop product-id`，可重复指定。不能同时将该道具作为真实穿着商品，换款后要重新指定 ID。检查总述和负面段中有没有与道具形变矛盾的旧约束。普通实物不传此选项，原固定段和接口保留。

封装交付时用 `--review-plan plan.json` 对照独立计划检查最终正文、主图与素材顺序。命令示例（在工作台技能目录执行）：

```sh
python -X utf8 scripts/compile_prompt.py job.json --review-plan plan.json --output bundle.json
```

不传计划也检查正文。出现商品色名等冲突会在写文件之前报错，需核实原句和商品归属。新做批量任务还要将原生正文另存后，用 [批量检查](review-interface.md) 回读各拍件数和证据。编译器不会替调用者判断画面。

## 验证

```bash
.venv/bin/python -m unittest discover -s tests -v
```

覆盖替换边界、商品图角色与省略、Mixed 跨类型顺序、未使用输入占位、CLI 独立稿、脸图与文字身材、声音角色、样品件数、单镜头节拍、模型参数与容量、错误槽位及声音/时序冲突。静态通过不等于实际视频效果通过。
