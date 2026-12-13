# SPDX-License-Identifier: GPL-3.0-only
import tkinter as tk
from pathlib import Path
import tempfile
from pypdf import PdfWriter
from src.pdf_studio import App, TITLE
from src.pdf_engine import load_pages
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'test.pdf'; w=PdfWriter(); w.add_blank_page(200,300); w.add_blank_page(300,400); w.write(p); w.close()
    root=tk.Tk(); app=App(root); app.pages=load_pages(p); app.refresh([0]); root.update()
    assert TITLE in root.title(); app.move(1); assert app.pages[1].index==0
    app.rotate(90); assert app.pages[1].rotation==90
    app.preview(); root.update(); assert any(isinstance(x,tk.Toplevel) for x in root.winfo_children())
    app.remove(); assert len(app.pages)==1; app.clear(); assert not app.pages
    app.crypto(); root.update(); assert any('Dijital imza ve doğrulama' in x.title() for x in root.winfo_children() if isinstance(x,tk.Toplevel))
    root.destroy(); print('GUI smoke: OK')
with tempfile.TemporaryDirectory() as td:
    import pymupdf as fitz
    from content_ui import ContentEditor
    from card_ui import CardPanel
    p=Path(td)/'content.pdf'; d=fitz.open(); q=d.new_page(); q.insert_text((30,50),'TEST');d.save(p);d.close()
    root=tk.Tk();editor=ContentEditor(root,str(p));root.update();assert editor.photo.width()>0
    panel=CardPanel(root);root.update();assert 'AKİS' in panel.win.title() or 'Akıllı kart' in panel.win.title()
    editor.doc.close();root.destroy();print('Content and card UI smoke: OK')
