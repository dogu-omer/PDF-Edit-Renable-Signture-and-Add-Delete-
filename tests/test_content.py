# SPDX-License-Identifier: GPL-3.0-only
import unittest, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pymupdf as fitz
from content_engine import edit, save_copy
class ContentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name); self.doc=fitz.open(); self.addCleanup(self.doc.close)
  self.p=self.doc.new_page(width=400,height=400); self.p.insert_text((30,50),'OLD TEXT'); self.p.insert_text((30,100),'KEEP')
 def test_replace(self):
  r=self.p.search_for('OLD TEXT')[0]; edit(self.p,r,'replace_text',text='NEW',size=8); self.assertNotIn('OLD TEXT',self.p.get_text()); self.assertIn('NEW',self.p.get_text()); self.assertIn('KEEP',self.p.get_text())
 def test_add(self):
  edit(self.p,(20,150,250,200),'add_text',text='Hello',size=12); self.assertIn('Hello',self.p.get_text())
 def test_delete(self):
  edit(self.p,self.p.search_for('OLD TEXT')[0],'delete_text'); self.assertNotIn('OLD TEXT',self.p.get_text()); self.assertIn('KEEP',self.p.get_text())
 def test_image(self):
  pix=fitz.Pixmap(fitz.csRGB,fitz.IRect(0,0,20,20),0); pix.clear_with(120); img=self.root/'image.png';pix.save(img)
  edit(self.p,(100,150,200,250),'add_image',image=img); self.assertTrue(self.p.get_image_info()); edit(self.p,(100,150,200,250),'delete_image'); self.assertFalse(self.p.get_image_info())
 def test_no_fit_keeps_text(self):
  with self.assertRaises(ValueError):edit(self.p,self.p.search_for('OLD TEXT')[0],'replace_text',text='Too long '*100,size=20)
  self.assertIn('OLD TEXT',self.p.get_text())
 def test_output_protection(self):
  src=self.root/'source.pdf'; self.doc.save(src)
  with self.assertRaises(ValueError):save_copy(self.doc,src,src)
  dst=self.root/'new.pdf'; save_copy(self.doc,src,dst); self.assertTrue(dst.exists())
 def test_turkish(self):
  text='İş güvenliği Ömer DOĞU çığ şü'; edit(self.p,(20,150,360,210),'add_text',text=text,size=12); self.assertIn(text,self.p.get_text())
 def test_replace_image(self):
  a=self.root/'a.png'; b=self.root/'b.png'; p=fitz.Pixmap(fitz.csRGB,fitz.IRect(0,0,20,20),0);p.clear_with(120);p.save(a);p.clear_with(200);p.save(b)
  edit(self.p,(100,150,200,250),'add_image',image=a); edit(self.p,(100,150,200,250),'replace_image',image=b); self.assertEqual(len(self.p.get_image_info()),1)
