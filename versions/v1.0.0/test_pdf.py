import tempfile
import unittest
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from pdf_birlestirici import merge_pdfs, page_count

class MergeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.a = self.make('A.pdf', [100, 110])
        self.b = self.make('Türkçe B.pdf', [200])
        self.out = self.root / 'sonuç.pdf'

    def make(self, name, widths, password=None):
        w = PdfWriter()
        for width in widths:
            w.add_blank_page(width=width, height=300)
        if password: w.encrypt(password)
        p = self.root / name
        with p.open('wb') as f: w.write(f)
        return p

    def test_order_and_count(self):
        self.assertEqual(merge_pdfs([self.b, self.a], self.out), 3)
        with self.out.open('rb') as f:
            self.assertEqual([int(p.mediabox.width) for p in PdfReader(f).pages], [200, 100, 110])

    def test_count(self):
        self.assertEqual(page_count(self.a), 2)

    def test_input_not_overwritten(self):
        original = self.a.read_bytes()
        with self.assertRaises(ValueError): merge_pdfs([self.a, self.b], self.a)
        self.assertEqual(self.a.read_bytes(), original)

    def test_invalid_input_preserves_output(self):
        self.out.write_bytes(b'old')
        bad = self.root / 'bad.pdf'; bad.write_bytes(b'not a pdf')
        with self.assertRaises(Exception): merge_pdfs([self.a, bad], self.out)
        self.assertEqual(self.out.read_bytes(), b'old')

    def test_encrypted_rejected(self):
        locked = self.make('locked.pdf', [200], 'secret')
        with self.assertRaises(ValueError): merge_pdfs([self.a, locked], self.out)
        self.assertFalse(self.out.exists())

    def test_requires_two(self):
        with self.assertRaises(ValueError): merge_pdfs([self.a], self.out)

if __name__ == '__main__': unittest.main()
