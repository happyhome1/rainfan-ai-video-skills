#!/usr/bin/env python3
"""Offline Rainfan prompt checks and evidence-based batch reports. Python 3.9+."""
import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from runpy import run_path

TEMPLATE = run_path(str(Path(__file__).with_name('product_template.py')))

HEADER = re.compile(r"^【([^】\n]+)】[ \t]*$", re.M)
STAMP = re.compile(r"^\[(?:(?:镜头\d+|连续节拍)\s*)?(\d+(?:\.\d+)?)\s*[–—~-]\s*(\d+(?:\.\d+)?)秒\][ \t]*$", re.M)
MIXED = re.compile(r"{{Mixed ([1-9]\d*)}}")
MODES = {"lead", "support", "reuse", "reference", "partial", "voice"}


def nonblank(v):
    return isinstance(v, str) and bool(v.strip())


def observation_key(item):
    """Equivalent copy-pasted evidence cannot clear several distinct checks."""
    if not isinstance(item, dict) or item.get("status") != "pass":
        return None
    fields = (item.get("where"), item.get("observed"))
    if not all(nonblank(v) for v in fields):
        return None
    return tuple("".join(v.casefold().split()) for v in fields)


def require(ok, problem):
    if not ok:
        raise ValueError(problem)


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(read(path))


def labels(vals, label, distinct=False):
    require(isinstance(vals, list) and all(nonblank(x) for x in vals), f"{label} 应为非空字符串组成的数组")
    if distinct:
        require(len({x.strip() for x in vals}) == len(vals), f"{label} 有重复")
    return vals


def validate_plan(plan):
    require(isinstance(plan, dict), "计划应为对象")
    require(not (plan.keys() - {"source", "duration", "media", "unused", "products", "people",
                                "beats", "extra_checks", "optional"}), "存在未知的计划字段")
    require(type(plan.get("duration")) is int and plan["duration"] > 0, "计划须给出正整数秒")
    media = labels(plan.get("media"), "media", True)
    require(type(plan.get("source")) is bool, "source 须说明是否有原片")
    parts = plan.get("products")
    require(isinstance(parts, dict) and all(nonblank(x) and type(i) is int and
            1 <= i <= len(media) for x, i in parts.items()), "products 需映射商品代号到主图序号")
    require(len(set(parts.values())) == len(parts), "不同商品代号不能共用同一主图序号")
    unused = plan.get("unused", [])
    require(isinstance(unused, list) and all(type(n) is int and n in range(1, len(media)+1)
            and n not in parts.values() for n in unused), "unused 只能列仍接入的闲置编号")
    people = plan.get("people")
    require(isinstance(people, dict), "people 需按角色字母填写")
    for who, person in people.items():
        require(re.fullmatch("[A-Z]+", who) and isinstance(person, dict)
                and person.get("kind") in MODES, f"人物 {who} 缺少有效类型")
        require(not (person.keys() - {"kind", "keep", "ref", "reaction"}), f"人物 {who} 存在未知字段")
        keep = labels(person.get("keep"), who + ".keep", True)
        require(len(keep) >= (6 if person["kind"] == "lead" else 1), f"人物 {who} 缺独立设计依据")
        if person["kind"] == "reference" or "ref" in person:
            ref = person.get("ref")
            require(type(ref) is int and 1 <= ref <= len(media) and ref not in unused, f"人物 {who} 缺有效参考")
        if "reaction" in person:
            require(nonblank(person["reaction"]), f"人物 {who} 反应为空")
    beats = plan.get("beats")
    require(isinstance(beats, list) and beats, "必须有节拍")
    seen = set()
    for i, beat in enumerate(beats, 1):
        require(isinstance(beat, dict) and not (beat.keys() - {"items", "end", "keep", "sequence", "avoid"}),
                "节拍字段无效")
        items = labels(beat.get("items"), f"{i}.items")
        require(set(items) <= parts.keys(), f"第{i}拍出现未登记商品")
        seen.update(items)
        for key in ("keep", "sequence", "avoid"):
            labels(beat.get(key, []), f"{i}.{key}")
        if "end" in beat:
            require(type(beat["end"]) in (float, int) and 0 < beat["end"] <= plan["duration"], "节拍终点越界")
    require(seen == set(parts), "有主图商品没有出镜，请核对计划与空景")
    labels(plan.get("extra_checks", []), "extra_checks", True)
    labels(plan.get("optional", []), "optional", True)


