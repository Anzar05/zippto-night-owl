import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]

class TestDashboardUI(unittest.TestCase):

    def test_dashboard_and_filters(self):
        app = AppTest.from_file(
            str(ROOT / "app.py"),
            default_timeout=60
        ).run()

        self.assertFalse(app.exception)

        def metric(label):
            return next(m.value for m in app.metric if m.label == label)

        self.assertEqual(metric("Orders"), "173,726")

        next(
            x for x in app.multiselect if x.label == "Hour band"
        ).set_value(["Night"]).run()

        self.assertFalse(app.exception)
        self.assertEqual(metric("Orders"), "29,343")
        self.assertEqual(metric("Average order value"), "₹475.08")

        next(
            x for x in app.multiselect if x.label == "City"
        ).set_value(["Hyderabad"]).run()

        self.assertFalse(app.exception)
        self.assertEqual(metric("Orders"), "5,061")

if __name__ == "__main__":
    unittest.main()
