#!/usr/bin/env python3
"""Yerel PDF Birleştirici — Python 3, Tkinter ve pypdf."""
from contextlib import ExitStack
from pathlib import Path
import os
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pypdf import PdfReader, PdfWriter


def page_count(path):
    with Path(path).open('rb') as stream:
        reader = PdfReader(stream)
        if reader.is_encrypted:
            raise ValueError('Şifreli PDF desteklenmiyor.')
        count = len(reader.pages)
        if not count:
            raise ValueError('PDF içinde sayfa bulunamadı.')
        return count


def merge_pdfs(paths, destination):
    paths = [Path(p).resolve() for p in paths]
    destination = Path(destination).absolute()
    if len(paths) < 2:
        raise ValueError('En az iki PDF seçin.')
    if destination.resolve() in paths or (destination.exists() and any(os.path.samefile(destination, p) for p in paths)):
        raise ValueError('Çıktı dosyası kaynak PDF ile aynı olamaz.')
    temp = None
    writer = PdfWriter()
    try:
        with ExitStack() as stack:
            total = 0
            for path in paths:
                stream = stack.enter_context(path.open('rb'))
                reader = PdfReader(stream)
                if reader.is_encrypted:
                    raise ValueError(f'Şifreli PDF: {path.name}')
                n = len(reader.pages)
                if not n:
                    raise ValueError(f'Boş PDF: {path.name}')
                total += n
                writer.append(reader, import_outline=False)
            with tempfile.NamedTemporaryFile(mode='wb', suffix='.pdf', prefix='.pdf-birlesim-', dir=destination.parent, delete=False) as output:
                temp = Path(output.name)
                writer.write(output)
            with temp.open('rb') as output:
                if len(PdfReader(output).pages) != total:
                    raise ValueError('Çıktı sayfa sayısı doğrulanamadı.')
            os.replace(temp, destination)
        return total
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
        writer.close()


class App(ttk.Frame):
    def __init__(self, root):
        super().__init__(root, padding=18)
        self.root = root
        self.files = []
        self.pack(fill='both', expand=True)
        root.title('PDF Birleştirici | Yerel PDF Aracı')
        root.geometry('850x510')
        root.minsize(650, 420)
        ttk.Label(self, text='PDF Birleştirici', font=('Sans', 20, 'bold')).pack(anchor='w')
        ttk.Label(self, text='Dosyaları ekleyin, sıralayın ve tek PDF olarak kaydedin.').pack(anchor='w', pady=(4, 14))
        bar = ttk.Frame(self); bar.pack(fill='x', pady=(0, 10))
        for label, command in [('PDF ekle', self.add), ('Yukarı', lambda: self.move(-1)), ('Aşağı', lambda: self.move(1)), ('Kaldır', self.remove), ('Listeyi temizle', self.clear)]:
            ttk.Button(bar, text=label, command=command).pack(side='left', padx=(0, 6))
        body = ttk.Frame(self); body.pack(fill='both', expand=True)
        self.tree = ttk.Treeview(body, columns=('order','name','pages','path'), show='headings', selectmode='extended')
        for col, label, width, stretch in [('order','Sıra',55,False),('name','Dosya adı',235,True),('pages','Sayfa',65,False),('path','Konum',300,True)]:
            self.tree.heading(col, text=label); self.tree.column(col, width=width, minwidth=45, stretch=stretch)
        self.tree.pack(side='left', fill='both', expand=True)
        scroll = ttk.Scrollbar(body, orient='vertical', command=self.tree.yview); scroll.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.status = tk.StringVar(); ttk.Label(self, textvariable=self.status).pack(anchor='w', pady=10)
        foot = ttk.Frame(self); foot.pack(fill='x')
        ttk.Label(foot, text='Çevrimdışı • Kaynak dosyalar değiştirilmez').pack(side='left')
        self.save_button = ttk.Button(foot, text='Birleştir ve kaydet', command=self.save); self.save_button.pack(side='right')
        self.refresh()

    def refresh(self, selected=()):
        self.tree.delete(*self.tree.get_children())
        for i, (p,n) in enumerate(self.files):
            self.tree.insert('', 'end', iid=str(i), values=(i+1,p.name,n,str(p.parent)))
        if selected: self.tree.selection_set([str(i) for i in selected])
        self.status.set(f'{len(self.files)} dosya  |  {sum(n for _,n in self.files)} sayfa')
        self.save_button.configure(state='normal' if len(self.files)>=2 else 'disabled')

    def add(self):
        choices = filedialog.askopenfilenames(parent=self.root, title='PDF dosyalarını seçin', filetypes=[('PDF dosyaları','*.pdf *.PDF'),('Tüm dosyalar','*')])
        errors = []
        for name in choices:
            p = Path(name).resolve()
            if any(p == old for old,_ in self.files): continue
            try: self.files.append((p,page_count(p)))
            except Exception as exc: errors.append(f'{p.name}: {exc}')
        self.refresh()
        if errors: messagebox.showwarning('Eklenemeyen dosyalar','\n'.join(errors),parent=self.root)

    def selected(self):
        return sorted(int(i) for i in self.tree.selection())

    def move(self, direction):
        selected = self.selected()
        if len(selected) != 1:
            messagebox.showinfo('Sıralama','Taşımak için tek dosya seçin.',parent=self.root); return
        i = selected[0]; j = i + direction
        if 0 <= j < len(self.files):
            self.files[i],self.files[j] = self.files[j],self.files[i]
            self.refresh([j]); self.tree.see(str(j))

    def remove(self):
        chosen = set(self.selected()); self.files = [f for i,f in enumerate(self.files) if i not in chosen]; self.refresh()

    def clear(self):
        self.files.clear(); self.refresh()

    def save(self):
        target = filedialog.asksaveasfilename(parent=self.root, title='Birleşik PDF dosyasını kaydet', initialfile='birlesik.pdf', defaultextension='.pdf', filetypes=[('PDF dosyası','*.pdf')])
        if not target: return
        self.root.configure(cursor='watch'); self.root.update_idletasks()
        try: total = merge_pdfs([p for p,_ in self.files], target)
        except Exception as exc: messagebox.showerror('Birleştirme başarısız',str(exc),parent=self.root)
        else: messagebox.showinfo('İşlem tamamlandı',f'{total} sayfa kaydedildi.\n\n{target}',parent=self.root)
        finally: self.root.configure(cursor='')


if __name__ == '__main__':
    root = tk.Tk(); App(root); root.mainloop()
