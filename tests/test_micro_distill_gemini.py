"""Comprehensive verification suite for AGY-Tavern v0.6.0 Micro-Distill + Gemini patch."""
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

from core.direct_read import _save_lorebook_file, create_direct_read_world, micro_distill_act
from core.llm_api import (
    LLMApiManager,
    _build_stream_request,
    _update_usage_from_chunk,
    format_empty_response_reason,
)
from core.session import TavernStore


class TestV060Patch(unittest.TestCase):
    def test_gemini_safety_settings_in_payload(self) -> None:
        profile = {
            "provider": "gemini",
            "base_url": "https://generativelanguage.googleapis.com/v1beta",
            "api_key": "test-key",
            "model": "gemini-2.5-flash",
            "temperature": 0.7,
            "top_p": 0.95,
            "max_tokens": 4096,
        }
        req = _build_stream_request(profile, "sys prompt", [{"role": "user", "content": "hi"}])
        body = json.loads(req.data.decode("utf-8"))
        ss = body.get("safetySettings")
        self.assertIsInstance(ss, list)
        cats = {item["category"]: item["threshold"] for item in ss}
        for expected in (
            "HARM_CATEGORY_HARASSMENT",
            "HARM_CATEGORY_HATE_SPEECH",
            "HARM_CATEGORY_SEXUALLY_EXPLICIT",
            "HARM_CATEGORY_DANGEROUS_CONTENT",
            "HARM_CATEGORY_CIVIC_INTEGRITY",
        ):
            self.assertEqual(cats.get(expected), "BLOCK_NONE")

    def test_gemini_block_and_finish_reason_reporting(self) -> None:
        u1: dict = {}
        _update_usage_from_chunk("gemini", {"promptFeedback": {"blockReason": "SAFETY"}}, u1)
        msg1 = format_empty_response_reason(u1)
        self.assertIn("SAFETY", msg1)
        self.assertNotIn("模型返回了空内容", msg1)

        u2: dict = {}
        _update_usage_from_chunk("gemini", {"candidates": [{"finishReason": "RECITATION"}]}, u2)
        msg2 = format_empty_response_reason(u2)
        self.assertIn("RECITATION", msg2)

        u3: dict = {}
        _update_usage_from_chunk("gemini", {"candidates": [{"finishReason": "MAX_TOKENS"}]}, u3)
        msg3 = format_empty_response_reason(u3, thinking_chars=3200)
        self.assertIn("MAX_TOKENS", msg3)
        self.assertIn("3200", msg3)

    def test_direct_read_light_llm_and_micro_distill_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Prepare minimal novel fixture
            novel_dir = root / "data" / "novels" / "demo_novel"
            ch_dir = novel_dir / "chapters"
            ch_dir.mkdir(parents=True, exist_ok=True)
            ch1 = "第一章 夜雨客栈。林渊推开客栈木门，看见黑衣反派赵无极正逼问掌柜下落。林渊拔剑相助，城主府的密令随之浮出水面。" * 20
            ch2 = "第二章 断桥伏击。赵无极在断桥设下埋伏，城主府暗卫现身，神秘剑客苏晚晴出手解围，交出青铜令牌。" * 20
            (ch_dir / "0001.txt").write_text(ch1, encoding="utf-8")
            (ch_dir / "0002.txt").write_text(ch2, encoding="utf-8")
            (novel_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "id": "demo_novel",
                        "title": "夜雨剑录",
                        "chapters": [
                            {"index": 1, "title": "第1章 夜雨客栈", "chars": len(ch1)},
                            {"index": 2, "title": "第2章 断桥伏击", "chars": len(ch2)},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            store = TavernStore(root)
            api_mgr = LLMApiManager(store)
            api_mgr.save_profile(
                {
                    "id": "test_prof",
                    "name": "Test Prof",
                    "provider": "openai_compat",
                    "base_url": "https://api.example.com/v1",
                    "api_key": "sk-test",
                    "model": "test-model",
                },
                activate=True,
            )

            light_json = json.dumps(
                {
                    "book_anchor": "江湖悬疑武侠基调；主角林渊冷静重义；世界观严格遵循低武写实底线。",
                    "world_rules": "低武写实江湖，严禁凭空修仙。",
                    "core_cast_redlines": [{"name": "林渊", "keys": ["林渊"], "redline": "冷静重义"}],
                    "opening": "夜雨倾盆，客栈门扉被风吹开。",
                    "initial_choices": ["A. 拔剑", "B. 观望", "C. 询问掌柜"],
                },
                ensure_ascii=False,
            )

            with mock.patch("core.llm_api.stream_llm_completion", return_value=iter([light_json])):
                created = create_direct_read_world(
                    store,
                    "demo_novel",
                    target_chars_per_act=2000,
                    player_role="林渊",
                    use_light_llm=True,
                )

            self.assertEqual(created["mode"], "light_llm")
            self.assertTrue(0 < len(created["book_anchor"]) <= 500)
            disk_sc = store.get_scenario(created["scenario_id"])
            self.assertEqual(disk_sc["book_anchor"], created["book_anchor"])

            # Start a session on this scenario
            started = store.start_session(scenario_id=created["scenario_id"])
            sid = started.get("session_id") or started["id"]

            # Inject butterfly effect (villain Zhao Wuji already killed by player!)
            sess = store.get_session(sid)
            sess.setdefault("memory", {}).setdefault("facts", []).append("玩家在客栈提前击杀了反派赵无极")
            store.save_session(sess)

            # Seed an existing lore entry to test Upsert update (no duplicates) & title-only prompt
            lb_id = created["lorebook_id"]
            lb = store.get_lorebook(lb_id)
            lb["entries"].append(
                {
                    "uid": 2,
                    "comment": "林渊",
                    "keys": ["林渊"],
                    "content": "SECRET_FULL_BODY_SHOULD_NOT_BE_SENT_TO_MICRO_DISTILL",
                    "constant": False,
                    "enabled": True,
                    "order": 80,
                }
            )
            _save_lorebook_file(store, lb)

            captured_prompts: list[str] = []
            # Return tolerant JSON with markdown fence + trailing comma
            micro_resp = """```json
            {
              "act_patch": {
                "title": "第1幕·夜雨客栈（赵无极已死变线）",
                "goal": "追查城主府密令背后的真正幕后黑手",
                "key_beats": ["查验赵无极遗物", "掌柜吐露城主府线索", "暗卫悄然逼近"],
                "ending_condition": "获取青铜令牌并离开客栈",
                "butterfly_notes": "原著反派赵无极已死，改为由城主府暗卫接手追杀",
              },
              "lore_ops": [
                {"op": "update", "comment": "林渊", "keys": ["林渊", "林少侠"], "content": "已斩杀赵无极，掌握城主府密令线索。", "category": "char"},
                {"op": "add", "comment": "青铜令牌", "keys": ["青铜令牌", "城主府令牌"], "content": "城主府暗卫的通行信物。", "category": "item"},
              ],
            }
            ```"""

            def fake_stream(prof, sys_p, msgs):
                captured_prompts.append(msgs[0]["content"])
                return iter([micro_resp])

            with mock.patch("core.llm_api.stream_llm_completion", side_effect=fake_stream):
                res = micro_distill_act(store, sid)

            self.assertTrue(res["ok"])
            self.assertFalse(res["fallback"])
            self.assertTrue(res["persisted_scenario"])
            self.assertEqual(res["lore_ops_applied"]["added"], 1)
            self.assertEqual(res["lore_ops_applied"]["updated"], 1)

            # Verify prompt contained book_anchor, butterfly effect, title, but NOT old full body
            prompt_sent = captured_prompts[0]
            self.assertIn("江湖悬疑武侠基调", prompt_sent)
            self.assertIn("提前击杀了反派赵无极", prompt_sent)
            self.assertIn("林渊", prompt_sent)
            self.assertNotIn("SECRET_FULL_BODY_SHOULD_NOT_BE_SENT_TO_MICRO_DISTILL", prompt_sent)

            # Verify scenario persistence on disk (for NG+ / .agypack.zip)
            disk_sc2 = store.get_scenario(created["scenario_id"])
            act0 = disk_sc2["acts"][0]
            self.assertTrue(act0["micro_distilled"])
            self.assertEqual(len(act0["key_beats"]), 3)
            self.assertIn("赵无极已死", act0["butterfly_notes"])

            # Verify lorebook upsert: no duplicate 林渊, new entry constant=False
            lb2 = store.get_lorebook(lb_id)
            lin_entries = [e for e in lb2["entries"] if e.get("comment") == "林渊"]
            self.assertEqual(len(lin_entries), 1)
            self.assertFalse(lin_entries[0]["constant"])
            token_entries = [e for e in lb2["entries"] if e.get("comment") == "青铜令牌"]
            self.assertEqual(len(token_entries), 1)
            self.assertFalse(token_entries[0]["constant"])

            # Second call without force -> skipped
            res_skip = micro_distill_act(store, sid, force=False)
            self.assertTrue(res_skip["skipped"])

            # Force call with API timeout -> graceful silent fallback
            with mock.patch("core.llm_api.stream_llm_completion", side_effect=RuntimeError("timeout")):
                res_fb = micro_distill_act(store, sid, force=True)
            self.assertFalse(res_fb["ok"])
            self.assertTrue(res_fb["fallback"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
