import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

SOURCE_DIR = Path(__file__).resolve().parents[1]


class StreamlitAppSmokeTests(unittest.TestCase):
    def test_app_starts_without_streamlit_exceptions(self):
        app = AppTest.from_file(str(SOURCE_DIR / "app.py")).run(timeout=60)

        self.assertEqual(
            len(app.exception),
            0,
            msg="Streamlit app raised an exception during startup."
        )


if __name__ == "__main__":
    unittest.main()
