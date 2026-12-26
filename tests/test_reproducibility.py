import gzip
import sqlite3
import shutil
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from analysis import write_database_archive

ROOT = Path(__file__).resolve().parents[1]

class TestReproducibility(unittest.TestCase):

    def test_deterministic_compression(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source.db"
            source.write_bytes(b"Zippto reproducibility test")

            first = root / "first.gz"
            second = root / "second.gz"

            write_database_archive(source, first)
            write_database_archive(source, second)

            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(
                gzip.decompress(first.read_bytes()),
                source.read_bytes()
            )

    def test_deployment_database_integrity(self):
        archive = ROOT / "outputs" / "zippto.sqlite.gz"

        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "database.sqlite"

            with gzip.open(archive, "rb") as src, db.open("wb") as dst:
                shutil.copyfileobj(src, dst)

            with closing(sqlite3.connect(db)) as conn:
                self.assertEqual(
                    conn.execute("PRAGMA quick_check").fetchone()[0],
                    "ok"
                )
                self.assertEqual(
                    conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
                    316981
                )
                self.assertEqual(
                    conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                    42000
                )

if __name__ == "__main__":
    unittest.main()
