"""Behavioral regressions for product-only image locking and neutral template reuse."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "tests/fixtures/review"
scripts = ROOT / "scripts"
guard = runpy.run_path(str(scripts / "product_template.py"))
review = runpy.run_path(str(scripts / "review_delivery.py"))
compile_bundle = runpy.run_path(str(scripts / "compile_prompt.py"))["compile_bundle"]
check = guard["template_errors"]
load = review["load"]


class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.data = load(ROOT / "assets/examples/modular-demo.json")
        self.text = (DEMO / "prompt.txt").read_text(encoding="utf8")
        self.plan = load(DEMO / "plan.json")

    def test_catalog_can_change_without_prompt_edits(self):
        original = compile_bundle(self.data)
        changed = copy.deepcopy(self.data)
        p = changed["assets"]["products"][0]
        p.update(name="雨范2614象牙白",variant="cream",description="金色刺绣和叶片纹")
        p["references"][0]["note"] = "银白底版不应展开"
        p["attributes"]["color"] = "浅蜜桃粉"
        for m in changed["media"]:
            if m["id"]=="cup-front":
                m["source"]="changed-item-only.png"
        before = copy.deepcopy(changed)
        after = compile_bundle(changed)
        self.assertNotEqual(original["reference_manifest"],after["reference_manifest"])
        self.assertEqual(original["prompt"],after["prompt"])
        self.assertEqual(changed,before)

    def test_global_numbering_and_slot_identity_survive_reverse_order(self):
        self.data["selection"]["products"]["next"]="bag-b"
        self.data["shots"][1]["action"]="先放下{{product.next}}，右手再提起{{product.hero}}。"
        order=["person-body","bag-front","cup-detail","person-face","cup-front","bag-detail","studio","look-front"]
        self.data["input_order"]=order
        result=compile_bundle(self.data,node_map={k:"i-"+k for k in order})
        self.assertIn("产品A　{{Mixed 5}}",result["prompt"])
        self.assertIn("产品B　{{Mixed 2}}",result["prompt"])
        self.assertIn("产品A　{{Node i-cup-front}}",result["cli_prompt"])
        self.assertIn("产品B　{{Node i-bag-front}}",result["cli_prompt"])
        for prompt in (result["prompt"],result["cli_prompt"]):
            self.assertIn("先放下产品B，右手再提起产品A",prompt)
            self.assertNotIn("白色杯具",prompt)
            self.assertNotIn("黑色箱包",prompt)
        self.assertFalse(check(result["prompt"],{"B":2,"A":5}))
        self.assertTrue(check(result["prompt"],{"A":2,"B":5}))

    def test_identity_not_guessed_from_duplicate_catalog_name(self):
        products = self.data["assets"]["products"]
        products[1]["name"]=products[0]["name"]
        both = compile_bundle(self.data,overrides=["product.second=bag-b"])["prompt"]
        self.assertIn("产品B　",both)
        same = compile_bundle(self.data,overrides=["product.second=cup-a"])["prompt"]
        self.assertNotIn("产品B",same)
        self.assertEqual(same.count("产品A　"),1)

    def test_one_multi_view_item_three_holders(self):
        data = load(ROOT / "assets/examples/motion-three-presenters.json")
        p=compile_bundle(data)["prompt"]
        self.assertIn("产品A　{{Mixed 2}}",p)
        self.assertIn("{{Mixed 3}} 为同款产品",p)
        self.assertNotIn("产品B",p)
        self.assertIn("共3件",p)
        self.assertNotIn("同色",p)

    def test_linked_garment_uses_product_name_only(self):
        garment=self.data["assets"]["garments"][-1]
        garment.update(name="商品款蓝色外套")
        self.data["assets"]["products"][-1]["attributes"]["color"]="雾霾蓝"
        p=compile_bundle(self.data,overrides=["garment.look=look-c"])["prompt"]
        self.assertIn("款式与素材沿用产品B",p)
        self.assertNotIn("蓝色外套",p)
        self.assertNotIn("雾霾蓝",p)
        garment["description"]="浅蓝色，自然敞开穿着。"
        with self.assertRaisesRegex(ValueError,"同源服装"):
            compile_bundle(self.data,overrides=["garment.look=look-c"])

    def test_color_or_sku_in_metadata_that_reaches_model_is_rejected(self):
        for which in ["locks","view_label","negative","audio","camera","position","action","dialogue","camera_plan"]:
            with self.subTest(which=which):
                d=copy.deepcopy(self.data)
                p=d["assets"]["products"][0]
                example="手持产品A，露出银白刺绣。"
                if which=="locks":
                    p["locks"]=["象牙白，浅香槟金刺绣。"]
                elif which=="view_label":
                    p["references"][0]["view_label"]="蜜桃粉正面"
                elif which=="negative":
                    d["task"]["negative"].append("不能变成黑色。")
                elif which=="dialogue":
                    d["shots"][0]["dialogue"]=[{"speaker":"lead","text":"我选浅粉那件。","delivery":"轻声。"}]
                elif which in {"audio","camera_plan"}:
                    d["task"][which]=example
                else:
                    d["shots"][0][which]=example
                with self.assertRaisesRegex(ValueError,"模板检查"):
                    compile_bundle(d)

    def test_every_section_keeps_product_color_out(self):
        for section in ["总体描述","产品","场景","人物_A","服装_A","镜头","负面提示词"]:
            for phrase in ["产品A是象牙白。","她拿着浅蜜桃粉文胸。","银白色肩带。","雨范2614款。","产品A选用#ffeedd。"]:
                with self.subTest(section=section,phrase=phrase):
                    txt=self.text.replace("【镜头】","【"+section+"】\n"+phrase+"\n【镜头】")
                    self.assertTrue(check(txt))

    def test_keep_necessary_nonproduct_design(self):
        for phrase in ["白色衬衫、深灰半裙，人物A拿起产品A。","自然肤色，黑茶色头发，裸粉美甲。",
                       "从墨绿色木柜前走过，产品A放在浅灰色台面上。","暖白光照亮产品A。",
                       "产品B旁边是白色珍珠衣架。","手戴白色手套擦过玻璃，背后是产品A。",
                       "先扶肩，再将产品A的肩带挑起两次，抽指一次。","无配乐、字幕和旁白。"]:
            with self.subTest(phrase=phrase):
                p=self.text.replace("【镜头】","【镜头】\n"+phrase)
                self.assertEqual(check(p),[])

    def test_color_names_in_negatives_dialogue_and_under_alias(self):
        for s in ["先象牙白，后浅粉。","先深后浅。","全片只展示粉色和米白色两件。","台词“这个粉色真好看”","产品A浅粉，产品B深蓝。","不要换成粉色。","外侧刺绣为香槟金。","不混淆深色款和浅色款。",
                  "产品A是红色衬衫。","产品B采用米白色。","产品A的杯面是粉色。","产品B是ivory。",
                  "这件是蜜桃粉。","浅粉那件放后面。","产品A和产品B不得串色。","产品A是奶油白。","白色的产品B。"]:
            with self.subTest(s=s):
                self.assertTrue(check(self.text.replace("【镜头】","【镜头】\n"+s)))

    def test_undeclared_alias_or_unscoped_product_number_is_rejected(self):
        for before,after in [("产品A　","产品B　"),("产品A　","样品甲　"),("产品B　","第二件　"),
                 ("只有产品A","只有产品C"),("只有产品A","只有{{Mixed 1}}"),("产品A　","")]:
            with self.subTest(after=after):
                self.assertTrue(check(self.text.replace(before,after)))

    def test_product_supplement_must_stay_in_its_group(self):
        good=self.text.replace("【场景】","{{Mixed 3}} 为产品B的补充参考。\n【场景】")
        self.assertFalse(check(good))
        self.assertTrue(check(good.replace("只有产品A","只有{{Mixed 3}}")))
        self.assertTrue(check(good.replace("为产品B的补充参考","为产品B的水雾丁香色参考")))

    def test_body_cannot_fall_back_to_bare_letters(self):
        start,shots=self.text.split("【镜头】")
        txt=start+"【镜头】"+shots.replace("产品A","A").replace("产品B","B")
        self.assertTrue(any("镜头未使用" in x for x in review["check_prompt"](txt,self.plan)))

    def test_beat_loses_product_identity(self):
        d=copy.deepcopy(self.plan)
        d["beats"][0].pop("sequence")
        txt=self.text.replace("近处产品B","近处那件").replace("产品B被","它被")
        self.assertTrue(any("代号" in x for x in review["check_prompt"](txt,d)))

    def test_appearance_not_reintroduced_via_optional_slot(self):
        draft={"slots":[{"position":0,"label":"产品A正面图","type":"image"},
                        {"position":1,"label":"场景参考","type":"image","emptyText":"浅灰色台面"}]}
        self.assertFalse(review["check_draft"](draft,{"A":1}))
        draft["slots"][1]["filledText"]="台面展示象牙白的产品A。"
        self.assertTrue(review["check_draft"](draft,{"A":1}))
        draft["slots"][1].pop("filledText")
        draft["slots"][0]["label"]="产品B正面图"
        self.assertTrue(review["check_draft"](draft,{"A":1}))

    def test_standalone_guard_returns_nonzero_and_never_rewrites(self):
        with tempfile.TemporaryDirectory() as root:
            f=Path(root)/"template.txt"
            for code,txt in [(0,self.text),(2,self.text.replace("产品A　","样品甲　")),(2,"")]:
                f.write_bytes(txt.encode())
                p=subprocess.run([sys.executable,"-B","-X","utf8",str(scripts/"product_template.py"),str(f)],
                                 capture_output=True,encoding="utf8")
                self.assertEqual(p.returncode,code,p.stderr)
                self.assertEqual(f.read_bytes(),txt.encode())

if __name__=="__main__":
    unittest.main()
