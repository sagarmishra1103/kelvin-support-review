import importlib.util
import unittest
from unittest.mock import patch

from review_support import ROOT, run_workflow

try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None


@unittest.skipIf(AppTest is None, "Install requirements.txt to test the dashboard")
class DashboardTests(unittest.TestCase):
    def setUp(self):
        patcher = patch("review_support.request_workflow", side_effect=run_workflow)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_queue_and_privacy_filter(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertEqual(next(m.value for m in app.metric if m.label == "Messages"), "24")
        route = next(widget for widget in app.selectbox if widget.label == "Route")
        route.select("privacy").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Draft editing is disabled" in item.value for item in app.info))
        self.assertEqual(len(app.text_area), 0)

    def test_save_review(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(app.exception)
        app.text_area[0].set_value("Verified draft")
        next(widget for widget in app.selectbox if widget.label == "Review disposition").select("Reviewed")
        next(widget for widget in app.button if widget.label == "Save review").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(next(m.value for m in app.metric if m.label == "Reviewed"), "1/24")
        self.assertEqual(app.text_area[0].value, "Verified draft")


if __name__ == "__main__":
    unittest.main()
