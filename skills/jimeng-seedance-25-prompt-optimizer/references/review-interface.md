# 文件任务与批量检查接口

从本技能目录运行 `python -X utf8 scripts/review_delivery.py jobs.json`。仅使用标准库，逐条输出 JSON 到标准输出，不联网、不调用模型、不写入项目。相对路径以 jobs.json 所在目录为准。自写批量脚本用同一模块的 `check_prompt(text, plan, order=..., draft=...)`、`check_items(plan, actual)` 和 `review_jobs(jobs, base)`，提交前发现问题先修正，汇总只读实际结果。整体退出码 0 表示目标阶段的适用项证据齐且通过，1 表示待核实，2 表示有失败或无效输入。先读每条的 goal。通过文本检查不能报成片通过。

## 换款模板

[通用换款规则](reusable-product.md) 适用于全部商品正文。`products` 用 A、B 等连续大写字母作为键。每一款主图前写产品A、产品B等，补同一款的图片不新增代号。`items` 也用这些字母。校验映射本身，不能仅比对引用总数。多产品每拍明确应出现的代号。草稿同时检查槽位标签与空槽、填入后的替换文字。

若只拿到原生稿，在本技能目录运行 `python -X utf8 scripts/product_template.py prompt.txt` 筛查。退出码 0 仅表示没命中静态规则，不代表语义已经通过。文件任务另在 `prompt.template` 记录全文换款检查，具体说明代号、主图和例外颜色实际属于什么。无商品时无需此项。旧证据需按现版重新核实。

## 一条最小示范

单条可用对象，批量用对象数组，片号唯一。下列示例只有提示词阶段，完整样例在 [测试数据](../tests/fixtures/review/jobs.json)。

```json
[{"id":"示例","goal":"prompt","plan":"plan.json","prompt":"prompt.txt"}]
```

计划源自逐镜观察和授权改编，在整合前写，切勿从交付稿倒抄。分析记录单独保留，不修改原有工作台 schema。由执行者在内部准备，用户不必填表。

```json
{"duration":3,"source":true,"media":["p1","p2"],"products":{"A":1,"B":2},
 "people":{},"beats":[{"items":["B","A"],"end":1.5},{"items":["A"],"sequence":["提起","停稳"]}]}
```

- `source` 表示是否有原片。`media` 用实际顺序列唯一素材 ID。`unused` 可列仍在接线中却不引用的闲置编号。`products` 映射商品代号到主图编号。编号从 1 起，补图、道具图和动作视频不因此变成另一件。工作台草稿可在 job 传 `draft` 路径，须和待核对原生正文同版，按正面图槽标签、位置和必填属性检查。选填槽为空与实际接入后的文本分别验证。
- `people` 列实际人物标题的字母。`kind` 取 `lead`（新设计露脸主角）、`support`、`reuse`、`reference`、`partial` 或 `voice`。`keep` 从设计中保留的原文短语数组，主角按六项各摘至少一处，其余角色保留适用的识别特征、可见范围或声音职责。参考角色给 `ref` 实际图号，`reaction` 可填应保留在镜头里的表演原文。例如 `"A":{"kind":"partial","keep":["短圆裸色甲"]}`。没有单列人物段的纯画外音在对白节拍中核对。
- `beats` 逐秒段列出 `items`，按约定空间次序，空景为 `[]`，同款两件为 `["A","A"]`。每拍选能判断次序的时刻，区分现场总件数与当前可见数。同一拍中有出画、遮挡、再入画时，另用 `extra_checks` 标明关键时点与目标，或分成更细的连续节拍，不因此多切镜。可指定 `end` 锁定秒数，`keep` 保留原句，`sequence` 保留顺序短语，`avoid` 排除旧版本字面残留。只对确实需逐字保留的条件使用字面检查。表演、创意和构图看实际语义，不做关键词打分。

## 复核与证据

1. 首次执行得到每条 `signature`、错误和待核项。复核者对照 [原片、成稿、接入与实际成片](../../rainfan-video-remake/references/quality-review.md)。从本次目标独立回读每拍商品，填到证据文件的 `items`，不能直接赋计划数组。无商品可省略。每个检查写具体定位和观察。商品的图像对应与通用性分别在 `prompt.products` 和 `prompt.template` 写依据。例子只示范一个项目，其余项仍待核实：

```json
{"signature":"从本版报告复制","items":[["B","A"],["A"]],"checks":{
 "prompt.intent":{"status":"pass","where":"第二段末","observed":"近处一件退出后，只剩远处那件被提起并停稳"}
}}
```

2. 在 job 中指定 `evidence` 文件路径再运行。`fail` 写明偏差，`pending` 待核实，`pass` 有 `where` 和 `observed` 才计入。多个项目共用相同位置和同一条观察时退回待核实，逐项写明不同依据。`extra_checks` 在计划中增加本片必查项，例如“实际侧影差异”。只有计划声明的 `optional` 项可填 `na` 并说明原因。静态检查只验证结构、预定文字与记录一致性，不能代替读稿或判断证据真假。
3. `goal=binding` 或 `film` 必须给 `version`（实际版本标识）、`order`（实际素材 ID 顺序）和有素材时逐项的 `inputs`（对应不可变节点版本或文件摘要）。从平台读回再填写。无输入的纯文本用空数组。`film` 另给实际交付文件路径 `film`、正整数 `attempts`、`method`（一次 `direct`、多次择优 `selected`、合成 `post`），仅合成时填写 `edits`，交代改了什么。摘要绑定正文、计划、素材记录、目标阶段、版本、实际成片文件等。改变后旧证据失效，重新核对。
4. `summary` 按阶段分开计数。批量报告不能把选择版本、任务提交、存在成片、成功打包直接赋为通过。历史项目保留原件，重验用新报告，不覆盖用户记录。
