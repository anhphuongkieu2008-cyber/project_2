import io
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

SOURCE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE_DIR))

from image_upload import save_uploaded_image


class FakeUploadedFile:
    def __init__(self, name, data):
        self.name = name
        self._data = data
        self.size = len(data)

    def getvalue(self):
        return self._data


def make_png_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), color="blue").save(buffer, format="PNG")
    return buffer.getvalue()


class ImageUploadTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.upload_dir = self.temp_dir.name

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_valid_png(self):
        uploaded = FakeUploadedFile("test.png", make_png_bytes())

        result = save_uploaded_image(uploaded, upload_dir=self.upload_dir)

        saved_path = Path(result["image_path"])
        self.assertTrue(saved_path.exists())
        self.assertEqual(saved_path.read_bytes(), uploaded.getvalue())
        self.assertEqual(result["original_filename"], "test.png")
        self.assertEqual(saved_path.parent, Path(self.upload_dir))

    def test_reject_unsupported_extension(self):
        uploaded = FakeUploadedFile("document.txt", make_png_bytes())

        with self.assertRaises(ValueError):
            save_uploaded_image(uploaded, upload_dir=self.upload_dir)

    def test_reject_invalid_image_content(self):
        uploaded = FakeUploadedFile("not_image.png", b"this is not an image")

        with self.assertRaises(ValueError):
            save_uploaded_image(uploaded, upload_dir=self.upload_dir)

    def test_reject_file_over_size_limit(self):
        uploaded = FakeUploadedFile("large.png", make_png_bytes())

        with self.assertRaises(ValueError):
            save_uploaded_image(
                uploaded,
                upload_dir=self.upload_dir,
                max_size_mb=0
            )

    def test_reject_missing_file(self):
        with self.assertRaises(ValueError):
            save_uploaded_image(None, upload_dir=self.upload_dir)


if __name__ == "__main__":
    unittest.main()
