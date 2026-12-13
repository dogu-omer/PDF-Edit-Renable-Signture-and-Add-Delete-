# SPDX-License-Identifier: GPL-3.0-only
"""PDF sayfa işlemleri. Kaynaklar salt okunur; çıktılar atomik yazılır."""
from contextlib import ExitStack
from dataclasses import dataclass, replace
from pathlib import Path
from io import BytesIO
import os
import shutil
import tempfile
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

POSITIONS = ('Sağ alt', 'Sol alt', 'Sağ üst', 'Sol üst', 'Orta')

@dataclass(frozen=True)
class PageSpec:
    path: Path
    index: int
    rotation: int = 0
    signature: Path | None = None
    position: str = 'Sağ alt'


def checked_reader(stream):
    reader = PdfReader(stream)
    if reader.is_encrypted:
        raise ValueError('Şifreli PDF bu sürümde desteklenmiyor.')
    if not len(reader.pages):
        raise ValueError('PDF içinde sayfa bulunamadı.')
    return reader


def load_pages(path):
    path = Path(path).resolve(strict=True)
    with path.open('rb') as stream:
        return [PageSpec(path, i) for i in range(len(checked_reader(stream).pages))]


def stamp(page, signature, position):
    if position not in POSITIONS:
        raise ValueError('Geçersiz imza konumu.')
    page.transfer_rotation_to_content()
    box = page.cropbox
    w, h = float(box.width), float(box.height)
    if w <= 0 or h <= 0:
        raise ValueError('Geçersiz sayfa boyutu.')
    img = ImageReader(str(signature)); iw, ih = img.getSize()
    margin = min(24, w * .06, h * .06)
    scale = min(150 / iw, (w - 2*margin) / iw, (h * .2) / ih, (h - 2*margin) / ih)
    sw, sh = iw * scale, ih * scale
    x = w - margin - sw if position.startswith('Sağ') else margin
    y = h - margin - sh if position.endswith('üst') else margin
    if position == 'Orta': x, y = (w-sw)/2, (h-sh)/2
    buf = BytesIO(); c = canvas.Canvas(buf, pagesize=(w,h))
    c.drawImage(img, x, y, width=sw, height=sh, mask='auto'); c.showPage(); c.save(); buf.seek(0)
    page.merge_translated_page(PdfReader(buf).pages[0], float(box.left), float(box.bottom))


def export_pdf(specs, destination, protected=()):
    specs = list(specs)
    if not specs: raise ValueError('En az bir sayfa seçin.')
    destination = Path(destination).absolute()
    sources = {Path(s.path).resolve() for s in specs} | {Path(p).resolve() for p in protected}
    sources |= {Path(s.signature).resolve() for s in specs if s.signature}
    if destination.resolve() in sources or (destination.exists() and any(p.exists() and os.path.samefile(p,destination) for p in sources)):
        raise ValueError('Çıktı kaynak dosyanın üzerine yazılamaz.')
    temp = None; writer = PdfWriter()
    try:
        with ExitStack() as stack:
            readers = {}
            for s in specs:
                path = Path(s.path).resolve()
                if path not in readers:
                    readers[path] = checked_reader(stack.enter_context(path.open('rb')))
                reader = readers[path]
                if not 0 <= s.index < len(reader.pages): raise ValueError('Geçersiz sayfa numarası.')
                if s.rotation % 90: raise ValueError('Dönüş 90 derece katı olmalı.')
                writer.reset_translation(reader)
                page = writer.add_page(reader.pages[s.index])
                if s.rotation: page.rotate(s.rotation)
                if s.signature: stamp(page, s.signature, s.position)
            with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.pdf-studio-', suffix='.pdf', delete=False) as out:
                temp = Path(out.name); writer.write(out)
            with temp.open('rb') as stream:
                if len(checked_reader(stream).pages) != len(specs): raise ValueError('Çıktı sayfa sayısı doğrulanamadı.')
            os.replace(temp, destination)
        return len(specs)
    finally:
        writer.close()
        if temp: temp.unlink(missing_ok=True)


def split_pdf(specs, folder, protected=()):
    specs = list(specs)
    if not specs: raise ValueError('En az bir sayfa seçin.')
    folder = Path(folder)
    folder.mkdir()  # Önceden var olan klasöre hiçbir dosya yazılmaz.
    outputs = []
    try:
        for i,s in enumerate(specs,1):
            path = folder / f'sayfa-{i:04}.pdf'
            export_pdf([s], path, protected); outputs.append(path)
        return outputs
    except Exception:
        # Yalnızca bu işlemle oluşturulan çıktıları kaldır.
        for p in outputs: p.unlink(missing_ok=True)
        try: folder.rmdir()
        except OSError: pass
        raise
