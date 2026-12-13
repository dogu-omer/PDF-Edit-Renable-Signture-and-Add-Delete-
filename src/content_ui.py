# SPDX-License-Identifier: GPL-3.0-only
"""Interactive region selection and PDF content editor."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, colorchooser
import pymupdf as fitz
from content_engine import edit, save_copy, pick_object

class ContentEditor:
    def __init__(self,parent,source=None,page_index=0):
        self.parent=parent
        self.source=source or filedialog.askopenfilename(parent=parent,title='İçeriği düzenlenecek PDF',filetypes=[('PDF','*.pdf *.PDF')])
        if not self.source:return
        self.doc=fitz.open(self.source)
        if not self.doc.is_pdf or self.doc.needs_pass or not len(self.doc):
            self.doc.close(); raise ValueError('Şifreli, boş veya PDF olmayan dosya desteklenmez.')
        self.window=tk.Toplevel(parent); self.window.title('PDF İçerik Editörü — metin ve görsel'); self.window.geometry('1050x800')
        self.window.protocol('WM_DELETE_WINDOW',self.close);self.page=max(0,min(len(self.doc)-1,page_index));self.rect=None;self.clicked=None;self.start=None;self.selection=None;self.undo_bytes=None;self.dirty=False
        toolbar=ttk.Frame(self.window,padding=6); toolbar.pack(fill='x')
        for label,cmd in [('←',lambda:self.navigate(-1)),('→',lambda:self.navigate(1)),('90° düzelt',self.unrotate),('Geri al',self.undo),('Farklı kaydet',self.save)]: ttk.Button(toolbar,text=label,command=cmd).pack(side='left',padx=2)
        self.status=tk.StringVar();ttk.Label(toolbar,textvariable=self.status).pack(side='left',padx=10)
        tools=ttk.Frame(self.window,padding=6);tools.pack(fill='x')
        for label,op in [('Metin ekle','add_text'),('Metni değiştir','replace_text'),('Metni sil','delete_text'),('Resim ekle','add_image'),('Resmi değiştir','replace_image'),('Resmi sil','delete_image')]:ttk.Button(tools,text=label,command=lambda op=op:self.apply(op)).pack(side='left',padx=2)
        ttk.Label(self.window,text='Metin veya resmin üzerine tıklayın ya da fareyle alan çizin; sonra işlem düğmesine basın. Ekleme için alan çizin. Döndürülmüş sayfada önce 90° düzelt düğmesini kullanın.',padding=6,wraplength=1000).pack(anchor='w')
        body=ttk.Frame(self.window);body.pack(fill='both',expand=True);self.canvas=tk.Canvas(body,bg='#b8bfc6',highlightthickness=0)
        vs=ttk.Scrollbar(body,orient='vertical',command=self.canvas.yview); hs=ttk.Scrollbar(body,orient='horizontal',command=self.canvas.xview);self.canvas.configure(yscrollcommand=vs.set,xscrollcommand=hs.set)
        self.canvas.grid(row=0,column=0,sticky='nsew');vs.grid(row=0,column=1,sticky='ns');hs.grid(row=1,column=0,sticky='ew');body.rowconfigure(0,weight=1);body.columnconfigure(0,weight=1)
        self.canvas.bind('<Button-1>',self.press);self.canvas.bind('<B1-Motion>',self.drag);self.canvas.bind('<ButtonRelease-1>',self.release)
        self.canvas.bind('<MouseWheel>',lambda e:self.canvas.yview_scroll(-1 if e.delta>0 else 1,'units'));self.canvas.bind('<Button-4>',lambda e:self.canvas.yview_scroll(-1,'units'));self.canvas.bind('<Button-5>',lambda e:self.canvas.yview_scroll(1,'units'))
        self.render()
    def render(self):
        p=self.doc[self.page];self.scale=min(1.5,1100/max(p.rect.width,1),2200/max(p.rect.height,1));pix=p.get_pixmap(matrix=fitz.Matrix(self.scale,self.scale),alpha=False)
        self.photo=tk.PhotoImage(data=pix.tobytes('ppm'),format='PPM');self.canvas.delete('all');self.canvas.create_image(0,0,image=self.photo,anchor='nw');self.canvas.configure(scrollregion=(0,0,pix.width,pix.height));self.rect=None;self.selection=None;self.clicked=None
        self.status.set(f'Sayfa {self.page+1}/{len(self.doc)} • {p.rotation}°'+(' • Kaydedilmedi' if self.dirty else ''))
    def pos(self,e):return (self.canvas.canvasx(e.x),self.canvas.canvasy(e.y))
    def press(self,e):
        self.start=self.pos(e);self.clicked=None
        if self.selection:self.canvas.delete(self.selection)
        self.selection=self.canvas.create_rectangle(*self.start,*self.start,outline='#175de0',width=2,dash=(5,3));self.rect=None
    def drag(self,e):
        if self.start and self.selection:self.canvas.coords(self.selection,*self.start,*self.pos(e))
    def release(self,e):
        if not self.start:return
        r=fitz.Rect(*(v/self.scale for v in (*self.start,*self.pos(e)))).normalize() & self.doc[self.page].rect
        self.rect=r if not r.is_empty else None
        if abs(self.start[0]-self.pos(e)[0])<4 and abs(self.start[1]-self.pos(e)[1])<4:
            self.clicked=fitz.Point(*(v/self.scale for v in self.pos(e)));self.rect=None
            self.canvas.delete(self.selection);self.selection=None
        self.start=None
    def navigate(self,d):
        self.page=max(0,min(len(self.doc)-1,self.page+d));self.render();self.canvas.yview_moveto(0)
    def snapshot(self):return self.doc.tobytes()
    def unrotate(self):
        if self.doc[self.page].rotation:
            self.undo_bytes=self.snapshot();self.doc[self.page].set_rotation(0);self.dirty=True;self.render()
    def apply(self,op):
        if self.doc[self.page].rotation:return messagebox.showinfo('Sayfa döndürülmüş','Önce 90° düzelt düğmesini kullanın.',parent=self.window)
        r=self.rect
        if r is None and self.clicked is not None and op.startswith(('replace','delete')):
            r=pick_object(self.doc[self.page],self.clicked,'image' if op.endswith('image') else 'text')
            if r is not None:
                self.selection=self.canvas.create_rectangle(*(v*self.scale for v in r),outline='#175de0',width=2,dash=(5,3));self.rect=r
        if r is None:return messagebox.showinfo('Alan seçin','Ekleme için fareyle alan çizin; mevcut metin/resim için tıklayın veya alan çizin.',parent=self.window)
        opts={}
        if op in ('add_text','replace_text'):
            existing=self.doc[self.page].get_textbox(r) if op=='replace_text' else ''
            text=simpledialog.askstring('Metin','Yeni metin:',initialvalue=existing,parent=self.window)
            if text is None:return
            size=simpledialog.askfloat('Yazı boyutu','Punto (4–144):',initialvalue=min(12,max(4,r.height/1.6)),minvalue=4,maxvalue=144,parent=self.window)
            if size is None:return
            rgb,_=colorchooser.askcolor(color='#000000',title='Metin rengi',parent=self.window)
            if rgb is None:return
            opts=dict(text=text,size=size,color=tuple(v/255 for v in rgb))
        if op in ('add_image','replace_image'):
            img=filedialog.askopenfilename(parent=self.window,filetypes=[('Görsel','*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG')])
            if not img:return
            opts['image']=img
        if op.startswith(('delete','replace')) and not messagebox.askokcancel('İçerik değişikliği','Seçilen alanın ilgili içerik nesneleri kaldırılacak. Devam?',parent=self.window):return
        snapshot=self.snapshot()
        try:edit(self.doc[self.page],r,op,**opts)
        except Exception as e:
            self.doc.close();self.doc=fitz.open(stream=snapshot,filetype='pdf');self.render();self.rect=r;self.selection=self.canvas.create_rectangle(*(v*self.scale for v in r),outline='#175de0',width=2);messagebox.showerror('Düzenleme başarısız',str(e),parent=self.window);return
        self.undo_bytes=snapshot;self.dirty=True;self.render()
    def undo(self):
        if self.undo_bytes is None:return
        self.doc.close();self.doc=fitz.open(stream=self.undo_bytes,filetype='pdf');self.undo_bytes=None;self.dirty=True;self.render()
    def save(self):
        if not messagebox.askokcancel('Yeni PDF','Değişiklikler mevcut elektronik imzaların geçerliliğini bozabilir. İmzalı orijinali koruyun.',parent=self.window):return
        dest=filedialog.asksaveasfilename(parent=self.window,defaultextension='.pdf',filetypes=[('PDF','*.pdf')],initialfile='icerik-duzenlenmis.pdf')
        if not dest:return
        try:save_copy(self.doc,self.source,dest);self.dirty=False;self.render();messagebox.showinfo('Kaydedildi',dest,parent=self.window)
        except Exception as e:messagebox.showerror('Hata',str(e),parent=self.window)
    def close(self):
        if self.dirty and not messagebox.askokcancel('Kaydedilmedi','Kaydedilmemiş değişiklikleri kapat?',parent=self.window):return
        self.doc.close();self.window.destroy()
