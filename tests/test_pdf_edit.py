import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pymupdf


SCRIPT = Path(__file__).resolve().parents[1] / "pdf_edit.py"


class PDFEditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.source = self.directory / "source.pdf"
        with pymupdf.open() as doc:
            for text in ("First page", "Second page", "Third page"):
                page = doc.new_page()
                page.insert_text((72, 72), text)
            doc.save(self.source)

    def run_cli(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, args)],
            capture_output=True, text=True, env=os.environ.copy(),
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def texts(self, path):
        with pymupdf.open(path) as doc:
            return [page.get_text() for page in doc]

    def test_extract_delete_and_insert(self):
        extracted = self.directory / "extracted.pdf"
        deleted = self.directory / "deleted.pdf"
        inserted = self.directory / "inserted.pdf"
        self.run_cli("extract", self.source, extracted, "--pages", 3, 1)
        self.assertEqual(self.texts(extracted), ["Third page\n", "First page\n"])
        self.run_cli("delete", self.source, deleted, "--pages", 2)
        self.assertEqual(self.texts(deleted), ["First page\n", "Third page\n"])
        self.run_cli("insert", deleted, extracted, inserted, "--before", 2)
        self.assertEqual(self.texts(inserted), [
            "First page\n", "Third page\n", "First page\n", "Third page\n",
        ])

    def test_add_replace_and_remove_text(self):
        added = self.directory / "added.pdf"
        replaced = self.directory / "replaced.pdf"
        removed = self.directory / "removed.pdf"
        self.run_cli("add-text", self.source, added, "--page", 1, "--x", 72,
                     "--y", 120, "--text", "Türkçe")
        self.assertIn("Türkçe", self.texts(added)[0])
        self.run_cli("replace-text", added, replaced, "--page", 1,
                     "--find", "First", "--text", "Yeni")
        self.assertNotIn("First", self.texts(replaced)[0])
        self.assertIn("Yeni", self.texts(replaced)[0])
        self.run_cli("replace-text", replaced, removed, "--page", 1,
                     "--find", "Yeni", "--text", "")
        self.assertNotIn("Yeni", self.texts(removed)[0])
        self.assertIn("page", self.texts(removed)[0])

    def test_invalid_operations_do_not_create_output(self):
        output = self.directory / "out.pdf"
        self.run_cli("delete", self.source, output, "--pages", 1, 2, 3, success=False)
        self.run_cli("extract", self.source, output, "--pages", 0, success=False)
        self.run_cli("extract", self.source, output, "--pages", 1, 1, success=False)
        self.run_cli("replace-text", self.source, output, "--page", 1,
                     "--find", "absent", "--text", "x", success=False)
        self.run_cli("replace-text", self.source, output, "--page", 1,
                     "--find", "First", "--text", "far too long to fit here", success=False)
        self.assertFalse(output.exists())
        before = self.source.read_bytes()
        self.run_cli("delete", self.source, self.source, "--pages", 1, success=False)
        self.assertEqual(self.source.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
