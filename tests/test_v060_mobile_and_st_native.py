"""Verification tests for v0.6.0 mobile APK updater, Guided Generations, Prompt Inspector, and ST preset import."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.llm_api import build_chat_messages, build_prompt_inspection
from core.models import parse_st_preset_json
from core.session import TavernStore
from core.updater import _pick_release_apk_asset, apply_hot_update, check_for_updates


class TestV060MobileAndStNative(unittest.TestCase):
    def test_android_apk_asset_picker_and_hot_update_guard(self) -> None:
        release = {
            "tag_name": "v0.6.0",
            "name": "AGY-Tavern v0.6.0",
            "body": "Release notes",
            "html_url": "https://github.com/qq836629074/AGY-Tavern/releases/tag/v0.6.0",
            "assets": [
                {
                    "name": "AGY-Tavern_v0.6.0_Windows.zip",
                    "browser_download_url": "https://github.com/qq836629074/AGY-Tavern/releases/download/v0.6.0/AGY-Tavern_v0.6.0_Windows.zip",
                    "size": 1300000,
                },
                {
                    "name": "AGY-Tavern_v0.6.0_Android.apk",
                    "browser_download_url": "https://github.com/qq836629074/AGY-Tavern/releases/download/v0.6.0/AGY-Tavern_v0.6.0_Android.apk",
                    "size": 24000000,
                },
            ],
        }
        apk_name, apk_url, apk_size = _pick_release_apk_asset(release)
        self.assertEqual(apk_name, "AGY-Tavern_v0.6.0_Android.apk")
        self.assertTrue(apk_url.endswith(".apk"))
        self.assertEqual(apk_size, 24000000)

        fake_resp = mock.MagicMock()
        fake_resp.read.return_value = json.dumps(release).encode("utf-8")
        fake_resp.__enter__.return_value = fake_resp
        with mock.patch("urllib.request.urlopen", return_value=fake_resp):
            chk = check_for_updates(current_version="0.5.1")
        self.assertTrue(chk["ok"])
        self.assertTrue(chk["has_update"])
        self.assertEqual(chk["apk_asset_name"], "AGY-Tavern_v0.6.0_Android.apk")
        self.assertTrue(len(chk["apk_mirror_urls"]) >= 2)

        with mock.patch("core.updater.is_android_runtime", return_value=True):
            with self.assertRaises(RuntimeError) as ctx:
                apply_hot_update(Path("."), download_url=release["assets"][0]["browser_download_url"])
        self.assertIn("APK", str(ctx.exception))

    def test_guided_generation_tail_only_preserves_prefix_cache_and_inspector(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TavernStore(Path(tmp))
            from core.models import normalize_character_card
            card = normalize_character_card({"name": "星见", "description": "咖啡馆老板娘", "first_mes": "欢迎光临。"}, card_id="xingjian")
            store._write_json(store.chars_dir / "xingjian.json", card)
            sess = store.start_session(char_id="xingjian")
            sid = sess.get("session_id") or sess["id"]
            prep = store.prepare_turn("我推门走进咖啡馆", session_id=sid)

            sys_plain, msgs_plain = build_chat_messages(prep, "我推门走进咖啡馆", guided_instruction="")
            sys_guided, msgs_guided = build_chat_messages(
                prep,
                "我推门走进咖啡馆",
                guided_instruction="让她微微挑眉并递来一杯热拿铁",
            )
            # Static system prompt & prior history MUST remain 100% byte-identical for Prefix Caching!
            self.assertEqual(sys_plain, sys_guided)
            self.assertEqual(msgs_plain[:-1], msgs_guided[:-1])
            self.assertIn("让她微微挑眉并递来一杯热拿铁", msgs_guided[-1]["content"])
            self.assertNotIn("让她微微挑眉并递来一杯热拿铁", sys_guided)

            insp = build_prompt_inspection(
                sys_guided,
                msgs_guided,
                prep=prep,
                usage_out={"prompt_tokens": 10000, "cached_tokens": 9800, "completion_tokens": 600},
                guided_instruction="让她微微挑眉并递来一杯热拿铁",
                model="deepseek-chat",
            )
            self.assertEqual(insp["cache_hit_pct"], 98.0)
            self.assertEqual(insp["miss_tokens"], 200)
            self.assertEqual(insp["guided_instruction"], "让她微微挑眉并递来一杯热拿铁")
            self.assertGreater(insp["system_chars"], 0)
            self.assertGreater(insp["tail_chars"], 0)

    def test_st_preset_json_import_strips_ejs_and_scripts(self) -> None:
        raw_st = {
            "name": "ST Classic Novel.json",
            "temperature": 0.85,
            "top_p": 0.92,
            "min_p": 0.05,
            "frequency_penalty": 0.25,
            "presence_penalty": 0.15,
            "prompts": [
                {"identifier": "chatHistory", "name": "Chat History", "marker": True, "content": ""},
                {
                    "identifier": "main",
                    "name": "Main Prompt",
                    "role": "system",
                    "enabled": True,
                    "content": "You are a vivid novelist.<% if (true) { evil(); } %><script>alert(1)</script>",
                },
                {
                    "identifier": "style_1",
                    "name": "Prose Polish",
                    "role": "system",
                    "enabled": True,
                    "content": "Use natural dialogue and crisp sensory details.",
                },
                {
                    "identifier": "disabled_blk",
                    "name": "Disabled Block",
                    "role": "system",
                    "enabled": False,
                    "content": "SHOULD_NOT_APPEAR",
                },
            ],
            "prompt_order": [
                {
                    "character_id": 100001,
                    "order": [
                        {"identifier": "main", "enabled": True},
                        {"identifier": "style_1", "enabled": True},
                        {"identifier": "disabled_blk", "enabled": False},
                    ],
                }
            ],
            "regex_scripts": [
                {
                    "scriptName": "Strip Think",
                    "findRegex": "/<debug>[\\s\\S]*?<\\/debug>/gi",
                    "replaceString": "<script>bad()</script>",
                    "placement": [2],
                    "disabled": False,
                }
            ],
        }
        pr = parse_st_preset_json(raw_st)
        self.assertEqual(pr["name"], "ST Classic Novel")
        self.assertIn("vivid novelist", pr["system_instructions"])
        self.assertNotIn("evil()", pr["system_instructions"])
        self.assertNotIn("<script>", pr["system_instructions"])
        self.assertIn("natural dialogue", pr["style_guidelines"])
        self.assertNotIn("SHOULD_NOT_APPEAR", pr["system_instructions"] + pr["style_guidelines"])
        self.assertEqual(pr["sampling"]["min_p"], 0.05)
        self.assertEqual(pr["sampling"]["frequency_penalty"], 0.25)
        self.assertEqual(len(pr["regex_scripts"]), 1)
        self.assertEqual(pr["regex_scripts"][0]["replaceString"], "")

    def test_one_sentence_quick_gen_scenario_and_character_auto_start(self) -> None:
        from core.llm_api import LLMApiManager
        from core.quick_gen import (
            build_agy_quick_gen_prompt,
            generate_ip_character,
            generate_ip_scenario,
        )

        agy_p = build_agy_quick_gen_prompt("scenario", "星穹铁道·匹诺康尼", auto_start=True)
        self.assertIn("匹诺康尼", agy_p)
        self.assertIn("开局", agy_p)

        with tempfile.TemporaryDirectory() as tmp:
            store = TavernStore(Path(tmp))
            api_mgr = LLMApiManager(store)
            api_mgr.save_profile(
                {
                    "id": "qg_prof",
                    "name": "QG Test",
                    "provider": "openai_compat",
                    "base_url": "https://api.example.com/v1",
                    "api_key": "sk-test",
                    "model": "test-model",
                },
                activate=True,
            )

            sc_resp = json.dumps(
                {
                    "name": "匹诺康尼·白日梦迷局",
                    "world": "崩坏：星穹铁道",
                    "summary": "踏入白日梦酒店追查钟表匠遗产。",
                    "world_rules": "忆质构筑的盛会之星，梦境中看似不会死亡却暗藏危机。",
                    "protagonist": {"name": "开拓者", "description": "手持星核的列车无名客。"},
                    "opening": "金色香槟塔折射出梦境的流光，你推开了白日梦酒店的大门。",
                    "initial_choices": ["A. 前往大堂办理入住", "B. 找知更鸟搭话", "C. 观察砂金的动向"],
                    "acts": [
                        {"id": "act1", "title": "第一幕 · 黄金的时刻", "goal": "结识流萤并探索梦境", "hints": "留意钟表小子"},
                        {"id": "act2", "title": "第二幕 · 梦境深处", "goal": "揭开遗产真相", "hints": "防备星期日"},
                    ],
                    "lore_entries": [
                        {"comment": "流萤", "keys": ["流萤", "萨姆"], "content": "渴望感受真实烟火的温柔少女。"}
                    ],
                },
                ensure_ascii=False,
            )
            with mock.patch("core.llm_api.stream_llm_completion", return_value=iter([sc_resp])):
                sc_res = generate_ip_scenario(store, "星穹铁道·匹诺康尼", auto_start=True)
            self.assertTrue(sc_res["ok"])
            self.assertEqual(sc_res["acts_count"], 2)
            self.assertTrue(sc_res["session_id"])
            self.assertIsNotNone(store.get_scenario(sc_res["scenario_id"]))
            self.assertIsNotNone(store.get_lorebook(sc_res["lorebook_id"]))

            ch_resp = json.dumps(
                {
                    "name": "芙莉莲",
                    "tags": ["葬送的芙莉莲", "精灵"],
                    "personality": "嗜睡淡然、念旧温柔",
                    "description": "活了千年的精灵魔法使，热衷收集奇怪民间魔法。",
                    "scenario": "与你在旅途小镇的酒馆相遇。",
                    "mes_example": "“只是区区十年而已。”",
                    "first_mes": "晨光洒进旅店窗台，芙莉莲还窝在被子里不肯起。",
                    "alternate_greetings": ["她在古董摊前对着一本变酸葡萄的魔导书两眼放光。", "篝火旁她轻声提起勇者辛美尔。"],
                    "initial_choices": ["A. 掀她被子", "B. 递上早饭"],
                    "lore_entries": [{"comment": "辛美尔", "keys": ["辛美尔", "勇者"], "content": "曾经同行的勇者。"}],
                },
                ensure_ascii=False,
            )
            with mock.patch("core.llm_api.stream_llm_completion", return_value=iter([ch_resp])):
                ch_res = generate_ip_character(store, "葬送的芙莉莲·芙莉莲", auto_start=True)
            self.assertTrue(ch_res["ok"])
            self.assertEqual(ch_res["greetings_count"], 3)
            self.assertTrue(ch_res["session_id"])
            saved_c = store.get_character(ch_res["character_id"])
            self.assertEqual(len(saved_c["alternate_greetings"]), 2)
            self.assertIn("character_book", saved_c)

    def test_full_backup_export_restore_and_zip_slip_guard(self) -> None:
        import io
        import zipfile
        from core.backup import export_full_backup_zip, restore_full_backup_zip

        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            s1 = TavernStore(Path(tmp1))
            (s1.chars_dir / "custom_hero.json").write_text('{"id":"custom_hero","name":"测试主角"}', encoding="utf-8")
            (s1.data_dir / "api_config.json").write_text('{"secret":"DO_NOT_LEAK"}', encoding="utf-8")

            fname, zbytes, counts = export_full_backup_zip(s1, include_secrets=False)
            self.assertTrue(fname.endswith(".zip"))
            self.assertGreaterEqual(counts["characters"], 1)
            with zipfile.ZipFile(io.BytesIO(zbytes), "r") as zf:
                names = zf.namelist()
                self.assertIn("data/characters/custom_hero.json", names)
                self.assertNotIn("data/api_config.json", names)

            s2 = TavernStore(Path(tmp2))
            res = restore_full_backup_zip(s2, zbytes)
            self.assertTrue(res["ok"])
            self.assertTrue((s2.chars_dir / "custom_hero.json").is_file())

            # Zip-slip malicious archive must be safely ignored / rejected
            bad_buf = io.BytesIO()
            with zipfile.ZipFile(bad_buf, "w") as zf:
                zf.writestr("data/../../evil.txt", "pwned")
            with self.assertRaises(ValueError):
                restore_full_backup_zip(s2, bad_buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
