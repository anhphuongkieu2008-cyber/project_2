import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE_DIR))

from matching import compare_posts, find_matches, image_score


class MatchingTests(unittest.TestCase):
    def test_identical_image_embeddings_score_one(self):
        self.assertAlmostEqual(
            image_score([1.0, 0.0], [1.0, 0.0]),
            1.0
        )

    def test_missing_image_embedding_is_supported(self):
        lost = {
            "name": "Ví màu đen",
            "description": "Ví da có khóa kéo",
            "location": "Thư viện",
            "time": "2026-12-01",
        }
        found = {
            "name": "Ví màu đen",
            "description": "Ví da có khóa kéo",
            "location": "Thư viện",
            "time": "2026-12-01",
        }

        result = compare_posts(lost, found)

        self.assertGreater(result["score"], 0.3)
        self.assertIsNone(result["breakdown"]["image"])

    def test_find_matches_returns_opposite_item_type(self):
        query = {
            "id": 1,
            "type": "lost",
            "name": "Bình nước",
            "description": "Bình màu xanh",
            "location": "Thư viện",
            "time": "2026-12-01",
        }
        candidates = [
            {
                "id": 2,
                "type": "found",
                "name": "Bình nước",
                "description": "Bình màu xanh",
                "location": "Thư viện",
                "time": "2026-12-01",
            },
            {
                "id": 3,
                "type": "lost",
                "name": "Bình nước",
                "description": "Bình màu xanh",
                "location": "Thư viện",
                "time": "2026-12-01",
            },
        ]

        results = find_matches(query, candidates)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["post"]["id"], 2)
        self.assertGreaterEqual(results[0]["score"], 0.3)

    def test_found_before_lost_gets_zero_time_score(self):
        lost = {
            "name": "Điện thoại",
            "description": "Ốp màu đen",
            "location": "Căn tin",
            "time": "2026-12-05",
        }
        found = {
            "name": "Điện thoại",
            "description": "Ốp màu đen",
            "location": "Căn tin",
            "time": "2026-12-01",
        }

        result = compare_posts(lost, found)

        self.assertEqual(result["breakdown"]["time"], 0.0)


if __name__ == "__main__":
    unittest.main()
