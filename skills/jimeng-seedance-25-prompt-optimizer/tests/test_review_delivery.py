"""Offline regression checks for both native prompts and compiled ones."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "tests/fixtures/review"
review = runpy.run_path(str(ROOT / "scripts/review_delivery.py"))
compile_bundle = runpy.run_path(str(ROOT / "scripts/compile_prompt.py"))["compile_bundle"]
check_prompt, load = review["check_prompt"], review["load"]


class NativeTests(unittest.TestCase):
    def setUp(self):
        self.data = load(DEMO / "plan.json")
        self.text = (DEMO / "prompt.txt").read_text(encoding="utf-8")

    def test_tick_boundaries_and_readback(self):
        self.assertFalse(check_prompt(self.text, self.data))
        for new in ("[1.6–3秒]", "[1.4–3秒]", "[1.5–3.1秒]", "[1.5–3]"):
            with self.subTest(new=new):
                self.assertTrue(check_prompt(self.text.replace("[1.5–3秒]", new), self.data))
        self.assertTrue(check_prompt(self.text.replace("3秒，9", "5秒，9"), self.data))
        self.assertTrue(check_prompt(self.text.replace("\n", "\\n"), self.data))
        self.assertTrue(check_prompt(self.text.replace("提起", "拿起").replace(
            "无字幕", "提起，无字幕"), self.data))

    def test_swapped_or_unused_media(self):
        self.assertTrue(check_prompt(self.text, self.data, order=["p2", "p1"]))
        self.assertTrue(check_prompt(self.text.replace("Mixed 1", "Mixed 2"), self.data))
        self.assertTrue(check_prompt(self.text.replace("Mixed 1", "Node abc"), self.data))
        self.data["media"].append("old_scene")
        self.assertTrue(check_prompt(self.text, self.data))
        self.data["unused"] = [3]
        self.assertFalse(check_prompt(self.text, self.data))
        self.data["unused"] = [1]
        with self.assertRaises(ValueError):
            check_prompt(self.text, self.data)

    def test_per_beat_identity_and_multiplicity(self):
        check = review["check_items"]
        self.assertFalse(check(self.data, [["B","A"], ["A"]]))
        for seq in [[["A","B"], ["A"]], [["B","A"], []], [["B","A","A"], ["A"]], [["A"]]]:
            self.assertTrue(check(self.data, seq))
        self.data["beats"][1]["items"] = ["A","A","A"]
        self.assertFalse(check(self.data, [["B","A"], ["A","A","A"]]))

    def test_draft_slot_counts_and_prompt_match(self):
        draft = {"slots": [{"position": i, "label": "产品正面图", "type": "image"} for i in range(2)],
                 "prompt": self.text}
        draft["slots"].append({"label":"场景参考", "type":"image", "position":2, "minCount":0})
        self.assertFalse(check_prompt(self.text, self.data, draft=draft))
        draft["slots"].append({"type":"image", "position":3, "tagNames":["产品图类型>正面图"]})
        self.assertTrue(check_prompt(self.text, self.data, draft=draft))
        draft["slots"].pop()
        draft["prompt"] += "换版"
        self.assertTrue(check_prompt(self.text, self.data, draft=draft))

    def test_lost_features_or_expression(self):
        anchors = ["店主", "面中舒展", "眉尾短", "圆鼻头", "深色短卷发", "肩背平直"]
        self.data["people"] = {"A":{"kind":"lead", "keep":anchors, "reaction":"望向店外"}}
        def render(body):
            return self.text.replace("【镜头】", f"【人物_A】\n{body}\n\n【镜头】\nA望向店外。")
        full = render("，".join(anchors))
        self.assertFalse(check_prompt(full, self.data))
        for text in [self.text, render(""), render("27岁漂亮女生。"), full.replace("眉尾短","大眼睛"),
                     full.replace("望向店外", "微笑"), full.replace("【人物_A】", "【人物_B】")]:
            self.assertTrue(check_prompt(text, self.data))
        self.data["people"]["A"]["keep"] = anchors[:2]
        with self.assertRaises(ValueError):
            check_prompt(full, self.data)

    def test_visible_scope_and_voice(self):
        self.data["people"] = {"A":{"kind":"partial","keep":["手腕入画"]},
                               "B":{"kind":"voice","keep":["镜后发问"]}}
        text = self.text.replace("【镜头】","【人物_A】\n仅手腕入画。\n【人物_B】\n镜后发问。\n【镜头】")
        self.assertFalse(check_prompt(text, self.data))
        self.assertTrue(check_prompt(text.replace("【镜头】", "【服装_B】\n西服\n【镜头】"), self.data))

    def test_reveal_order_and_negative_segment(self):
        self.data["beats"][1].update(keep=["停稳"], avoid=["飞走"])
        self.assertTrue(check_prompt(self.text.replace("提起","停稳").replace("后停稳","后提起"), self.data))
        self.assertTrue(check_prompt(self.text.replace("后停稳","后停稳又飞走"), self.data))
        self.assertFalse(check_prompt(self.text.replace("无字幕","不飞走，无字幕"), self.data))

    def test_unrelated_preamble_and_orphan_costume(self):
        self.assertTrue(check_prompt("以下是审核意见。\n" + self.text, self.data))
        extra = self.text.replace("【镜头】", "【服装_B】\n白衬衣。\n【镜头】")
        self.assertTrue(check_prompt(extra, self.data))

    def test_two_lifts_one_release(self):
        self.data["beats"][1]["sequence"] = ["已挑起", "落低", "再挑", "抽出", "回弹"]
        good = self.text.replace("竖直提起", "提起，已挑起后落低再挑，指尖抽出，带子回弹")
        self.assertFalse(check_prompt(good, self.data))
        for phrase in ("已挑起", "落低", "再挑", "抽出"):
            self.assertTrue(check_prompt(good.replace(phrase, ""), self.data))

    def test_plan_typos_are_not_ignored(self):
        self.data["beats"][0]["keeep"] = ["台词"]
        with self.assertRaises(ValueError):
            check_prompt(self.text, self.data)


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.job = load(DEMO/"jobs.json")[0]
        self.job["prompt"] = str(DEMO/"prompt.txt")
        self.plan = load(DEMO/"plan.json")
        self.save("plan.json", self.plan)

    def save(self, path, data):
        (self.path/path).write_text(json.dumps(data), encoding="utf-8")

    def inspect(self):
        return review["review_jobs"](self.job, self.path)["items"][0]

    def synthetic(self):
        row = self.inspect()
        self.assertEqual(row["status"], "pending", row)
        packet = {"signature":row["signature"], "items":[["B","A"],["A"]],
                  "checks": {key:{"where":"第2拍","status":"pass","observed":f"本用例模拟的观察 {key}"}
                             for key in row["pending"] if "." in key}}
        self.job["evidence"] = "evidence.json"
        self.save("evidence.json", packet)
        return packet

    def test_empty_evidence_and_defaults(self):
        self.job["status"] = "passed"
        self.assertEqual(self.inspect()["status"], "pending")
        packet = self.synthetic()
        self.assertEqual(self.inspect()["status"], "passed")
        for invalid in ({"status":"pass"}, {"status":"pass","where":"1s","observed":"通过"},
                        {"status":"na","observed":"不适用"}, "pass"):
            packet["checks"]["prompt.intent"] = invalid
            self.save("evidence.json", packet)
            self.assertNotEqual(self.inspect()["status"], "passed")

    def test_cloned_observations_are_not_independent(self):
        packet = self.synthetic()
        same = packet["checks"]["prompt.intent"]
        packet["checks"]["prompt.actions"] = dict(same, where=" 第 2 拍 ")
        self.save("evidence.json", packet)
        row = self.inspect()
        self.assertEqual(row["status"], "pending")
        self.assertNotIn("prompt.intent", row["passed"])
        self.assertNotIn("prompt.actions", row["passed"])
        self.assertIn("prompt.products", row["passed"])

    def test_edited_film_cannot_be_direct_or_selected(self):
        for method, count in (("direct",1), ("selected",2)):
            with self.subTest(method=method):
                self.job.update(goal="film", method=method, attempts=count, edits="换入第二次动作")
                row = self.inspect()
                self.assertEqual(row["status"], "failed")
                self.assertIn("后期", str(row["errors"]))

    def test_fail_outweighs_pending_and_not_applicable(self):
        self.plan.update(optional=["extra.motion"], extra_checks=["extra.intent"])
        self.save("plan.json", self.plan)
        packet = self.synthetic()
        packet["checks"]["extra.motion"] = {"status":"na","observed":"没有该动作"}
        self.save("evidence.json", packet)
        self.assertEqual(self.inspect()["status"], "passed")
        packet["checks"]["extra.intent"] = {"status":"pending"}
        packet["checks"]["prompt.actions"] = {"status":"fail", "observed":"商品提前出现"}
        self.save("evidence.json", packet)
        self.assertEqual(self.inspect()["status"], "failed")
        self.plan["optional"] = ["prompt.intent"]
        self.save("plan.json", self.plan)
        self.assertEqual(self.inspect()["status"], "failed")

    def test_count_and_stale_evidence(self):
        packet = self.synthetic()
        packet["items"][1].append("A")
        self.save("evidence.json", packet)
        self.assertEqual(self.inspect()["status"], "failed")
        self.job["version"] = "next"
        self.assertEqual(self.inspect()["status"], "pending")
        self.job.update(goal="binding", order=["p1","p2"])
        self.assertIn("缺素材版本依据", self.inspect()["pending"])
        self.job.update(inputs=["v1","v2"])
        self.synthetic()
        self.assertEqual(self.inspect()["status"], "passed")
        self.job["inputs"][0] = "v3"
        self.assertEqual(self.inspect()["status"], "pending")

    def test_postprocess_classification_and_file_change(self):
        self.job.update(goal="film", order=["p1","p2"], inputs=["v1","v2"], version="edited-v2",
                        method="post", attempts=2)
        self.assertEqual(self.inspect()["status"], "failed")
        self.job["edits"] = "第二个动作来自合成"
        self.assertIn("未提供实际交付文件", self.inspect()["pending"])
        self.job["film"] = "sample.bin"
        video = self.path/"sample.bin"
        video.write_bytes(b"test-version-1")
        self.synthetic()
        self.assertEqual(self.inspect()["status"], "passed")
        video.write_bytes(b"test-version-2")
        self.assertEqual(self.inspect()["status"], "pending")
        self.job["method"] = "direct"
        self.assertEqual(self.inspect()["status"], "failed")

    def test_batch_counts_are_not_constants(self):
        self.synthetic()
        jobs = [self.job, {"id":"no-plan"}, dict(self.job,id="next",goal="binding")]
        report = review["review_jobs"](jobs, self.path)
        self.assertEqual(report["summary"]["prompt"]["passed"], 1)
        self.assertEqual(report["summary"]["invalid"]["failed"], 1)
        self.assertEqual(report["summary"]["binding"]["pending"], 1)
        self.assertNotIn("film", report["summary"])
        with self.assertRaises(ValueError):
            review["review_jobs"]([self.job]*2, self.path)

    def test_command_exit_codes(self):
        for code in (1, 0, 2):
            if code == 0:
                self.synthetic()
            elif code == 2:
                self.job["order"] = ["p2","p1"]
            self.save("jobs.json", [self.job])
            p = subprocess.run([sys.executable, "-X", "utf8", str(ROOT/"scripts/review_delivery.py"),
                                str(self.path/"jobs.json")], capture_output=True, encoding="utf-8")
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertIn("summary", json.loads(p.stdout))


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.demo = load(ROOT / "assets/examples/modular-demo.json")
        self.plan = dict(duration=12, source=False, products={"A":3},
                         media=["person-face","person-body","cup-front","cup-detail","look-front","studio"],
                         people={"A":{"kind":"reference", "ref":1, "keep":["同一位成年模特"]}},
                         beats=[{"items":["A"],"end":5},{"items":["A"],"end":12}])

    def test_review_has_no_effect_on_valid_bundle(self):
        self.assertEqual(compile_bundle(self.demo), compile_bundle(self.demo, review_plan=self.plan))
        self.plan["products"]["A"] = 4
        with self.assertRaisesRegex(ValueError, "主图"):
            compile_bundle(self.demo, review_plan=self.plan)

    def test_carrier_escapes_real_product_lock_without_changing_graph(self):
        normal = compile_bundle(self.demo)
        with self.assertRaisesRegex(ValueError, "未选中"):
            compile_bundle(self.demo, prop_ids=["bag-b"])
        prop = self.demo["assets"]["products"][0]
        prop["locks"] = []
        with self.assertRaisesRegex(ValueError, "locks"):
            compile_bundle(self.demo, prop_ids=["cup-a"])
        prop["locks"] = ["只继承杯具外形，壳压开后露出软泥。"]
        changed = compile_bundle(self.demo, prop_ids=["cup-a"], review_plan=self.plan)
        self.assertEqual(changed["reference_manifest"], normal["reference_manifest"])
        self.assertIn("壳压开后露出软泥", changed["prompt"])
        self.assertNotIn("不自行增加或改造", changed["prompt"])
        self.assertIn("不自行增加或改造", normal["prompt"])
        self.demo["presentations"] = [{"product":"hero","mode":"worn","quantity":1}]
        with self.assertRaisesRegex(ValueError, "穿着商品"):
            compile_bundle(self.demo, prop_ids=["cup-a"])

    def test_cli_prevents_write_on_review_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "compiled.json"
            cmd = [sys.executable, "-X", "utf8", str(ROOT/"scripts/compile_prompt.py"),
                   str(ROOT/"assets/examples/modular-demo.json"), "--review-plan", str(DEMO/"plan.json"),
                   "--output", str(output)]
            p = subprocess.run(cmd, encoding="utf-8", capture_output=True)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("交付检查未通过", p.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
