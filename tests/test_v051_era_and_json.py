"""Unit tests for AGY-Tavern v0.5.1:
1. ERA / MVU / TavernHelper character card sanitization (`core/models.py`)
2. Tolerant long Chinese JSON self-healing for novel distillation (`core/novel_distill.py`)
"""

from __future__ import annotations

import unittest

from core.models import normalize_character_card, sanitize_st_script_text
from core.novel_distill import _loads_tolerant_json, extract_json_object


class TestEraCardSanitizer(unittest.TestCase):
    def test_sanitize_st_script_text_strips_blocks_and_unwraps_content(self) -> None:
        raw = (
            "<StartPageHere/>\n"
            "<VariableInsert>{\"hp\": 100}</VariableInsert>\n"
            "<style>.box{color:red;}</style>\n"
            "<content>夜雨敲打着玻璃窗，少女缓缓抬头。</content>\n"
            "<UpdateVariable>_.set('mood', 'calm')</UpdateVariable>\n"
            "<script>alert(1)</script>"
        )
        cleaned, stripped = sanitize_st_script_text(raw)
        self.assertEqual(cleaned, "夜雨敲打着玻璃窗，少女缓缓抬头。")
        self.assertGreater(stripped, 40)

    def test_normalize_era_card_purifies_greetings_and_disables_constant_var_rules(self) -> None:
        raw_card = {
            "spec": "chara_card_v2",
            "data": {
                "name": "类脑测试大卡",
                "first_mes": (
                    "<era_data>init=1</era_data>\n"
                    "<content>欢迎来到星海学园。</content>\n"
                    "<StatusPlaceHolderImpl/>"
                ),
                "alternate_greetings": [
                    "<VariableEdit>a=1</VariableEdit>第二开场白正文",
                    "干净的第三开场白",
                ],
                "extensions": {
                    "tavern_helper": {"enabled": True},
                },
                "character_book": {
                    "name": "大卡内嵌书",
                    "entries": [
                        {
                            "uid": 1,
                            "comment": "ERA 变量强制更新规则",
                            "keys": [],
                            "content": "每次回复末尾必须输出 <UpdateVariable> 并调用 _.set()",
                            "constant": True,
                            "enabled": True,
                        },
                        {
                            "uid": 2,
                            "comment": "星海学园世界观总纲",
                            "keys": ["星海学园"],
                            "content": "这是一座漂浮在轨道上的学园都市。",
                            "constant": True,
                            "enabled": True,
                        },
                        {
                            "uid": 3,
                            "comment": "普通变量说明（非常驻）",
                            "keys": ["属性"],
                            "content": "getvar('hp')",
                            "constant": False,
                            "enabled": True,
                        },
                    ],
                },
            },
        }
        card = normalize_character_card(raw_card)
        self.assertEqual(card["first_mes"], "欢迎来到星海学园。")
        self.assertEqual(card["alternate_greetings"][0], "第二开场白正文")
        self.assertEqual(card["alternate_greetings"][1], "干净的第三开场白")

        entries = card["character_book"]["entries"]
        self.assertFalse(entries[0]["enabled"])
        self.assertTrue(entries[0].get("_era_auto_disabled"))
        # Normal constant lore entry and non-constant entry remain enabled
        self.assertTrue(entries[1]["enabled"])
        self.assertTrue(entries[2]["enabled"])

        meta = card.get("era_sanitized")
        self.assertIsInstance(meta, dict)
        self.assertTrue(meta["detected"])
        self.assertTrue(meta["has_tavern_helper"])
        self.assertGreater(meta["stripped_first_mes_chars"], 20)
        self.assertEqual(meta["disabled_var_entries"], ["ERA 变量强制更新规则"])

    def test_normal_card_is_untouched(self) -> None:
        raw_card = {
            "spec": "chara_card_v2",
            "data": {
                "name": "普通少女卡",
                "first_mes": "早上好，今天天气真不错。",
                "character_book": {
                    "entries": [
                        {
                            "uid": 1,
                            "comment": "背景设定",
                            "keys": ["学园"],
                            "content": "普通日常背景。",
                            "constant": True,
                            "enabled": True,
                        }
                    ]
                },
            },
        }
        card = normalize_character_card(raw_card)
        self.assertEqual(card["first_mes"], "早上好，今天天气真不错。")
        self.assertNotIn("era_sanitized", card)
        self.assertTrue(card["character_book"]["entries"][0]["enabled"])


class TestDistillTolerantJson(unittest.TestCase):
    def test_unescaped_quotes_inside_chinese_dialogue(self) -> None:
        broken = """{
  "title": "江城文娱",
  "content": "林晚香轻轻挑眉："你真的以为"不想谈恋爱"能骗过我",说完转身离开。",
  "ok": true
}"""
        obj = _loads_tolerant_json(broken)
        self.assertEqual(obj["title"], "江城文娱")
        self.assertIn("不想谈恋爱", obj["content"])
        self.assertTrue(obj["ok"])

    def test_missing_commas_trailing_commas_and_raw_newlines(self) -> None:
        broken = """{
  "new_lore_entries": [
    {
      "comment": "林婉秋"
      "keys": ["林婉秋", "林总",]
      "content": "表面冷淡
实则重情重义"
      "constant": false
    }
    {
      "comment": "盛华工作室",
      "keys": ["盛华"],
      "content": "位于18层",
      "constant": false,
    },
  ]
  "summary_append": "完成工作室交付"
}"""
        obj = _loads_tolerant_json(broken)
        self.assertEqual(len(obj["new_lore_entries"]), 2)
        self.assertEqual(obj["new_lore_entries"][0]["comment"], "林婉秋")
        self.assertIn("实则重情重义", obj["new_lore_entries"][0]["content"])
        self.assertEqual(obj["summary_append"], "完成工作室交付")

    def test_extract_json_object_with_fences_and_malformed_inner(self) -> None:
        raw = (
            "以下是蒸馏结果：\n```json\n"
            '{"summary_append": "主角笑着说"没问题"并签下合约"\n "new_acts": []}\n'
            "```\n完毕。"
        )
        obj = extract_json_object(raw)
        self.assertIn("没问题", obj["summary_append"])
        self.assertEqual(obj["new_acts"], [])


if __name__ == "__main__":
    unittest.main()
