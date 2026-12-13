"""Run with xvfb-run -a python tests/gui_v5.py. Dialogs are mocked; real Tk buttons/render/save."""
import sys,tempfile,tkinter as tk
from tkinter import ttk
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pymupdf as fitz
from pdf_studio import App
from pdf_engine import load_pages
from content_ui import ContentEditor
from card_ui import CardPanel

def button(parent,label):
 for w in parent.winfo_children():
  if isinstance(w,ttk.Button) and w.cget('text')==label:return w
  found=button(w,label)
  if found:return found
 return None

def click_at(editor,point):
 e=SimpleNamespace(x=int(point[0]*editor.scale),y=int(point[1]*editor.scale));editor.press(e);editor.release(e)

def draw(editor,rect):
 a=SimpleNamespace(x=int(rect[0]*editor.scale),y=int(rect[1]*editor.scale));b=SimpleNamespace(x=int(rect[2]*editor.scale),y=int(rect[3]*editor.scale));editor.press(a);editor.drag(b);editor.release(b)

with tempfile.TemporaryDirectory() as td:
 d=Path(td);src=d/'source.pdf';dest=d/'edited.pdf';img=d/'image.png'
 with fitz.open() as doc:
  doc.new_page(width=400,height=400);p=doc.new_page(width=400,height=400);p.insert_text((40,60),'OLD LINE');p.insert_text((40,100),'KEEP');doc.save(src)
 pix=fitz.Pixmap(fitz.csRGB,fitz.IRect(0,0,10,10),0);pix.clear_with(100);pix.save(img)
 original=src.read_bytes();root=tk.Tk();app=App(root);app.pages=load_pages(src);app.refresh([1]);root.update()
 # Open using the main application button and check selected-page forwarding.
 with patch('content_ui.ContentEditor',wraps=ContentEditor) as ctor:
  button(root,'İçerik editörü').invoke();root.update();ctor.assert_called_once_with(root,str(src.resolve()),1)
 # Exercise the actual editor controls on an independent editor instance.
 editor=ContentEditor(root,str(src),1);root.update();assert editor.page==1 and editor.photo.width()>0
 with patch('content_ui.messagebox.askokcancel',return_value=True),patch('content_ui.messagebox.showinfo'),patch('content_ui.messagebox.showerror',side_effect=AssertionError('Unexpected GUI error')):
  click_at(editor,(45,55));button(editor.window,'Metni sil').invoke();assert 'OLD LINE' not in editor.doc[1].get_text();assert 'KEEP' in editor.doc[1].get_text()
  button(editor.window,'Geri al').invoke();assert 'OLD LINE' in editor.doc[1].get_text()
  click_at(editor,(45,55))
  with patch('content_ui.simpledialog.askstring',return_value='YENİ'),patch('content_ui.simpledialog.askfloat',return_value=8),patch('content_ui.colorchooser.askcolor',return_value=((0,0,0),'#000000')):
   button(editor.window,'Metni değiştir').invoke()
  assert 'YENİ' in editor.doc[1].get_text() and 'OLD LINE' not in editor.doc[1].get_text()
  draw(editor,(20,140,220,190))
  with patch('content_ui.simpledialog.askstring',return_value='İş güvenliği'),patch('content_ui.simpledialog.askfloat',return_value=12),patch('content_ui.colorchooser.askcolor',return_value=((0,0,0),'#000000')):
   button(editor.window,'Metin ekle').invoke()
  assert 'İş güvenliği' in editor.doc[1].get_text()
  draw(editor,(100,220,200,320))
  with patch('content_ui.filedialog.askopenfilename',return_value=str(img)):button(editor.window,'Resim ekle').invoke()
  assert len(editor.doc[1].get_image_info())==1
  click_at(editor,(150,270));button(editor.window,'Resmi sil').invoke();assert not editor.doc[1].get_image_info()
  button(editor.window,'Geri al').invoke();assert editor.doc[1].get_image_info()
  with patch('content_ui.filedialog.asksaveasfilename',return_value=str(dest)):button(editor.window,'Farklı kaydet').invoke()
  with fitz.open(dest) as result:assert 'YENİ' in result[1].get_text() and result[1].get_image_info()
  assert src.read_bytes()==original
 panel=CardPanel(root);root.update()
 with patch('card_ui.card_preflight',return_value=['TEST TOKEN']),patch('card_ui.messagebox.showinfo') as msg:button(panel.win,'Kartı kontrol et').invoke();assert 'TEST TOKEN' in msg.call_args.args[1]
 root.destroy();print('GUI v5: actual button flows, selected page, replace/add/delete/undo/save, card preflight display OK')
