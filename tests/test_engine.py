# SPDX-License-Identifier: GPL-3.0-only
import unittest, tempfile, hashlib
from pathlib import Path
from pypdf import PdfWriter, PdfReader
from PIL import Image
from src.pdf_engine import PageSpec, load_pages, export_pdf, split_pdf

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.a=self.root/'Türkçe.pdf'; self.b=self.root/'b.pdf'
        for path,widths in [(self.a,[200,300]),(self.b,[400])]:
            w=PdfWriter()
            for width in widths: w.add_blank_page(width=width,height=500)
            w.write(path); w.close()
    def test_merge_order(self):
        out=self.root/'out.pdf'; export_pdf(load_pages(self.b)+load_pages(self.a),out)
        self.assertEqual([int(p.mediabox.width) for p in PdfReader(out).pages],[400,200,300])
    def test_extract_and_rotate(self):
        out=self.root/'out.pdf'; export_pdf([PageSpec(self.a,1,90)],out)
        r=PdfReader(out); self.assertEqual(len(r.pages),1); self.assertEqual(r.pages[0].rotation,90)
    def test_split(self):
        files=split_pdf(load_pages(self.a),self.root/'split')
        self.assertEqual([len(PdfReader(p).pages) for p in files],[1,1])
    def test_split_existing_folder(self):
        with self.assertRaises(FileExistsError): split_pdf(load_pages(self.a),self.root)
    def test_protect_original(self):
        before=self.a.read_bytes()
        with self.assertRaises(ValueError): export_pdf(load_pages(self.a),self.a)
        self.assertEqual(before,self.a.read_bytes())
    def test_visual_signature(self):
        img=self.root/'sig.png'; Image.new('RGBA',(200,60),(0,0,180,120)).save(img)
        out=self.root/'out.pdf'; export_pdf([PageSpec(self.a,0,90,img,'Sağ alt')],out)
        p=PdfReader(out).pages[0]; self.assertTrue(p['/Resources'].get('/XObject')); self.assertEqual(p.rotation,0)
    def test_bad_pdf(self):
        f=self.root/'bad.pdf'; f.write_bytes(b'not a pdf')
        with self.assertRaises(Exception): load_pages(f)
    def test_encrypted(self):
        f=self.root/'locked.pdf'; w=PdfWriter(); w.add_blank_page(100,100); w.encrypt('secret'); w.write(f); w.close()
        with self.assertRaises(ValueError): load_pages(f)
    def test_invalid_page_no_overwrite(self):
        out=self.root/'out.pdf'; out.write_bytes(b'old')
        with self.assertRaises(Exception): export_pdf([PageSpec(self.a,99)],out)
        self.assertEqual(out.read_bytes(),b'old')
    def test_empty(self):
        with self.assertRaises(ValueError): export_pdf([],self.root/'out.pdf')
