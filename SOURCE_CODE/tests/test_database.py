import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

SOURCE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE_DIR))

import database


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_lostmatch.db")
        self.db_name_patcher = patch.object(database, "DB_NAME", self.db_path)
        self.db_name_patcher.start()
        database.create_table()

    def tearDown(self):
        self.db_name_patcher.stop()
        self.temp_dir.cleanup()

    def add_sample(self, item_type="Mất đồ", name="Bình nước",
                   description="Bình màu xanh", location="Thư viện"):
        return database.add_item(
            item_type, name, description, location,
            date(2026, 12, 1), "student@example.com",
            status="approved"
        )

    def test_create_table_and_add_item(self):
        item_id = self.add_sample()
        item = database.get_item_by_id(item_id)

        self.assertIsNotNone(item)
        self.assertEqual(item[1], "Mất đồ")
        self.assertEqual(item[2], "Bình nước")
        self.assertEqual(item[7], "")

    def test_get_items_filter_by_type(self):
        self.add_sample("Mất đồ")
        self.add_sample("Nhặt được", "Ví", "Ví màu đen", "Căn tin")

        self.assertEqual(len(database.get_items()), 2)
        self.assertEqual(len(database.get_items("Nhặt được")), 1)

    def test_search_is_case_insensitive_for_vietnamese(self):
        self.add_sample(name="BÌNH NƯỚC", description="Màu xanh dương")

        self.assertEqual(len(database.search_items("bình")), 1)
        self.assertEqual(len(database.search_items("MÀU XANH")), 1)
        self.assertEqual(len(database.search_items("không tồn tại")), 0)

    def test_search_can_filter_item_type(self):
        self.add_sample("Mất đồ", "Điện thoại", "Ốp màu đen")
        self.add_sample("Nhặt được", "Điện thoại", "Ốp màu đen")

        self.assertEqual(len(database.search_items("điện thoại", "Mất đồ")), 1)

    def test_update_item(self):
        item_id = self.add_sample()

        self.assertTrue(database.update_item(item_id, item_name="Bình giữ nhiệt"))
        self.assertEqual(database.get_item_by_id(item_id)[2], "Bình giữ nhiệt")
        self.assertFalse(database.update_item(99999, item_name="Không có"))

    def test_delete_item(self):
        item_id = self.add_sample()

        self.assertTrue(database.delete_item(item_id))
        self.assertIsNone(database.get_item_by_id(item_id))
        self.assertFalse(database.delete_item(item_id))

    def test_reject_invalid_item_type_and_empty_required_fields(self):
        with self.assertRaises(ValueError):
            self.add_sample(item_type="Không hợp lệ")

        with self.assertRaises(ValueError):
            database.add_item(
                "Mất đồ", " ", "Mô tả", "Thư viện",
                date.today(), "student@example.com"
            )


    def test_owner_can_edit_and_delete_only_with_correct_management_code(self):
        import hashlib

        management_code = "test-owner-secret"
        token_hash = hashlib.sha256(management_code.encode("utf-8")).hexdigest()
        item_id = database.add_item(
            "Mất đồ", "Ví", "Ví màu nâu", "Thư viện",
            date(2026, 12, 1), "owner@example.com",
            status="approved",
            owner_token_hash=token_hash
        )

        self.assertTrue(database.verify_item_owner(item_id, management_code))
        self.assertFalse(database.verify_item_owner(item_id, "wrong-code"))
        self.assertFalse(database.delete_item_by_owner(item_id, "wrong-code"))

        self.assertTrue(database.update_item_by_owner(
            item_id, management_code,
            item_name="Ví da",
            description="Ví da màu nâu",
            location="Phòng học",
            item_date=date(2026, 12, 2),
            contact="owner@example.com"
        ))
        updated = database.get_item_by_id(item_id)
        self.assertEqual(updated[2], "Ví da")
        self.assertEqual(updated[10], "pending")

        self.assertTrue(database.delete_item_by_owner(item_id, management_code))
        self.assertIsNone(database.get_item_by_id(item_id))


if __name__ == "__main__":
    unittest.main()
