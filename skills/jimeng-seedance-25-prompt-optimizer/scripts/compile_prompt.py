#!/usr/bin/env python3
"""Compile modular assets into a Mixed-reference prompt; never upload or generate."""
import argparse
import copy
import json
import math
import re
import sys
from pathlib import Path
from runpy import run_path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = run_path(str(ROOT / "scripts/product_template.py"))
GROUPS = {"character": "characters", "product": "products",
          "garment": "garments", "scene": "scenes"}
LABELS = {"characters": "人物", "products": "产品", "garments": "服装", "scenes": "场景"}
FIELDS = {"face": "五官", "body": "身材", "hair": "发型", "skin": "肤质",
          "shape": "形态", "color": "颜色", "material": "材质表现", "structure": "结构",
          "surface": "表面", "branding": "标识", "scale": "尺度", "identity": "身份",
          "detail": "细节", "cut": "款式", "fit": "穿着", "layout": "布局",
          "appearance": "外观", "lighting": "光线", "style": "风格",
          "motion": "动作", "camera": "机位与运镜", "timing": "节奏", "blocking": "调度", "voice": "音色"}
SCOPES = {"characters": {"identity", "face", "body", "hair", "skin"},
          "products": {"shape", "color", "material", "structure", "surface", "branding", "scale", "detail"},
          "garments": {"cut", "color", "material", "detail", "fit"},
          "scenes": {"layout", "appearance", "lighting", "style"}}
TOKEN = re.compile(r"{{\s*(character|product|garment|scene)\.([A-Za-z][A-Za-z0-9_-]*)\s*}}")


def read_json(path):
    def reject_constant(value):
        raise ValueError("JSON 不接受非有限数值：" + value)
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=reject_constant)


def unique(items, label):
    result = {}
    for item in items:
        if item["id"] in result:
            raise ValueError(f"{label} ID 重复：{item['id']}")
        result[item["id"]] = item
    return result


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)


