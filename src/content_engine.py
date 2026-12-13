# SPDX-License-Identifier: GPL-3.0-only
"""Area-based PDF editing. Original PDF is never overwritten."""
from pathlib import Path
import os, tempfile
import pymupdf as fitz

def _rect(page, rect):
    r=fitz.Rect(rect).normalize()
    if r.is_infinite or not r.is_valid:
        raise ValueError('Geçersiz alan.')
    if r.is_empty or not page.rect.contains(r): raise ValueError('Sayfa içinde geçerli bir alan seçin.')
    return r

def pick_object(page, point, kind):
    """Find a text line or image under an unrotated page coordinate."""
    point=fitz.Point(point)
    if kind=='image':
        boxes=[fitz.Rect(i['bbox']) for i in page.get_image_info()]
    elif kind=='text':
        boxes=[fitz.Rect(line['bbox']) for block in page.get_text('dict',flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks'] if block['type']==0 for line in block['lines']]
    else: raise ValueError('Nesne türü geçersiz.')
    return min((r for r in boxes if point in r),key=lambda r:r.get_area(),default=None)

def edit(page, rect, operation, *, text='', size=12, color=(0,0,0), image=None):
    if page.rotation: raise ValueError('İçerik düzenlemeden önce sayfayı 0° döndürün.')
    r=_rect(page,rect)
    if operation not in {'add_text','replace_text','delete_text','add_image','replace_image','delete_image'}: raise ValueError('Bilinmeyen işlem.')
    if operation in {'add_text','replace_text'}:
        if not text.strip() or not 4<=size<=144: raise ValueError('Metin ve 4–144 punto arasında boyut girin.')
        font=fitz.Font('helv')
        # Embed the font to support Turkish Unicode glyphs.
        probe=fitz.open()
        try:
            q=probe.new_page(width=page.rect.width,height=page.rect.height)
            q.insert_font(fontname='ODText',fontbuffer=font.buffer)
            if q.insert_textbox(r,text,fontname='ODText',fontsize=size,color=color)<0: raise ValueError('Metin seçilen alana sığmıyor; alanı büyütün veya boyutu küçültün.')
        finally: probe.close()
    if operation in {'add_image','replace_image'}:
        if image is None: raise ValueError('Resim seçin.')
        # Validate before touching original content.
        pix=fitz.Pixmap(str(image))
        if pix.width*pix.height>40_000_000: raise ValueError('Görsel çok büyük.')
    if operation in {'replace_text','delete_text'}:
        page.add_redact_annot(r,fill=False,cross_out=False)
        page.apply_redactions(images=0,graphics=0,text=0)
    if operation in {'replace_image','delete_image'}:
        # Only allow fully enclosed image instances; refuse ambiguous partial removal.
        hits=[fitz.Rect(i['bbox']) for i in page.get_image_info() if fitz.Rect(i['bbox']).intersects(r)]
        if not hits or any(not r.contains(h) for h in hits): raise ValueError('Görselin tamamını kapsayan bir alan seçin.')
        page.add_redact_annot(r,fill=False,cross_out=False)
        page.apply_redactions(images=1,graphics=0,text=1)
    if operation in {'add_text','replace_text'}:
        page.insert_font(fontname='ODText',fontbuffer=font.buffer)
        if page.insert_textbox(r,text,fontname='ODText',fontsize=size,color=color)<0: raise ValueError('Metin sığmadı.')
    if operation in {'add_image','replace_image'}: page.insert_image(r,pixmap=pix,keep_proportion=True)

def save_copy(doc, source, destination):
    src=Path(source); dst=Path(destination)
    if src.resolve()==dst.resolve() or (dst.exists() and src.exists() and os.path.samefile(src,dst)): raise ValueError('Orijinal dosyanın üzerine yazılamaz.')
    fd,tmp=tempfile.mkstemp(suffix='.pdf',dir=dst.parent); os.close(fd)
    try:
        doc.save(tmp,garbage=4,deflate=True); os.replace(tmp,dst)
    finally: Path(tmp).unlink(missing_ok=True)
    return dst
