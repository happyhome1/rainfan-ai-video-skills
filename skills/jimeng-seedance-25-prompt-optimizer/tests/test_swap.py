"""Integration and negative controls for the approved-copy path. No network."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "scripts/review_delivery.py"
api = runpy.run_path(str(REVIEW))
compiler = runpy.run_path(str(ROOT / "scripts/compile_prompt.py"))
guard = api["TEMPLATE"]["template_errors"]
reuse = api["prepare_reuse"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


class AppearanceTests(unittest.TestCase):
    def test_appearance_attaches_to_the_correct_object(self):
        fixture = (ROOT / "tests/fixtures/review/prompt.txt").read_text(encoding="utf8")
        for section in ("镜头", "场景", "总体描述", "负面提示词", "人物_A", "服装_A", "产品"):
            for s in ("产品A杯面的纹理清晰。", "产品A的肩带有刺绣。", "产品B的下围是菱格图案。",
                      "产品A，杯面以藕粉为主。", "不要把产品A改成芋泥紫。", "产品A有细纹。"):
                with self.subTest(section=section, phrase=s):
                    txt = fixture.replace("【镜头】", "【"+section+"】\n"+s+"\n【镜头】")
                    self.assertTrue(guard(txt))

    def test_do_not_erase_motion_or_independent_styling(self):
        base = "【产品】\n产品A　{{Mixed 1}} 为主参考。\n【镜头】\n"
        for phrase in ("扶住产品A的杯底，抽手后杯面回弹。", "白色手套托起产品A，手套上有刺绣。",
                       "画面后方的黑色衣架上挂着产品A。", "产品A在前景，背景有金黄大光斑。",
                       "人物戴红色圣诞帽，双手托住产品A。", "皮肤纹理自然，镜头定在产品A。"):
            with self.subTest(phrase=phrase):
                self.assertEqual(guard(base+phrase), [])
        self.assertTrue(guard(base+"白色手套托着产品A的黑色肩带。"))
        self.assertTrue(guard(base+"手指避开主要花纹。"))
        self.assertTrue(guard(base+"画外音说“这件带蕾丝。”"))

    def test_handling_material_differs_from_claiming_it(self):
        base = "【产品】\n产品A　{{Mixed 1}} 为主图。\n【镜头】\n"
        for term in ("罗纹下围", "细密罗纹", "棉质罩杯", "纯棉肩带", "丝绸侧翼"):
            self.assertTrue(guard(base + "镜头拍清产品A的" + term + "。"))
        for sent in ("穿棉质上衣的女子提起产品A。", "产品A靠近镜头，左手的罗纹袖口可见。",
                     "白色棉质手套握住产品A肩带。", "不要把人物的蓝色手套变成黑色。"):
            self.assertFalse(guard(base + sent), sent)

    def test_supplement_is_still_a_supplement(self):
        cfg = api["load"](ROOT / "assets/examples/single-take-shopping.json")
        p = cfg["assets"]["products"][0]
        p["references"][1]["role"] = "detail"
        p["references"][1].pop("view_label", None)
        for profile in ("wan3.0", "seedance2.5"):
            for kind in ("generic", "bra"):
                p["reference_template"] = kind
                out = compiler["compile_bundle"](cfg, target=profile)
                self.assertIn("{{Mixed 4}}", out["prompt"])
                self.assertIn("局部细节补充参考", out["prompt"])
                self.assertFalse(guard(out["prompt"]))
                for term in ("花纹", "图案", "蕾丝", "纹理", "产品B"):
                    self.assertNotIn(term, out["prompt"])

    def test_other_inputs_cannot_reintroduce_a_pattern(self):
        d = {"slots":[{"position":0,"label":"产品A正面图","type":"image",
                       "filledText":"拍产品A的刺绣图案。"}]}
        self.assertTrue(api["check_draft"](d, {"A":1}))
        cfg = api["load"](ROOT / "assets/examples/single-take-shopping.json")
        cfg["assets"]["products"][0]["locks"] = ["不要改掉主要花纹。"]
        with self.assertRaisesRegex(ValueError, "模板检查"):
            compiler["compile_bundle"](cfg)


class SwapTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.job = self.root/"reuse.json"
        self.baseline = self.root/"base.txt"
        self.text = ("【总体描述】\n3秒。\n【产品】\n产品A　{{Mixed 1}} 为主参考。\n"
                     "{{Mixed 2}} 为同款局部补充参考。\n【场景】\n{{Mixed 3}} 控制背景。\n"
                     "【镜头】\n[0–1秒]\n手托住产品A。\n画外女声“看这件。”\n"
                     "[1–3秒]\n手指抽出，肩带回贴。\n台词：角色「甲」｜画内口播｜“再看这里。”\n"
                     "【负面提示词】\n无文字。")
        self.baseline.write_bytes(self.text.encode())
        files = []
        for name in ("main", "close", "scene"):
            (self.root/name).write_bytes(name.encode())
            files.append({"file":name, "sha256":digest(name.encode())})
        self.cfg = dict(base="base.txt", base_sha256=digest(self.text.encode()),
                        media=files, dialogue=[["看这件。", "再看这里。"], ["再看这里。", "换个角度看。"]])
        files[0].update(sha256=digest(b"old"), target_sha256=digest(b"main"))
        self.expected = self.text.replace("再看这里。", "换个角度看。").replace("看这件。", "再看这里。")

    def snapshot(self):
        self.job.write_text(json.dumps(self.cfg), encoding="utf8")
        return self.job

    def test_simultaneous_changes_preserve_speaker_and_camera(self):
        res = reuse(self.snapshot(), candidate=self.expected)
        self.assertEqual(res["changed_slots"], [1])
        self.assertTrue(res["compared"])
        self.assertEqual(res["prompt"], self.expected)
        self.assertEqual(self.baseline.read_bytes(), self.text.encode())

    def test_protect_untouched_images(self):
        for i in range(3):
            with self.subTest(slot=i+1):
                f = self.root/self.cfg["media"][i]["file"]
                b = f.read_bytes()
                f.write_bytes(b"old")
                with self.assertRaisesRegex(ValueError, "实际文件"):
                    reuse(self.snapshot())
                f.write_bytes(b)
        self.cfg["media"][2]["target_sha256"] = digest(b"other")
        with self.assertRaisesRegex(ValueError, "不属于商品"):
            reuse(self.snapshot())

    def test_extra_changes_rejected(self):
        for before, after in [("抽出","不抽出"), ("回贴","回贴，镜头推进"), ("1–3","1–2"),
                              ("女声","男声"), ("「甲」","「乙」"), ("换个角度看。","换个角度看！")]:
            with self.subTest(edit=after), self.assertRaisesRegex(ValueError, "交付稿"):
                reuse(self.snapshot(), candidate=self.expected.replace(before, after))

    def test_unexpected_base_or_text_rejected(self):
        for pair in [["甲","乙"], ["手托住产品A。","加个镜头"], ["看这件。","看这件藕粉色的。"],
                     ["看这件。","看这件。"+chr(10)+"推近"], ["看这件。","{{Mixed 2}}"]]:
            self.cfg["dialogue"] = [pair]
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                reuse(self.snapshot())
        self.baseline.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "底稿摘要"):
            reuse(self.snapshot())

    def test_repeated_line_needs_beat(self):
        text = self.text.replace("再看这里。", "看这件。")
        swap = api["replace_dialogue"]
        with self.assertRaises(ValueError):
            swap(text, [["看这件。", "看这里。"]])
        result = swap(text, [["看这件。", "看这里。", 2]])
        self.assertEqual(result, self.text.replace("再看这里。","看这里。"))

    def test_batch_rechecks_reuse_and_evidence(self):
        fx = ROOT / "tests/fixtures/review"
        raw = (fx/"prompt.txt").read_bytes()
        self.baseline.write_bytes(raw)
        self.cfg.update(base_sha256=digest(raw),dialogue=[],media=self.cfg["media"][:2])
        self.snapshot()
        (self.root/"plan.json").write_bytes((fx/"plan.json").read_bytes())
        (self.root/"candidate.txt").write_bytes(raw)
        job = dict(id="batch",goal="prompt",prompt="candidate.txt",plan="plan.json",reuse="reuse.json")
        before = api["evaluate"](job,self.root)
        self.assertEqual(before["status"],"pending")
        self.cfg["media"][0]["sha256"] = digest(b"previous")
        self.snapshot()
        self.assertNotEqual(api["evaluate"](job,self.root)["signature"], before["signature"])
        (self.root/"candidate.txt").write_bytes(raw.replace("停稳".encode(),"停稳又推进".encode()))
        self.assertEqual(api["review_jobs"](job,self.root)["items"][0]["status"],"failed")

    def test_cli_readback_and_nonzero_on_mismatch(self):
        cmd = [sys.executable,"-B","-X","utf8",str(REVIEW),"--reuse",str(self.snapshot())]
        result = subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
        self.assertEqual(json.loads(result.stdout)["prompt"], self.expected)
        bad = subprocess.run(cmd+["--compare",str(self.baseline)],capture_output=True)
        self.assertEqual(bad.returncode,2)
        self.assertEqual(bad.stdout,b"")


if __name__ == "__main__":
    unittest.main()