def compile_bundle(data, target="wan3.0", overrides=(), node_map=None, *, prop_ids=(), review_plan=None):
    """Pure compilation. node_map assigns keys but does not verify live connections."""
    data = copy.deepcopy(data)
    schema = read_json(ROOT / "assets/workbench.schema.json")
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    if error:
        path = ".".join(map(str, error.absolute_path)) or "root"
        raise ValueError(f"输入不符合 schema（{path}）：{error.message}")
    profiles = read_json(ROOT / "assets/model-profiles.json")
    if target not in profiles["profiles"]:
        raise ValueError("未知模型目标：" + target)
    profile = profiles["profiles"][target]
    libraries = {g: unique(items, g) for g, items in data["assets"].items()}
    media = unique(data["media"], "media")
    for override in overrides:
        match = re.fullmatch(r"(character|product|garment|scene)\.([A-Za-z][A-Za-z0-9_-]*)=(.+)", override)
        if not match:
            raise ValueError("替换格式应为 product.hero=asset-id：" + override)
        kind, slot, asset_id = match.groups()
        data["selection"][GROUPS[kind]][slot] = asset_id
    chosen = {}
    for group, slots in data["selection"].items():
        chosen[group] = {}
        names = {}
        for slot, asset_id in slots.items():
            if asset_id not in libraries[group]:
                raise ValueError(f"{group}.{slot} 指向不存在的资产：{asset_id}")
            asset = libraries[group][asset_id]
            if group != "products" and asset["name"] in names and names[asset["name"]] != asset_id:
                raise ValueError(f"选中资产的显示名不唯一：{asset['name']}")
            names[asset["name"]] = asset_id
            chosen[group][slot] = asset
    if not any(chosen.values()):
        raise ValueError("至少选择一个资产")
    for person, garment in data["wearing"].items():
        if person not in chosen["characters"] or garment not in chosen["garments"]:
            raise ValueError("wearing 必须连接已选人物槽位和服装槽位")
        if chosen["characters"][person].get("presence") == "offscreen":
            raise ValueError("仅声音角色不应绑定出镜服装")
    active = {(group, a["id"]): a for group, slots in chosen.items() for a in slots.values()}
    for garment in chosen["garments"].values():
        product_id = garment.get("product_id")
        if product_id:
            if product_id not in libraries["products"]:
                raise ValueError("服装关联产品不存在：" + product_id)
            if garment["references"]:
                raise ValueError("产品同源服装应复用产品图，不能另存 references")
            active[("products", product_id)] = libraries["products"][product_id]
    # Display only stable roles. The user's catalog and real Mixed ordering are untouched.
    product_ids = [aid for (group, aid) in active if group == "products"]
    letters = {aid: TEMPLATE["letter"](i) for i, aid in enumerate(product_ids)}
    for aid, key in letters.items():
        product = libraries["products"][aid]
        product["name"] = "产品" + key
    for garment in chosen["garments"].values():
        if garment.get("product_id"):
            garment["name"] = libraries["products"][garment["product_id"]]["name"]
            # Supplier color/trim metadata must not be repeated as wardrobe.
            notes = [garment.get("description", ""), *garment.get("locks", [])]
            if any(TEMPLATE["color_risk"](v, direct=True) for v in notes):
                raise ValueError("同源服装含产品颜色文字，只写穿着与动作关系")
    props = set(prop_ids)
    sold = {g.get("product_id") for g in chosen["garments"].values()}
    for prop in props:
        if ("products", prop) not in active:
            raise ValueError(f"创意道具未选中或换款后已失效：{prop}")
        if prop in sold or any(p["mode"] == "worn" and chosen["products"].get(
                p["product"], {}).get("id") == prop for p in data.get("presentations", [])):
            raise ValueError(f"造型道具不能同时作为实际穿着商品：{prop}")
        if not active[("products", prop)].get("locks"):
            raise ValueError(f"创意道具 {prop} 须在 locks 指定继承范围、材质与允许的变化")
    uses = {}
    for (group, _), asset in active.items():
        if any("{{" in s or "}}" in s for s in strings(asset)):
            raise ValueError("资产内容应为稳定事实，不能包含模板占位符：" + asset["id"])
        covered = set()
        if group == "products" and sum(r["role"] == "primary" for r in asset["references"]) != 1:
            raise ValueError("每款产品须明确一张主参考，其余图按实际用途标为 views 或 detail")
        if group == "products" and len({r["media_id"] for r in asset["references"]}) != len(asset["references"]):
            raise ValueError("同款产品的一张图只登记一次职责；不要把同一图重复计为多张参考")
        for reference in asset["references"]:
            mid = reference["media_id"]
            if mid not in media:
                raise ValueError("参考素材未登记：" + mid)
            if media[mid].get("kind", "image") != "image":
                raise ValueError("四类外观资产只能绑定图片，动作/声音素材请放 other_references：" + mid)
            if not set(reference["scope"]) <= SCOPES[group]:
                raise ValueError(f"{group} 参考职责越界：{mid}")
            covered.update(reference["scope"])
            use = {"group": group, "asset_id": asset["id"], "scope": reference["scope"], "note": reference.get("note", "")}
            use.update({key: reference[key] for key in ("role", "view_label") if key in reference})
            uses.setdefault(mid, []).append(use)
        if group == "characters" and asset.get("presence") != "offscreen":
            for part in ("face", "body"):
                if not asset.get(part, "").strip() and part not in covered:
                    raise ValueError(f"人物 {asset['id']} 缺少{FIELDS[part]}文字或对应参考")
    for reference in data.get("other_references", []):
        mid = reference["media_id"]
        if mid not in media:
            raise ValueError("执行参考素材未登记：" + mid)
        uses.setdefault(mid, []).append({"group": "execution", "scope": reference["scope"], "note": reference["note"]})
    order = data.get("input_order", [m["id"] for m in data["media"] if m["id"] in uses])
    if any(mid not in media for mid in order):
        raise ValueError("input_order 包含未登记素材")
    if set(uses) - set(order):
        raise ValueError("实际接入顺序缺少当前使用的素材：" + ", ".join(sorted(set(uses) - set(order))))
    manifest = [{**media[mid], "kind": media[mid].get("kind", "image"), "number": i + 1,
                 "uses": uses.get(mid, [])} for i, mid in enumerate(order)]
    for kind, label in (("image", "图片"), ("video", "视频"), ("audio", "音频")):
        count = sum(m["kind"] == kind for m in manifest)
        limit = profile["media_max"][kind]
        if count > limit:
            raise ValueError(f"{profile['display_name']} {label}上限 {limit}，当前 {count}；未丢弃任何素材")
    if len(manifest) > profile["media_max"]["total"]:
        raise ValueError("混合素材总数超过目标模型上限；未丢弃任何素材")
    if node_map is not None and not isinstance(node_map, dict):
        raise ValueError("node-map 应是 media_id 到 nodeKey 的 JSON 对象")
    selected_keys = []
    for item in manifest:
        if node_map is not None:
            key = node_map.get(item["id"])
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
                raise ValueError("缺少或无效的 LibTV 节点 key：" + item["id"])
            item["node_key"] = key
            selected_keys.append(key)
    if len(set(selected_keys)) != len(selected_keys):
        raise ValueError("不同 media_id 指向同一节点；请合并素材 ID 后复用")
    references = {m["id"]: "{{Mixed " + str(m["number"]) + "}}" for m in manifest}
    task = data["task"]
    duration = task["duration_seconds"]
    limits = profile["duration_seconds"]
    if not limits["min"] <= duration <= limits["max"]:
        raise ValueError(f"{profile['display_name']} 标准时长须为 {limits['min']}–{limits['max']} 秒")
    resolution = task["resolution"].lower()
    if task["ratio"] not in profile["ratios"] or resolution not in profile["resolutions"]:
        raise ValueError("目标模型不支持所选比例或清晰度")
    last = 0
    for shot in data["shots"]:
        if not all(math.isfinite(shot[k]) for k in ("start", "end")):
            raise ValueError("镜头时间必须是有限数值")
        if abs(shot["start"] - last) > 1e-6 or shot["end"] <= shot["start"]:
            raise ValueError("镜头须从 0 连续覆盖总时长，不重叠、不留空隙")
        last = shot["end"]
        if "scene" in shot and shot["scene"] not in chosen["scenes"]:
            raise ValueError("镜头使用未选场景槽位：" + shot["scene"])
        if len(chosen["scenes"]) > 1 and "scene" not in shot:
            raise ValueError("多场景任务须逐镜指定 scene 槽位")
        for line in shot.get("dialogue", []):
            if line["speaker"] not in chosen["characters"]:
                raise ValueError("台词说话人必须是已选人物槽位")
            if chosen["characters"][line["speaker"]].get("presence") == "offscreen" and line.get("voice_type") == "onscreen":
                raise ValueError("仅声音角色不能指定画内口型发声")
    if abs(last - duration) > 1e-6:
        raise ValueError("镜头终点与总时长不一致")
    if not task["generate_audio"] and (task["audio"].strip() or any(s.get("dialogue") or s.get("sound", "").strip() for s in data["shots"])):
        raise ValueError("关闭音频时不能同时要求对白或其他声音")
    for display in data.get("presentations", []):
        if display["product"] not in chosen["products"]:
            raise ValueError("展示对象必须是已选产品槽位")
        holders = display.get("holders", {})
        if holders and sum(holders.values()) != display["quantity"]:
            raise ValueError("持有人件数之和必须等于出镜样品数量")
        for holder in holders:
            if holder not in chosen["characters"] or chosen["characters"][holder].get("presence") == "offscreen":
                raise ValueError("样品持有人必须是已选出镜人物")

    product_inputs = {letters[aid]: next(i["number"] for i in manifest
                      if any(u.get("asset_id")==aid and u["group"]=="products" and u.get("role")=="primary"
                             for u in i["uses"])) for aid in product_ids}
    if len(set(product_inputs.values())) != len(product_inputs):
        raise ValueError("不同产品不可共用同一主图，重复出镜请复用同一产品 ID")

    def resolve(value):
        def sub(match):
            kind, slot = match.groups()
            if slot not in chosen[GROUPS[kind]]:
                raise ValueError("未绑定的逻辑槽位：" + match.group(0))
            item = chosen[GROUPS[kind]][slot]
            if kind == "product" or (kind == "garment" and item.get("product_id")):
                return item["name"]
            if kind == "garment":
                owners = [roles[p] for p, g in data["wearing"].items() if g == slot]
                if len(owners) == 1:
                    return "人物" + owners[0] + "的服装"
            return "「" + item["name"] + "」"
        value = TOKEN.sub(sub, value)
        if "{{" in value or "}}" in value:
            raise ValueError("未知或残留模板占位符：" + value)
        return value

    def asset_line(group, asset):
        if group == "products":
            if asset["id"] in props:
                lines = []
                for ref in sorted(asset["references"], key=lambda ref: ref["role"] != "primary"):
                    usage = {"primary": "初始外形", "views": "其他可见角度", "detail": "局部外观"}[ref["role"]]
                    lines.append(f"{references[ref['media_id']]} 仅提供{usage}参考，不限定道具材质和变化结果。")
                return asset["name"] + "　" + "\n".join(lines + asset["locks"])
            templates = read_json(ROOT / "assets/product-reference-text.json")[asset.get("reference_template", "generic")]
            lines = []
            for role in ("primary", "views", "detail"):
                for reference in asset["references"]:
                    if reference["role"] == role:
                        lines.append(templates[role].format(ref=references[reference["media_id"]],
                                                           view_label=reference.get("view_label", "正面" if role == "primary" else "其他视角")))
            lines.extend(asset.get("locks", []))
            return asset["name"] + "　" + "\n".join(lines)
        parts = [f"{LABELS[group]}「{asset['name']}」"]
        parts.extend(asset.get(k, "") for k in ("description",) if asset.get(k, "").strip())
        parts.extend(f"{FIELDS[k]}：{asset[k]}" for k in ("face", "body", "hair", "skin") if asset.get(k, "").strip())
        parts.extend(f"{FIELDS[k]}：{v}" for k, v in asset.get("attributes", {}).items() if v.strip())
        product_id = asset.get("product_id")
        if product_id:
            product = libraries["products"][product_id]
            parts.append(f"款式与素材沿用{product['name']}")
        bindings = []
        for r in asset["references"]:
            purpose = "、".join(FIELDS[x] for x in r["scope"])
            note = "；" + r["note"] if r.get("note") else ""
            bindings.append(f"{references[r['media_id']]}（{purpose}{note}）")
        if bindings:
            parts.append("参考图：" + "、".join(bindings))
        elif asset.get("presence") == "offscreen":
            parts.append("仅在镜头外发声，不出镜")
        elif asset["mode"] == "text":
            parts.append("无参考图，按上述文字设定")
        parts.extend(asset.get("locks", []))
        if group == "characters" and bindings:
            parts.append("人物图只控制指定身份属性，不继承图中服装与背景")
        elif group == "garments" and (bindings or product_id):
            parts.append("衣物图不改变穿着者的五官与身材")
        elif group == "scenes" and bindings:
            parts.append("仅按指定职责继承场景，不带入无关人物与商品，不强锁整段机位")
        return "；".join(part.rstrip("。；;") for part in parts) + "。"

    mode = "全能参考模式" if any(m["kind"] != "image" for m in manifest) else "图文参考模式" if manifest else "文生视频模式"
    sections = ["【总体描述】",
                f"{profile['display_name']}，{mode}，{duration}秒，{task['ratio']}，{profile['resolutions'][resolution]}，" +
                ("开启声音。" if task["generate_audio"] else "静音。"), resolve(task["production_style"])]
    if task.get("overview_constraints"):
        sections.append(resolve(task["overview_constraints"]))

    # Role labels stay readable; asset IDs and logical slots remain backend data.
    def role_label(index):
        label = ""
        while True:
            index, digit = divmod(index, 26)
            label = chr(65 + digit) + label
            if not index:
                return label
            index -= 1

    roles = {slot: role_label(i) for i, slot in enumerate(chosen["characters"])}
    for group in ("products", "scenes"):
        entries = {a["id"]: a for a in chosen[group].values()}
        if group == "products":
            entries.update({aid: a for (g, aid), a in active.items() if g == group})
        if entries:
            sections.append("【" + LABELS[group] + "】")
            sections.extend(asset_line(group, a) for a in entries.values())
    for slot, asset in chosen["characters"].items():
        sections.extend([f"【人物_{roles[slot]}】", asset_line("characters", asset)])
    used_garments = set()
    for person, garment in data["wearing"].items():
        asset = chosen["garments"][garment]
        used_garments.add(asset["id"])
        sections.extend([f"【服装_{roles[person]}】",
                         f"「{chosen['characters'][person]['name']}」穿着：" + asset_line("garments", asset)])
    for asset in chosen["garments"].values():
        if asset["id"] not in used_garments:
            sections.extend(["【服装】", asset_line("garments", asset)])
    sections.append("【镜头】")
    for reference in data.get("other_references", []):
        purpose = "、".join(FIELDS[s] for s in reference["scope"])
        sections.append(f"{references[reference['media_id']]} 仅负责{purpose}：{resolve(reference['note'])}")
    if task.get("camera_plan"):
        sections.append("构图与运镜总则：" + resolve(task["camera_plan"]))
    for display in data.get("presentations", []):
        product = chosen["products"][display["product"]]["name"]
        mode_label = {"handheld": "手持", "worn": "穿着", "placed": "摆放"}[display["mode"]]
        line = f"出镜样品：「{product}」共{display['quantity']}件，{mode_label}展示"
        if display.get("holders"):
            line += "；" + "、".join(f"「{chosen['characters'][slot]['name']}」{count}件" for slot, count in display["holders"].items())
        sections.append(line + "。")
        if display.get("description"):
            sections.append("产品姿态与持物：" + resolve(display["description"]))
    if task["visual_style"].strip():
        sections.append("画面质感：" + resolve(task["visual_style"]))
    if task["emotion"].strip():
        sections.append("表演节奏：" + resolve(task["emotion"]))
    if task["generate_audio"] and task["audio"].strip():
        sections.append("声音：" + resolve(task["audio"]))
    if task.get("shot_mode") == "single_take":
        sections.append("全程一镜到底；以下为同一镜头内连续表演节拍，不是切镜指令，兼容的口播与动作并行。")
    for i, shot in enumerate(data["shots"], 1):
        prefix = f"镜头{i} " if task.get("shot_mode") == "multi_shot" else "连续节拍 " if task.get("shot_mode") == "single_take" else ""
        sections.append(f"[{prefix}{shot['start']:g}–{shot['end']:g}秒]")
        if "scene" in shot:
            sections.append("场景：「" + chosen["scenes"][shot["scene"]]["name"] + "」。")
        sections.extend(["场景位置：" + resolve(shot["position"]),
                         "构图：" + resolve(shot["composition"]),
                         "动作：" + resolve(shot["action"]),
                         "机位与运动：" + resolve(shot["camera"])])
        for line in shot.get("dialogue", []):
            actor = chosen["characters"][line["speaker"]]
            speaker = actor["name"]
            voice_type = line.get("voice_type", "offscreen" if actor.get("presence") == "offscreen" else "onscreen")
            voice = {"onscreen": "画内口播，口型同步", "offscreen": "画外现场声", "voiceover": "旁白", "inner": "内心声"}[voice_type]
            sections.append(f"台词：角色「{speaker}」｜{voice}｜语气：{resolve(line['delivery'])}｜“{resolve(line['text'])}”")
        if shot.get("sound"):
            sections.append("声音：" + resolve(shot["sound"]))
    sections.extend(["【负面提示词】", "\n".join(resolve(s) for s in task["negative"]) if task["negative"] else "无额外排除项。"])
    # Keep module headings and timed beats readable in both native and CLI prompts.
    formatted_sections = []
    for section in sections:
        if formatted_sections and section.startswith(("【", "[")):
            formatted_sections.append("")
        formatted_sections.append(section)
    prompt = "\n".join(formatted_sections) + "\n"
    if profile["prompt_max_length"] and len(prompt) > profile["prompt_max_length"]:
        raise ValueError("提示词超过目标模型已核实字数上限；未自动压缩或删减")
    template_errors = TEMPLATE["template_errors"](prompt, product_inputs)
    if template_errors:
        raise ValueError("通用模板检查未通过：" + "、".join(template_errors))
    if review_plan is not None:
        review = run_path(str(ROOT / "scripts/review_delivery.py"))
        errors = review["check_prompt"](prompt, review_plan, order=order)
        if product_inputs != review_plan["products"]:
            errors.append("实际商品主图与独立计划不符")
        if errors:
            raise ValueError("交付检查未通过：" + "、".join(errors))
    cli_prompt = None
    if node_map is not None:
        cli_prompt = re.sub(r"{{Mixed (\d+)}}", lambda m: "{{Node " + manifest[int(m[1]) - 1]["node_key"] + "}}", prompt)
    return {"schema_version": "1.0", "target": target, "platform": "libtv", "title": task["title"],
            "settings": {"model": profile["model_key"], "modeType": "mixed2video" if manifest else "text2video",
                         "duration": duration, "ratio": task["ratio"], "resolution": profile["resolutions"][resolution],
                         "enableSound": "on" if task["generate_audio"] else "off"},
            "prompt": prompt, "cli_prompt": cli_prompt,
            "reference_order_status": "declared" if "input_order" in data else "planned",
            "reference_manifest": manifest, "required_upstream_nodes": selected_keys,
            "binding_status": "node_keys_assigned" if selected_keys else "unbound" if manifest else "not_needed",
            "live_connections_verified": False, "model_schema_verified_at": profiles["verified_at"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--model", choices=("wan3.0", "seedance2.5"), default="wan3.0")
    parser.add_argument("--select", action="append", default=[], metavar="product.hero=asset-id")
    parser.add_argument("--node-map", type=Path, help="JSON media_id -> LibTV nodeKey; emits a separate cli_prompt")
    parser.add_argument("--output", type=Path, help="JSON bundle destination; defaults to stdout")
    parser.add_argument("--prop", action="append", default=[], metavar="PRODUCT_ID",
                        help="only use this selected product as a shape reference for a prop")
    parser.add_argument("--review-plan", type=Path, help="check the finished text against a separate plan")
    args = parser.parse_args()
    try:
        result = compile_bundle(read_json(args.input), args.model, args.select,
                                read_json(args.node_map) if args.node_map else None,
                                prop_ids=args.prop, review_plan=read_json(args.review_plan) if args.review_plan else None)
        output = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(output, encoding="utf-8")
        else:
            sys.stdout.write(output)
    except (ValueError, OSError) as error:
        parser.exit(2, f"错误：{error}\n")


if __name__ == "__main__":
    main()
