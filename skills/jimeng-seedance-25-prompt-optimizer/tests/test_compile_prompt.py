"""Check asset replacement boundaries and reject unsafe/ambiguous prompt bundles."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("compile_prompt", ROOT / "scripts/compile_prompt.py")
compiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compiler)


class CompileTests(unittest.TestCase):
    def setUp(self):
        self.data = compiler.read_json(ROOT / "assets/examples/modular-demo.json")

    def ids(self, result):
        return {m["id"] for m in result["reference_manifest"]}

    def test_swap_product_removes_old_sku_without_changing_other_assets(self):
        result = compiler.compile_bundle(self.data, overrides=["product.hero=bag-b"])
        self.assertIn("产品A　{{Mixed ", result["prompt"])
        self.assertNotIn("示例黑色箱包", result["prompt"])
        self.assertNotIn("示例白色杯具", result["prompt"])
        self.assertNotIn("单侧弧形把手", result["prompt"])
        self.assertFalse({"cup-front", "cup-detail"} & self.ids(result))
        self.assertTrue({"bag-front", "bag-detail", "person-face", "person-body", "look-front", "studio"} <= self.ids(result))
        self.assertEqual(self.data["selection"]["products"]["hero"], "cup-a")

    def test_character_face_and_body_swap_together_while_clothing_stays(self):
        result = compiler.compile_bundle(self.data, overrides=["character.lead=person-b"])
        self.assertIn("方圆脸", result["prompt"])
        self.assertIn("中等身量", result["prompt"])
        self.assertIn("示例米色衬衫", result["prompt"])
        self.assertNotIn("示例模特甲", result["prompt"])
        self.assertFalse({"person-face", "person-body"} & self.ids(result))

    def test_clothing_and_scene_can_be_text_without_changing_person(self):
        result = compiler.compile_bundle(self.data, overrides=["garment.look=look-b", "scene.location=studio-b"])
        self.assertIn("示例模特甲", result["prompt"])
        self.assertIn("灰色圆领长袖", result["prompt"])
        self.assertIn("右侧通道留空", result["prompt"])
        self.assertFalse({"look-front", "studio"} & self.ids(result))

    def test_two_products_keep_their_own_multi_image_groups(self):
        result = compiler.compile_bundle(self.data, overrides=["product.companion=bag-b"])
        self.assertIn("产品A　{{Mixed ", result["prompt"])
        self.assertNotIn("示例白色杯具", result["prompt"])
        self.assertIn("产品B　{{Mixed ", result["prompt"])
        self.assertNotIn("示例黑色箱包", result["prompt"])
        ownership = {m["id"]: {u["asset_id"] for u in m["uses"]} for m in result["reference_manifest"]}
        self.assertEqual(ownership["cup-detail"], {"cup-a"})
        self.assertEqual(ownership["bag-detail"], {"bag-b"})

    def test_product_linked_clothing_inherits_product_images_and_binding(self):
        result = compiler.compile_bundle(self.data, overrides=["garment.look=look-c"])
        self.assertIn("产品B　{{Mixed ", result["prompt"])
        self.assertNotIn("示例蓝色外套商品", result["prompt"])
        self.assertIn("款式与素材沿用产品", result["prompt"])
        self.assertTrue({"jacket-front", "jacket-back"} <= self.ids(result))
        self.assertNotIn("look-front", self.ids(result))

    def test_product_catalog_details_stay_in_library_while_images_reach_prompt(self):
        product = self.data["assets"]["products"][0]
        product["description"] = "只供商品库审核的描述，不应重复进正文"
        product["attributes"]["material"] = "只供商品库审核的材料说明"
        before = copy.deepcopy(self.data)
        result = compiler.compile_bundle(self.data)
        self.assertNotIn(product["description"], result["prompt"])
        self.assertNotIn(product["attributes"]["material"], result["prompt"])
        self.assertIn("产品A　{{Mixed ", result["prompt"])
        self.assertNotIn("示例白色杯具", result["prompt"])
        self.assertTrue({"cup-front", "cup-detail"} <= self.ids(result))
        self.assertIn("正面", result["prompt"])
        self.assertEqual(self.data, before)

    def test_models_share_directing_and_assets_but_map_real_platform_parameters(self):
        wan = compiler.compile_bundle(self.data)
        seed = compiler.compile_bundle(self.data, target="seedance2.5")
        self.assertEqual(wan["settings"]["model"], "wanx3.0")
        self.assertEqual(seed["settings"]["model"], "star-video2.5")
        self.assertEqual(wan["settings"]["resolution"], "720P")
        self.assertEqual(seed["settings"]["resolution"], "720p")
        self.assertEqual(wan["reference_manifest"], seed["reference_manifest"])
        self.assertEqual(wan["prompt"].replace("Wan 3.0", "Seedance 2.5").replace("720P", "720p"), seed["prompt"])

    def test_node_binding_is_complete_and_not_claimed_live_verified(self):
        plan = compiler.compile_bundle(self.data)
        mapping = {m["id"]: "i-fixture-" + m["id"] for m in plan["reference_manifest"]}
        result = compiler.compile_bundle(self.data, node_map=mapping)
        self.assertEqual(result["prompt"], plan["prompt"])
        self.assertIn("{{Mixed 1}}", result["prompt"])
        self.assertNotIn("{{Node", result["prompt"])
        self.assertIn("{{Node i-fixture-person-face}}", result["cli_prompt"])
        self.assertNotIn("{{Mixed", result["cli_prompt"])
        self.assertIsNone(plan["cli_prompt"])
        self.assertEqual(set(result["required_upstream_nodes"]), set(mapping.values()))
        self.assertFalse(result["live_connections_verified"])
        self.assertEqual(plan["binding_status"], "unbound")
        with self.assertRaisesRegex(ValueError, "节点 key"):
            compiler.compile_bundle(self.data, node_map={})
        mapping["person-body"] = mapping["person-face"]
        with self.assertRaisesRegex(ValueError, "同一节点"):
            compiler.compile_bundle(self.data, node_map=mapping)

    def test_product_without_images_fails_instead_of_hallucinating(self):
        self.data["assets"]["products"][0]["references"] = []
        with self.assertRaises(ValueError):
            compiler.compile_bundle(self.data)

    def test_face_only_reference_does_not_prove_body(self):
        self.data["assets"]["characters"][0]["references"] = self.data["assets"]["characters"][0]["references"][:1]
        with self.assertRaisesRegex(ValueError, "身材"):
            compiler.compile_bundle(self.data)

    def test_missing_media_and_cross_module_scopes_fail(self):
        data = copy.deepcopy(self.data)
        data["media"] = data["media"][1:]
        with self.assertRaisesRegex(ValueError, "未登记"):
            compiler.compile_bundle(data)
        self.data["assets"]["garments"][0]["references"][0]["scope"] = ["face"]
        with self.assertRaisesRegex(ValueError, "职责越界"):
            compiler.compile_bundle(self.data)

    def test_reference_capacity_is_selected_only_and_never_silently_truncated(self):
        self.assertEqual(len(compiler.compile_bundle(self.data)["reference_manifest"]), 6)
        product = self.data["assets"]["products"][0]
        for i in range(5):
            mid = "extra-" + str(i)
            self.data["media"].append({"id": mid, "source": "fixtures/" + mid + ".png"})
            product["references"].append({"media_id": mid, "scope": ["detail"], "role": "detail"})
        with self.assertRaisesRegex(ValueError, "图片上限 10"):
            compiler.compile_bundle(self.data)
        self.assertEqual(len(compiler.compile_bundle(self.data, "seedance2.5")["reference_manifest"]), 11)

    def test_pure_text_without_products_does_not_require_fake_references(self):
        self.data["selection"]["products"] = {}
        self.data["shots"] = [{"start": 0, "end": 12, "position": "{{character.lead}}站在展示台后。", "composition": "人物位于画面中部，半身可见。", "action": "{{character.lead}}自然转身。", "camera": "固定观察。"}]
        result = compiler.compile_bundle(self.data, overrides=["character.lead=person-b", "garment.look=look-b", "scene.location=studio-b"])
        self.assertEqual(result["settings"]["modeType"], "text2video")
        self.assertEqual(result["reference_manifest"], [])
        self.assertEqual(result["binding_status"], "not_needed")

    def test_three_seconds_is_valid_for_wan_but_not_seedance_standard_mode(self):
        self.data["task"]["duration_seconds"] = 3
        self.data["shots"] = [{"start": 0, "end": 3, "position": "{{product.hero}}位于展示台中部。", "composition": "商品近景，保留完整轮廓。", "action": "观察{{product.hero}}。", "camera": "固定观察。"}]
        self.assertEqual(compiler.compile_bundle(self.data)["settings"]["duration"], 3)
        with self.assertRaisesRegex(ValueError, "标准时长"):
            compiler.compile_bundle(self.data, "seedance2.5")

    def test_stale_slots_timeline_overlap_and_sound_conflict_fail(self):
        for field, value, message in [("action", "{{product.old_sku}}", "未绑定"), ("camera", "{{unknown.field}}", "占位符")]:
            data = copy.deepcopy(self.data)
            data["shots"][0][field] = value
            with self.assertRaisesRegex(ValueError, message):
                compiler.compile_bundle(data)
        self.data["shots"][1]["start"] = 4
        with self.assertRaisesRegex(ValueError, "不重叠"):
            compiler.compile_bundle(self.data)
        self.data["shots"][1]["start"] = 5
        self.data["task"]["generate_audio"] = False
        with self.assertRaisesRegex(ValueError, "关闭音频"):
            compiler.compile_bundle(self.data)

    def test_cli_rejects_invalid_input_without_writing_a_bundle(self):
        self.data["assets"]["products"][0]["references"] = []
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / "input.json", Path(directory) / "output.json"
            source.write_text(json.dumps(self.data), encoding="utf-8")
            result = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts/compile_prompt.py"),
                                     str(source), "--output", str(output)], capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, 2)
            self.assertFalse(output.exists())
            self.assertNotIn("Traceback", result.stderr)

    def test_spatial_composition_action_and_speaker_delivery_survive_compilation(self):
        shot = self.data["shots"][0]
        shot["position"] = "{{character.lead}}位于展示台后侧，{{product.hero}}在她右手前方。"
        shot["composition"] = "人物在画面左侧，前景商品清楚，人物的手与商品同时可见。"
        shot["dialogue"] = [{"speaker": "lead", "text": "看这里，细节就在这一侧。", "delivery": "平静亲切，前半句轻声引导，后半句自然放慢。"}]
        result = compiler.compile_bundle(self.data)
        for text in ["展示台后侧", "她右手前方", shot["composition"], shot["dialogue"][0]["text"], shot["dialogue"][0]["delivery"]]:
            self.assertIn(text, result["prompt"])
        self.assertIn("角色「示例模特甲」", result["prompt"])
        self.assertNotIn("{{character.lead}}", result["prompt"])

    def test_missing_composition_position_or_dialogue_delivery_is_rejected(self):
        for field in ("composition", "position"):
            data = copy.deepcopy(self.data)
            del data["shots"][0][field]
            with self.assertRaises(ValueError):
                compiler.compile_bundle(data)
        self.data["shots"][0]["dialogue"] = [{"speaker": "lead", "text": "看看这个细节。"}]
        with self.assertRaises(ValueError):
            compiler.compile_bundle(self.data)

    def test_product_paragraphs_follow_confirmed_roles_without_phantom_images(self):
        for roles in (("primary",), ("primary", "views"), ("primary", "detail"), ("primary", "views", "detail")):
            with self.subTest(roles=roles):
                data = copy.deepcopy(self.data)
                product = data["assets"]["products"][0]
                product["reference_template"] = "bra"
                product["references"] = []
                for i, role in enumerate(roles):
                    mid = "bra-" + str(i)
                    data["media"].append({"id": mid, "source": "examples-only/" + mid + ".png"})
                    product["references"].append({"media_id": mid, "role": role, "scope": ["detail"], "view_label": "三视图"})
                result = compiler.compile_bundle(data)
                block = result["prompt"].split("【产品】\n")[1].split("【场景】")[0]
                self.assertEqual(block.count("{{Mixed "), len(roles))
                self.assertEqual("为同款产品的三视图补充参考" in block, "views" in roles)
                self.assertEqual("局部细节补充参考" in block, "detail" in roles)
                self.assertIn("杯型、肩带", block)
        generic = compiler.compile_bundle(self.data)["prompt"].split("【产品】\n")[1].split("【场景】")[0]
        self.assertNotIn("肩带", generic)
        self.assertNotIn("蝴蝶结", generic)

    def test_ambiguous_product_primary_or_duplicate_image_is_rejected(self):
        refs = self.data["assets"]["products"][0]["references"]
        refs[1]["role"] = "primary"
        with self.assertRaisesRegex(ValueError, "一张主参考"):
            compiler.compile_bundle(self.data)
        refs[1]["role"] = "detail"
        refs[1]["media_id"] = refs[0]["media_id"]
        with self.assertRaisesRegex(ValueError, "一张图只登记一次"):
            compiler.compile_bundle(self.data)

    def test_motion_video_precedes_product_images_in_global_mixed_order(self):
        data = compiler.read_json(ROOT / "assets/examples/motion-three-presenters.json")
        result = compiler.compile_bundle(data)
        self.assertEqual([m["id"] for m in result["reference_manifest"]], ["motion", "front", "views"])
        self.assertIn("{{Mixed 1}} 仅负责动作", result["prompt"])
        self.assertIn("{{Mixed 2}} 为产品正面主参考", result["prompt"])
        self.assertIn("{{Mixed 3}} 为同款产品的三视图补充参考", result["prompt"])
        self.assertIn("不继承灰阶", result["prompt"])

    def test_explicit_input_order_preserves_unused_connected_material_offsets(self):
        plan = compiler.compile_bundle(self.data)
        self.assertEqual(plan["reference_order_status"], "planned")
        self.data["input_order"] = ["bag-front"] + [m["id"] for m in plan["reference_manifest"]]
        result = compiler.compile_bundle(self.data)
        self.assertEqual(result["reference_order_status"], "declared")
        self.assertEqual(result["reference_manifest"][0]["uses"], [])
        self.assertIn("{{Mixed 2}}（五官", result["prompt"])
        self.assertNotIn("{{Mixed 1}}", result["prompt"])
        self.data["input_order"].remove("cup-front")
        with self.assertRaisesRegex(ValueError, "接入顺序缺少"):
            compiler.compile_bundle(self.data)
        self.data["input_order"].append("unknown-media")
        with self.assertRaisesRegex(ValueError, "未登记素材"):
            compiler.compile_bundle(self.data)

    def test_face_only_reference_with_text_body_and_text_dress_is_valid(self):
        data = compiler.read_json(ROOT / "assets/examples/single-take-shopping.json")
        result = compiler.compile_bundle(data)
        self.assertEqual(len(result["reference_manifest"]), 4)
        self.assertIn(data["assets"]["characters"][0]["body"].rstrip("。"), result["prompt"])
        self.assertIn("白色小立领长袖", result["prompt"])
        self.assertIn("不继承图中服装", result["prompt"])
        clothing = result["prompt"].split("【服装_A】")[1].split("【镜头】")[0]
        self.assertNotIn("{{Mixed", clothing)

    def test_offscreen_speaker_preserves_dialogue_without_face_or_body(self):
        data = compiler.read_json(ROOT / "assets/examples/single-take-shopping.json")
        result = compiler.compile_bundle(data)
        self.assertIn("仅在镜头外发声，不出镜", result["prompt"])
        self.assertIn("角色「丈夫」｜画外现场声", result["prompt"])
        self.assertNotIn("【服装_B】", result["prompt"])
        for shot in data["shots"]:
            for line in shot.get("dialogue", []):
                self.assertIn(line["text"], result["prompt"])
        data["shots"][0]["dialogue"][0]["voice_type"] = "onscreen"
        with self.assertRaisesRegex(ValueError, "仅声音角色"):
            compiler.compile_bundle(data)

    def test_offscreen_speaker_cannot_wear_clothes_or_hold_samples(self):
        for relation in ("wearing", "holders"):
            data = compiler.read_json(ROOT / "assets/examples/single-take-shopping.json")
            if relation == "wearing":
                data["wearing"]["voice"] = "look"
            else:
                data["presentations"][0]["holders"] = {"voice": 1}
            with self.subTest(relation=relation), self.assertRaises(ValueError):
                compiler.compile_bundle(data)

    def test_same_sku_can_have_three_physical_samples_and_two_reference_images(self):
        data = compiler.read_json(ROOT / "assets/examples/motion-three-presenters.json")
        result = compiler.compile_bundle(data)
        self.assertEqual(sum(m["kind"] == "image" for m in result["reference_manifest"]), 2)
        self.assertIn("共3件", result["prompt"])
        for role in ("A", "B", "C"):
            self.assertIn("【人物_" + role + "】", result["prompt"])
            self.assertIn("【服装_" + role + "】", result["prompt"])
        data["presentations"][0]["quantity"] = 1
        with self.assertRaisesRegex(ValueError, "件数之和"):
            compiler.compile_bundle(data)

    def test_single_take_uses_continuous_beats_and_preserves_hand_sequence(self):
        data = compiler.read_json(ROOT / "assets/examples/single-take-shopping.json")
        result = compiler.compile_bundle(data)
        self.assertIn("连续节拍 0–4秒", result["prompt"])
        self.assertNotIn("[镜头1", result["prompt"])
        self.assertIn("右手持续承重", result["prompt"])
        self.assertIn("左手先释放再指向", result["prompt"])

    def test_overview_stays_brief_while_details_and_short_negatives_survive(self):
        result = compiler.compile_bundle(self.data)
        overview = [line for line in result["prompt"].split("【产品】")[0].splitlines() if line.strip()]
        self.assertEqual(len(overview), 3)
        self.assertNotIn(self.data["task"]["title"], result["prompt"])
        self.assertIn(self.data["task"]["visual_style"], result["prompt"])
        self.assertIn(self.data["task"]["audio"], result["prompt"])
        self.assertEqual(result["prompt"].split("【负面提示词】\n")[1].splitlines(), self.data["task"]["negative"])

    def test_mixed_media_capacity_checks_kind_and_total_without_dropping(self):
        for kind, count, message in (("video", 6, "视频上限 5"), ("audio", 6, "音频上限 5")):
            data = copy.deepcopy(self.data)
            for i in range(count):
                mid = kind + "-" + str(i)
                data["media"].append({"id": mid, "source": "examples-only/" + mid, "kind": kind})
                data.setdefault("other_references", []).append({"media_id": mid, "scope": ["voice" if kind == "audio" else "motion"], "note": "仅参考指定职责。"})
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, message):
                compiler.compile_bundle(data)
            self.assertEqual(len(compiler.compile_bundle(data, "seedance2.5")["reference_manifest"]), 6 + count)
        # Declared inputs count even when unused; check Seedance's full 30+10+10 boundary.
        data = copy.deepcopy(self.data)
        active_ids = self.ids(compiler.compile_bundle(self.data))
        for kind, count in (("image", 24), ("video", 10), ("audio", 10)):
            for i in range(count):
                data["media"].append({"id": kind + str(i), "source": "examples-only/unused", "kind": kind})
        data["input_order"] = [m["id"] for m in data["media"] if m["id"] in active_ids or m["id"].startswith(("image", "video", "audio"))]
        self.assertEqual(len(compiler.compile_bundle(data, "seedance2.5")["reference_manifest"]), 50)
        data["media"].append({"id": "overflow", "source": "examples-only/overflow", "kind": "image"})
        data["input_order"].append("overflow")
        with self.assertRaisesRegex(ValueError, "图片上限 30"):
            compiler.compile_bundle(data, "seedance2.5")

    def test_video_is_execution_reference_and_cannot_impersonate_product_image(self):
        self.data["media"][2]["kind"] = "video"
        with self.assertRaisesRegex(ValueError, "外观资产只能绑定图片"):
            compiler.compile_bundle(self.data)


if __name__ == "__main__":
    unittest.main()
