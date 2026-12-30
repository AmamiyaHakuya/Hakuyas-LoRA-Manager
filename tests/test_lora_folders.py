"""Tests for the LoRA category-folder features (create / delete / batch move / download target folder)."""
from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_lora_manager_api as base  # noqa: E402  (reuses its stubbed module loader)

api = base._load_manager_api() if hasattr(base, "_load_manager_api") else base.manager_api


class FolderFeatureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "loras")
        self.root2 = os.path.join(self.tmp.name, "loras2")
        os.makedirs(os.path.join(self.root, "Anima Lora", "风格"))
        os.makedirs(self.root2)
        self.lora = os.path.join(self.root, "Anima Lora", "风格", "style_a.safetensors")
        Path(self.lora).write_bytes(b"\x00" * 32)
        Path(os.path.splitext(self.lora)[0] + ".png").write_bytes(b"png")
        Path(os.path.splitext(self.lora)[0] + ".json").write_text('{"name": "style a"}', encoding="utf-8")
        self._orig = api._roots_for_kind
        api._roots_for_kind = lambda kind: [self.root, self.root2] if kind == "loras" else self._orig(kind)
        api._LIBRARY_INDEX.invalidate()

    def tearDown(self):
        api._roots_for_kind = self._orig
        api._LIBRARY_INDEX.invalidate()
        self.tmp.cleanup()

    def test_safe_folder_path(self):
        self.assertEqual(api._safe_folder_path("SDXL\\角色/../ x? "), "SDXL/角色/x")
        self.assertEqual(api._safe_folder_path(""), "")
        with self.assertRaises(ValueError):
            api._safe_folder_path("/".join("abcdefghij"))

    def test_create_lists_empty_folder_and_delete(self):
        result = api._create_library_folder("", "SDXL/角色")
        self.assertEqual(result["path"], "SDXL/角色")
        self.assertTrue(os.path.isdir(os.path.join(self.root, "SDXL", "角色")))
        folders = {item["path"] for item in api._scan_library_folders("loras")}
        self.assertIn("SDXL", folders)
        self.assertIn("SDXL/角色", folders)
        self.assertIn("Anima Lora/风格", folders)
        api._delete_empty_library_folder("SDXL")
        self.assertFalse(os.path.exists(os.path.join(self.root, "SDXL")))
        with self.assertRaises(ValueError):
            api._delete_empty_library_folder("Anima Lora")  # still contains a LoRA

    def test_create_rejects_escape(self):
        result = api._create_library_folder("..", "../evil")
        self.assertTrue(os.path.realpath(result["absolute_path"]).startswith(os.path.realpath(self.root)))

    def test_batch_move_moves_companions_and_reports_paths(self):
        api._create_library_folder("", "整理/画风")
        data = api._move_assets_to_folder(
            [{"relative_path": "Anima Lora/风格/style_a.safetensors", "storage_root_id": api._storage_root_id(self.root)}],
            "整理/画风",
        )
        self.assertEqual(data["moved"], 1, data)
        res = data["results"][0]
        self.assertEqual(res["new_relative_path"], "整理/画风/style_a.safetensors")
        moved = os.path.join(self.root, "整理", "画风", "style_a.safetensors")
        self.assertTrue(os.path.isfile(moved))
        self.assertTrue(os.path.isfile(os.path.splitext(moved)[0] + ".png"))
        self.assertTrue(os.path.isfile(os.path.splitext(moved)[0] + ".json"))
        self.assertFalse(os.path.exists(self.lora))
        # move back to root
        back = api._move_assets_to_folder([{"relative_path": res["new_relative_path"], "storage_root_id": res["new_storage_root_id"]}], "")
        self.assertEqual(back["results"][0]["new_relative_path"], "style_a.safetensors")

    def test_batch_move_conflict_is_reported_not_overwritten(self):
        os.makedirs(os.path.join(self.root, "dst"))
        Path(os.path.join(self.root, "dst", "style_a.safetensors")).write_bytes(b"other")
        data = api._move_assets_to_folder([{"relative_path": "Anima Lora/风格/style_a.safetensors"}], "dst")
        self.assertEqual(data["results"][0]["status"], "conflict")
        self.assertTrue(os.path.isfile(self.lora))

    def test_download_target_folder_override(self):
        model = {"id": 1, "name": "M", "type": "LORA"}
        version = {"id": 2, "name": "v1", "baseModel": "SDXL 1.0"}
        file_info = {"name": "m_v1.safetensors"}
        auto = api.resolve_download_path(model, version, file_info, "lora", {})
        self.assertTrue(auto["relative_path"].startswith("SDXL 1.0/"))
        picked = api.resolve_download_path(model, version, file_info, "lora", {"target_folder": "SDXL/角色"})
        self.assertEqual(picked["relative_path"], "SDXL/角色/m_v1.safetensors")
        root = api.resolve_download_path(model, version, file_info, "lora", {"target_folder": ""})
        self.assertEqual(root["relative_path"], "m_v1.safetensors")

    def test_library_snapshot_contains_folders(self):
        api._create_library_folder("", "空分类")
        snap = api._build_library_snapshot()
        self.assertIn("空分类", {item["path"] for item in snap["folders"]})
        self.assertEqual(len(snap["storage_roots"]), 2)

    def test_move_folder_changes_parent_and_keeps_contents(self):
        api._create_library_folder("", "整理")
        data = api._move_library_folder("Anima Lora/风格", "整理")
        self.assertEqual(data["new_path"], "整理/风格")
        moved = os.path.join(self.root, "整理", "风格", "style_a.safetensors")
        self.assertTrue(os.path.isfile(moved))
        self.assertTrue(os.path.isfile(os.path.splitext(moved)[0] + ".png"))
        self.assertFalse(os.path.exists(self.lora))
        with self.assertRaises(ValueError):
            api._move_library_folder("整理", "整理/风格")
        same = api._move_library_folder("整理/风格", "整理")
        self.assertTrue(same["unchanged"])

    def test_move_folder_api_handler(self):
        api._create_library_folder("", "整理")
        resp = asyncio.run(api.move_folder_api(base._JsonRequest({
            "path": "Anima Lora/风格",
            "target_parent": "整理",
        })))
        self.assertEqual(resp.status, 200, resp.body)
        self.assertEqual(resp.body["new_path"], "整理/风格")

    def test_move_api_handler(self):
        resp = asyncio.run(api.move_assets_to_folder_api(base._JsonRequest({
            "items": [{"relative_path": "Anima Lora/风格/style_a.safetensors"}],
            "target_folder": "新分类",
        })))
        self.assertEqual(resp.status, 200, resp.body)
        self.assertEqual(resp.body["moved"], 1)


if __name__ == "__main__":
    unittest.main()
