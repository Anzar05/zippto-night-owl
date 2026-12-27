import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestSubmissionArtifacts(unittest.TestCase):

    def test_required_deliverables(self):
        required = [
            "README.md",
            "WALKTHROUGH.md",
            "requirements.txt",
            "app.py",
            "analysis.py",
            "outputs/answers.json",
            "outputs/experiment.json",
            "outputs/zippto.sqlite.gz",
            "report/Zippto_Night_Owl_Report.pdf",
        ]

        for name in required:
            with self.subTest(file=name):
                path = ROOT / name
                self.assertTrue(path.is_file())
                self.assertGreater(path.stat().st_size, 0)

    def test_report_pdf_signature(self):
        report = ROOT / "report/Zippto_Night_Owl_Report.pdf"
        data = report.read_bytes()
        self.assertTrue(data.startswith(b"%PDF-"))
        self.assertTrue(data.rstrip().endswith(b"%%EOF"))


if __name__ == "__main__":
    unittest.main()