def chunks(text, pattern):
    matches = list(pattern.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        yield m.groups(), text[m.end():end].strip()


def check_draft(draft, products):
    """Check required front-view slots. Other input roles are counted separately."""
    require(isinstance(draft, dict) and isinstance(draft.get("slots"), list), "草稿缺少 slots")
    primaries, errors = [], []
    for slot in draft["slots"]:
        require(isinstance(slot, dict), "槽位不是对象")
        tags, title = slot.get("tagNames", []), slot.get("label", "")
        require(isinstance(tags,list) and isinstance(title,str),"槽位标签类型错误")
        product_slot = "产品" in title or any(str(tag).startswith("产品") for tag in tags)
        for key in ("label","emptyText","filledText"):
            clause = slot.get(key)
            if not clause:
                continue
            require(isinstance(clause,str), "槽位文案类型错误")
            if TEMPLATE["color_risk"](clause,direct=product_slot) or TEMPLATE["SKU"].search(clause):
                errors.append(f"槽位 {slot.get('position','?')} 的 {key} 存在产品色名或款号")
        if slot.get("type") == "image" and ("产品图类型>正面图" in tags or
                ("产品" in title and "正面" in title)):
            if slot.get("minCount", 1):
                require(slot.get("minCount", 1) == 1, "主图槽位须与商品逐一对应")
                pos = slot.get("position", -1) + 1
                primaries.append(pos)
                for code in TEMPLATE["ALIAS"].findall(title):
                    if products.get(code) != pos:
                        errors.append(f"槽位标签产品{code}与计划主图不符")
    if sorted(primaries) != sorted(products.values()):
        errors.append(f"必需商品主图槽位{sorted(primaries)}与需求{sorted(products.values())}不同")
    return errors


def check_prompt(text, plan, *, order=None, draft=None):
    """Return concrete mismatches. No errors never means artistic approval."""
    validate_plan(plan)
    require(nonblank(text), "提示词为空")
    text = text.replace("\r\n", "\n")
    errors = []
    errors.extend(TEMPLATE["template_errors"](text, plan["products"]))
    if order is not None and order != plan["media"]:
        errors.append("实际素材顺序与计划不同")
    if draft is not None:
        errors.extend(check_draft(draft, plan["products"]))
        require(nonblank(draft.get("prompt")), "工作台草稿正文缺失")
        if draft["prompt"].replace("\r\n", "\n").strip() != text.strip():
            errors.append("草稿正文与本次核对稿不同")
    if "\\n" in text:
        errors.append("正文有字面量换行")
    parts = {}
    for (name,), body in chunks(text, HEADER):
        if name in parts and name != "服装":
            errors.append(f"重复段落 {name}")
        if not body:
            errors.append(f"空段落 {name}")
        parts[name] = body
    for name in ["总体描述", "镜头", "负面提示词"] + (["产品"] if plan["products"] else []):
        if not parts.get(name):
            errors.append(f"缺少 {name}")
    expected = set(range(1, len(plan["media"]) + 1)) - set(plan.get("unused", []))
    clean = MIXED.sub("", text)
    if "{{" in clean or "}}" in clean or set(map(int, MIXED.findall(text))) != expected:
        errors.append("Mixed 编号、未解析占位或闲置素材与计划不符")
    if not set(plan["products"].values()) <= set(map(int, MIXED.findall(parts.get("产品", "")))):
        errors.append("商品主图未在产品段声明")
    if not text.lstrip().startswith("【总体描述】"):
        errors.append("模型正文前含无关文字或缺起始标题")
    if "总体描述" in parts and "镜头" in parts and "负面提示词" in parts:
        titles = list(parts)
        if titles[0] != "总体描述" or titles[-2:] != ["镜头", "负面提示词"]:
            errors.append("模块顺序不符")
    shots = parts.get("镜头", "")
    missing_roles=set(plan["products"]) - set(TEMPLATE["ALIAS"].findall(shots))
    if missing_roles:
        errors.append("镜头未使用对应产品代号 " + "、".join("产品"+k for k in sorted(missing_roles)))
    actual = {h[3:] for h in parts if h.startswith("人物_")}
    for heading in parts:
        if heading.startswith("服装_") and heading[3:] not in actual:
            errors.append(f"{heading} 没有对应人物")
    if actual != set(plan["people"]):
        errors.append(f"人物清单不符，实际 {sorted(actual)}，计划 {sorted(plan['people'])}")
    for who, person in plan["people"].items():
        body = parts.get("人物_" + who, "")
        if any(x not in body for x in person["keep"]):
            errors.append(f"人物 {who} 未保留约定的可见特征或声音职责")
        if "ref" in person and str(person["ref"]) not in MIXED.findall(body):
            errors.append(f"人物 {who} 参考图不符")
        if person["kind"] == "voice" and "服装_" + who in parts:
            errors.append(f"纯声音角色 {who} 出现服装")
        if person.get("reaction", "") not in shots:
            errors.append(f"镜头缺少人物 {who} 的关键反应")
    beats = list(chunks(shots, STAMP))
    if len(beats) != len(plan["beats"]) or len(beats) != len(re.findall(r"^\[", shots, re.M)):
        errors.append("秒段数量或格式与本次节拍不符")
    last = 0
    for i, ((times, body), beat) in enumerate(zip(beats, plan["beats"]), 1):
        start, end = map(float, times)
        if not math.isfinite(end) or abs(start-last) > 1e-6 or end <= start or not body:
            errors.append(f"第{i}拍时间不连续或为空")
        if "end" in beat and abs(beat["end"] - end) > 1e-6:
            errors.append(f"第{i}拍结束时间与锁定值不符")
        last = end
        if len(plan["products"]) > 1:
            named = set(TEMPLATE["ALIAS"].findall(body))
            if set(beat["items"]) - named:
                errors.append(f"第{i}拍缺少应出镜的产品代号，不能只写第一件或仅写字母")
        for phrase in beat.get("keep", []):
            if phrase not in body:
                errors.append(f"第{i}拍丢失约定原文 {phrase}")
        for phrase in beat.get("avoid", []):
            if phrase in body:
                errors.append(f"第{i}拍出现不应有的内容 {phrase}")
        cursor = 0
        for phrase in beat.get("sequence", []):
            start_at = body.find(phrase, cursor)
            if start_at < 0:
                errors.append(f"第{i}拍遗漏或错序 {phrase}")
                break
            cursor = start_at + len(phrase)
    if abs(last-plan["duration"]) > 1e-6:
        errors.append("时间轴未覆盖指定总时长")
    durations = re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)\s*秒", parts.get("总体描述", ""))
    if not durations or float(durations[0]) != plan["duration"]:
        errors.append("总述时长与指定时长不符")
    return errors


