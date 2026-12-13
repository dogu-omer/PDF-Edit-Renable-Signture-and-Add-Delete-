# SPDX-License-Identifier: GPL-3.0-only
#!/usr/bin/env python3
"""PDF Studio – yerel Türkçe masaüstü uygulaması."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from dataclasses import replace
import tempfile
import subprocess
try:
    from .pdf_engine import load_pages, export_pdf, split_pdf, POSITIONS
except ImportError:
    from pdf_engine import load_pages, export_pdf, split_pdf, POSITIONS

TITLE = 'PDF Birleştirme, Ayırma, İmzalama ve Düzenleme Programı'
PUBLISHER = 'Ömer DOĞU Bilişim Müh. Yazılım AI Danışmanlık Hizmetleri'
VERSION = '5.1.0'
PDF_TYPES = [('PDF dosyaları', '*.pdf *.PDF')]
WARNING = 'Bu işlem yeni bir PDF üretir. Mevcut elektronik imzalar geçerliliğini kaybedebilir. Orijinalleri saklayın. Görsel imza, güvenli elektronik imza değildir.'

class App(ttk.Frame):
    def __init__(self, root):
        super().__init__(root, padding=16)
        self.root=root; self.pages=[]; self.sources=set(); self.pack(fill='both',expand=True)
        root.title(f'{TITLE} | {VERSION}'); root.geometry('1080x660'); root.minsize(1080,500)
        style=ttk.Style(root)
        if 'clam' in style.theme_names(): style.theme_use('clam')
        style.configure('Treeview', rowheight=27); style.configure('Primary.TButton', padding=8)
        ttk.Label(self,text=TITLE,font=('Sans',16,'bold'),wraplength=720).pack(anchor='w')
        ttk.Label(self,text=PUBLISHER,foreground='#475569').pack(anchor='w',pady=(4,12))
        row=ttk.Frame(self); row.pack(fill='x',pady=(0,5))
        for label,cmd in [('PDF ekle',self.add),('↑ Yukarı',lambda:self.move(-1)),('↓ Aşağı',lambda:self.move(1)),('Sayfa sil',self.remove),('Listeyi temizle',self.clear),('İçerik editörü',self.content),('AKİS / EYP',self.card),('Hakkında',self.about)]:
            ttk.Button(row,text=label,command=cmd).pack(side='left',padx=(0,4))
        row=ttk.Frame(self); row.pack(fill='x',pady=(0,10))
        for label,cmd in [('↶ 90° sola',lambda:self.rotate(-90)),('↷ 90° sağa',lambda:self.rotate(90)),('Görsel imza / kaşe',self.sign),('İmzayı kaldır',self.unsign),('Önizleme',self.preview),('Dijital imza / doğrulama',self.crypto)]:
            ttk.Button(row,text=label,command=cmd).pack(side='left',padx=(0,4))
        body=ttk.Frame(self); body.pack(fill='both',expand=True)
        self.tree=ttk.Treeview(body,columns=('order','file','page','rotation','sig'),show='headings',selectmode='extended')
        for col, title, width,stretch in [('order','Sıra',55,False),('file','Kaynak PDF',350,True),('page','Sayfa',65,False),('rotation','Ek dönüş',90,False),('sig','Görsel imza',140,True)]:
            self.tree.heading(col,text=title); self.tree.column(col,width=width,minwidth=45,stretch=stretch)
        self.tree.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(body,orient='vertical',command=self.tree.yview); scroll.pack(side='right',fill='y'); self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind('<Double-1>',lambda e:self.preview())
        self.status=tk.StringVar(); ttk.Label(self,textvariable=self.status).pack(anchor='w',pady=(10,4))
        ttk.Label(self,text='Ctrl/Shift ile birden çok sayfa seçin. Kaynak dosyalar değiştirilmez.',foreground='#475569').pack(anchor='w',pady=(0,8))
        foot=ttk.Frame(self); foot.pack(fill='x')
        self.buttons=[]
        for label,cmd in [('Tümünü PDF kaydet',lambda:self.save(False)),('Seçilenleri ayır',lambda:self.save(True)),('Her sayfayı ayrı PDF yap',self.split)]:
            b=ttk.Button(foot,text=label,command=cmd,style='Primary.TButton'); b.pack(side='left',padx=(0,6)); self.buttons.append(b)
        ttk.Label(self,text='Çevrimdışı  •  v'+VERSION,foreground='#475569').pack(anchor='e',pady=(8,0))
        self.refresh()
    def selected(self): return sorted(int(i) for i in self.tree.selection())
    def refresh(self,selected=()):
        self.tree.delete(*self.tree.get_children())
        for i,p in enumerate(self.pages):
            self.tree.insert('', 'end',iid=str(i),values=(i+1,p.path.name,p.index+1,f'{p.rotation}°',p.position if p.signature else '—'))
        if selected:
            self.tree.selection_set([str(i) for i in selected]); self.tree.see(str(selected[0]))
        self.status.set(f'{len({p.path for p in self.pages})} dosya | {len(self.pages)} sayfa')
        for b in self.buttons: b.configure(state='normal' if self.pages else 'disabled')
    def add(self):
        errors=[]
        for path in filedialog.askopenfilenames(parent=self.root,filetypes=PDF_TYPES):
            try:
                pages=load_pages(path); self.pages.extend(pages); self.sources.add(pages[0].path)
            except Exception as e: errors.append(f'{Path(path).name}: {e}')
        self.refresh()
        if errors: messagebox.showwarning('Eklenemedi','\n'.join(errors),parent=self.root)
    def move(self,d):
        selected=self.selected()
        if len(selected)!=1: return messagebox.showinfo('Sıralama','Taşımak için tek sayfa seçin.',parent=self.root)
        i=selected[0]; j=i+d
        if 0<=j<len(self.pages): self.pages[i],self.pages[j]=self.pages[j],self.pages[i]; self.refresh([j])
    def remove(self):
        s=set(self.selected()); self.pages=[p for i,p in enumerate(self.pages) if i not in s]; self.refresh()
    def clear(self): self.pages.clear(); self.refresh()  # kaynak koruma oturum boyunca sürer
    def rotate(self,d):
        s=self.selected()
        for i in s: self.pages[i]=replace(self.pages[i],rotation=(self.pages[i].rotation+d)%360)
        self.refresh(s)
    def unsign(self):
        s=self.selected()
        for i in s: self.pages[i]=replace(self.pages[i],signature=None)
        self.refresh(s)
    def sign(self):
        s=self.selected()
        if not s: return messagebox.showinfo('Görsel imza','Önce sayfa seçin.',parent=self.root)
        if not messagebox.askokcancel('Görsel imza', 'Yalnızca kullanmaya yetkili olduğunuz imza/kaşe görselini ekleyin. Bu işlem e-imza değildir.',parent=self.root): return
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('İmza görseli','*.png *.PNG *.jpg *.JPG *.jpeg *.JPEG')])
        if not path: return
        dialog=tk.Toplevel(self.root); dialog.title('İmza konumu'); dialog.transient(self.root); dialog.grab_set()
        ttk.Label(dialog,text='İmzanın sayfadaki konumu',padding=12).pack()
        pos=tk.StringVar(value=POSITIONS[0]); ttk.Combobox(dialog,textvariable=pos,values=POSITIONS,state='readonly').pack(padx=12)
        def apply():
            for i in s: self.pages[i]=replace(self.pages[i],signature=Path(path).resolve(),position=pos.get())
            self.refresh(s); dialog.destroy()
        ttk.Button(dialog,text='Uygula',command=apply).pack(pady=12)
    def run(self,func):
        self.root.config(cursor='watch'); self.root.update_idletasks()
        try: return func()
        except Exception as e: messagebox.showerror('İşlem başarısız',str(e),parent=self.root)
        finally: self.root.config(cursor='')
    def save(self,selected):
        pages=[self.pages[i] for i in self.selected()] if selected else self.pages[:]
        if not pages: return messagebox.showinfo('PDF kaydet','En az bir sayfa seçin.',parent=self.root)
        if not messagebox.askokcancel('PDF kaydet',WARNING,parent=self.root): return
        path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.pdf',initialfile='duzenlenmis.pdf',filetypes=PDF_TYPES)
        if path:
            n=self.run(lambda:export_pdf(pages,path,self.sources))
            if n is not None: messagebox.showinfo('Tamamlandı',f'{n} sayfa kaydedildi.\n{path}',parent=self.root)
    def split(self):
        if not self.pages: return
        if not messagebox.askokcancel('PDF ayır',WARNING,parent=self.root): return
        base=filedialog.askdirectory(parent=self.root,title='Yeni çıktı klasörünün üst dizinini seçin')
        if not base: return
        name=simpledialog.askstring('Yeni klasör','Yeni klasör adı:',initialvalue='ayrilmis-pdf',parent=self.root)
        if not name: return
        if Path(name).name!=name or name in ('.','..'): return messagebox.showerror('Hata','Yalnızca bir klasör adı girin.',parent=self.root)
        path=Path(base)/name
        result=self.run(lambda:split_pdf(self.pages,path,self.sources))
        if result: messagebox.showinfo('Tamamlandı',f'{len(result)} dosya kaydedildi.\n{path}',parent=self.root)
    def preview(self):
        s=self.selected()
        if len(s)!=1: return messagebox.showinfo('Önizleme','Tek sayfa seçin.',parent=self.root)
        def render():
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/'preview.pdf'; export_pdf([self.pages[s[0]]],p)
                import pymupdf as fitz
                with fitz.open(p) as doc:
                    page=doc[0]; scale=720/max(page.rect.width,page.rect.height)
                    image=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).tobytes('ppm')
                window=tk.Toplevel(self.root); window.title('Sayfa önizleme')
                window.image=tk.PhotoImage(data=image,format='PPM'); ttk.Label(window,image=window.image).pack(padx=8,pady=8)
        self.run(render)
    def content(self):
        def launch():
            from content_ui import ContentEditor
            selection=self.selected()
            if selection:
                page=self.pages[selection[0]]
                return ContentEditor(self.root,str(page.path),page.index)
            return ContentEditor(self.root)
        self.run(launch)
    def card(self):
        def launch():
            from card_ui import CardPanel
            return CardPanel(self.root)
        self.run(launch)
    def crypto(self):
        try:
            from .crypto_ui import CryptoPanel
        except ImportError:
            from crypto_ui import CryptoPanel
        CryptoPanel(self.root,self.run)
    def about(self): messagebox.showinfo('Hakkında',f'{TITLE}\nSürüm: {VERSION}\n\nYayınlayan: {PUBLISHER}\n\nGPLv3 • PDF içerik ve sayfa düzenleme.\nCAdES-BES ve deneysel PAdES, PKCS#12 ile.\nGörsel imza veya yerel test sertifikası, güvenli elektronik imza değildir.',parent=self.root)

def main():
    root=tk.Tk()
    def report(exc,value,tb):
        import traceback
        if __import__("sys").stderr is not None: traceback.print_exception(exc,value,tb)
        messagebox.showerror('Uygulama hatası',f'{exc.__name__}: {value}\nTerminal çıktısı ek ayrıntı içerebilir.',parent=root)
    root.report_callback_exception=report
    App(root); root.mainloop()

if __name__=='__main__':
    import sys
    if '--diagnose' in sys.argv:
        from diagnostics import main as diagnose
        diagnose()
    elif '--smoke-test' in sys.argv:
        # Actual frozen application, no hardware required.
        from content_engine import edit
        from card_cms import detached_cms
        from card_engine import Settings
        from native_runtime import openssl_path
        root=tk.Tk(); App(root); root.update_idletasks(); root.destroy()
    else:
        main()