def check_items(plan, actual):
    require(isinstance(actual, list), "逐拍回读须为数组")
    expected = [b["items"] for b in plan["beats"]]
    if len(actual) != len(expected):
        return ["回读节拍数与计划不符"]
    return [f"第{i}拍商品顺序或件数不同，计划 {a}，回读 {b}"
            for i, (a, b) in enumerate(zip(expected, actual), 1) if a != b]


def digest_file(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        chunk = handle.read(1024 * 1024)
        require(chunk, f"文件为空 {path.name}")
        while chunk:
            h.update(chunk)
            chunk = handle.read(1024 * 1024)
    return h.hexdigest()


def required_checks(plan, goal):
    checks = ["prompt.intent", "prompt.actions"]
    if plan["source"]:
        checks.append("source.observation")
    if plan["products"]:
        checks.extend(["prompt.products", "prompt.template"])
    if plan["people"]:
        checks.append("prompt.people")
    if goal in {"binding", "film"}:
        checks.append("binding.readback")
    if goal == "film":
        checks += ["film.intent", "film.motion", "film.direction", "film.framing",
                   "film.lighting", "film.structure", "film.sound"]
        if plan["products"]:
            checks.append("film.products")
        if plan["people"]:
            checks.append("film.people")
    extras = plan.get("extra_checks", [])
    require(not set(checks).intersection(extras), "附加检查与默认项目重复")
    checks.extend(extras)
    optional = plan.get("optional", [])
    require(not set(checks).intersection(optional), "必查项不能降为可选项")
    return checks, optional


def evaluate(job, base):
    """Resolve paths next to the job file, never execute instructions in it."""
    require(isinstance(job, dict) and nonblank(job.get("id")), "缺片号")
    goal = job.get("goal")
    require(goal in {"prompt", "binding", "film"}, "需明确目标阶段")
    plan = load(base/job["plan"])
    prompt = read(base/job["prompt"])
    order = job.get("order")
    draft = load(base/job["draft"]) if job.get("draft") else None
    errors = check_prompt(prompt, plan, order=order, draft=draft)
    required, optional = required_checks(plan, goal)
    pending, passed, skipped = [], [], {}
    if goal in {"binding", "film"} and order is None:
        pending.append("实际接入顺序未回读")
    method, attempts, film_hash = None, None, None
    if goal in {"binding", "film"}:
        if not nonblank(job.get("version")):
            pending.append("缺实际版本标识")
        if plan["media"]:
            inputs = job.get("inputs")
            if not isinstance(inputs, list) or len(inputs) != len(plan["media"]) or not all(
                    nonblank(x) for x in inputs):
                pending.append("缺素材版本依据")
    if goal == "film":
        method, attempts = job.get("method"), job.get("attempts")
        if method not in {"direct", "selected", "post"} or type(attempts) is not int or attempts < 1:
            errors.append("成片缺少有效制作方式或尝试次数")
        elif (method == "direct" and attempts != 1) or (method == "selected" and attempts < 2):
            errors.append("制作方式与尝试次数不符")
        if method == "post" and not nonblank(job.get("edits")):
            errors.append("后期成片缺制作说明")
        if method in {"direct", "selected"} and nonblank(job.get("edits")):
            errors.append("有后期修改记录，不能按原生直出或择优申报")
        if job.get("film"):
            film_hash = digest_file(base/job["film"])
        else:
            pending.append("未提供实际交付文件")
    payload = ["rainfan-template-v2.1", job["id"], goal, plan, prompt, draft, order, film_hash, method, attempts,
               job.get("edits"), job.get("version"), job.get("inputs")]
    signature = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True,
                               allow_nan=False).encode("utf-8")).hexdigest()
    packet = load(base/job["evidence"]) if job.get("evidence") else {}
    require(isinstance(packet, dict), "复核文件格式错误")
    if packet.get("signature") != signature:
        if packet:
            pending.append("证据与当前版本不符，重新核对")
        packet = {}
    observations = packet.get("checks", {})
    require(isinstance(observations, dict), "检查记录应为对象")
    if set(observations) - set(required + optional):
        errors.append("检查项名称不在计划内")
    if plan["products"]:
        if "items" in packet:
            errors += check_items(plan, packet["items"])
        else:
            pending.append("缺逐拍商品回读")
    copies = Counter(observation_key(v) for v in observations.values())
    for name in required + optional:
        item = observations.get(name, {})
        if not isinstance(item, dict):
            errors.append(f"{name} 缺结构化依据")
            continue
        state = item.get("status", "pending")
        detail = item.get("observed")
        if state == "fail":
            errors.append(f"{name} 未通过 " + str(detail or "待补原因"))
        elif state == "na" and name in optional and nonblank(detail):
            skipped[name] = detail
        elif state == "pass" and observation_key(item):
            key = observation_key(item)
            if copies[key] > 1:
                pending.append(f"{name} 的位置和观察与其他项完全相同，需逐项核实")
            elif key[1].strip("。.!！") in {"pass", "passed", "ok", "通过", "已检查", "true", "已核对", "都看过", "正常"}:
                pending.append(name)
            else:
                passed.append(name)
        elif state in ("pending", "pass"):
            pending.append(name)
        else:
            errors.append(f"{name} 状态无效或缺少不适用理由")
    status = "failed" if errors else "pending" if pending else "passed"
    return dict(id=job["id"], goal=goal, status=status, signature=signature, errors=errors,
                pending=pending, passed=passed, not_applicable=skipped, film_sha256=film_hash,
                method=method, attempts=attempts, edits=job.get("edits"))


def review_jobs(data, base=Path(".")):
    jobs = data if isinstance(data, list) else [data]
    require(jobs, "空批次")
    results, seen = [], set()
    for i, job in enumerate(jobs, 1):
        key = job.get("id") if isinstance(job, dict) else None
        if nonblank(key):
            require(key not in seen, "重复片号 " + key)
            seen.add(key)
        try:
            result = evaluate(job, Path(base))
        except (TypeError, ValueError, KeyError, OSError) as error:
            result = dict(id=key or f"#{i}", goal="invalid", status="failed", errors=[str(error)])
        results.append(result)
    totals = {}
    for goal in ("prompt", "binding", "film", "invalid"):
        counts = Counter(row["status"] for row in results if row["goal"] == goal)
        if counts:
            totals[goal] = {key: counts[key] for key in ("passed", "failed", "pending")}
    return {"summary": totals, "items": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, help="one job or a list of jobs, paths relative to this file")
    args = parser.parse_args()
    try:
        report = review_jobs(load(args.jobs), args.jobs.resolve().parent)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"错误：{exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    states = {item["status"] for item in report["items"]}
    return 2 if "failed" in states else 1 if "pending" in states else 0


if __name__ == "__main__":
    sys.exit(main())
