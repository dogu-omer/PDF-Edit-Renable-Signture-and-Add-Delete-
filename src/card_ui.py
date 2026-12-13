# SPDX-License-Identifier: GPL-3.0-only
import tkinter as tk
from tkinter import ttk,filedialog,messagebox,simpledialog
from pathlib import Path
import subprocess,webbrowser,sys
from card_engine import Settings,find_akis,read_cert,import_root,list_tokens,list_certs,sign_card,validate_pdf,card_preflight
from cryptography.hazmat.primitives import hashes

class CardPanel:
    def __init__(self,parent):
        self.settings=Settings();saved=self.settings.load();self.win=tk.Toplevel(parent);self.win.title('Akıllı kart, güven deposu ve EYP');self.win.geometry('830x680')
        f=ttk.Frame(self.win,padding=14);f.pack(fill='both',expand=True);self.f=f
        ttk.Label(f,text='AKİS / PKCS#11 imzalama (deneysel)',font=('Sans',16,'bold')).pack(anchor='w')
        ttk.Label(f,text='Yalnızca güvenilir, kendi kurduğunuz sürücüyü seçin. PIN kaydedilmez. Temel imza: TSA boş, görünür imza kapalı. Kart donanımı ve İmzager uyumu henüz doğrulanmadı.',wraplength=770).pack(anchor='w',pady=6)
        self.module=tk.StringVar(value=saved.get('module') or find_akis());self.token=tk.StringVar(value=saved.get('token',''));self.certid=tk.StringVar(value=saved.get('cert_id',''));self.tsa=tk.StringVar(value=saved.get('tsa',''));self.imzager=tk.StringVar(value=saved.get('imzager',''))
        self.entry('PKCS#11 sürücüsü (.so / .dll / .dylib)',self.module,self.choose_module)
        self.entry('Kart etiketi',self.token,self.tokens)
        self.entry('Sertifika ID (hex)',self.certid,self.certs)
        self.entry('RFC 3161 TSA HTTPS URL (isteğe bağlı)',self.tsa)
        self.visible=tk.BooleanVar(value=False);ttk.Checkbutton(f,text='İlk sayfada görünür imza alanı (sol alt; içeriği kapatabilir)',variable=self.visible).pack(anchor='w')
        row=ttk.Frame(f);row.pack(fill='x',pady=5)
        for label,cmd in [('Kartı kontrol et',self.diagnose),('Ayarları kaydet',self.save),('PAdES imzala',lambda:self.sign(True)),('CAdES imzala (.p7s)',lambda:self.sign(False))]:ttk.Button(row,text=label,command=cmd).pack(side='left',padx=3)
        ttk.Separator(f).pack(fill='x',pady=8);ttk.Label(f,text='Güven deposu ve doğrulama').pack(anchor='w')
        row=ttk.Frame(f);row.pack(fill='x',pady=4)
        for label,cmd in [('Kök CA yükle',lambda:self.add_ca(True)),('Ara CA yükle',lambda:self.add_ca(False)),('Depoyu aç',self.show_store),('PDF doğrula',self.verify)]:ttk.Button(row,text=label,command=cmd).pack(side='left',padx=3)
        ttk.Button(f,text='Kamu SM resmî sertifika deposu',command=lambda:webbrowser.open('https://kamusm.bilgem.tubitak.gov.tr/depo/sertifikalar/depo.jsp')).pack(anchor='w')
        ttk.Button(f,text='Kamu SM sürücü indirme sayfası',command=lambda:webbrowser.open('https://kamusm.bilgem.tubitak.gov.tr/islemler/surucu_yukleme_servisi/')).pack(anchor='w')
        ttk.Separator(f).pack(fill='x',pady=8);ttk.Label(f,text='EYP 1.3 – Harici İmzager Kurumsal').pack(anchor='w')
        self.entry('Kurulu İmzager başlatıcı dosyası',self.imzager,self.choose_imzager)
        row=ttk.Frame(f);row.pack(fill='x')
        ttk.Button(row,text='İmzager’i aç',command=self.launch).pack(side='left',padx=3);ttk.Button(row,text='Resmî teknik rehber / API',command=lambda:webbrowser.open('https://tccb.tr/resmiyazisma/eyp/ciktilar/')).pack(side='left',padx=3)
        ttk.Label(f,text='EYP üretimi İmzager Kurumsal içinde yapılır. Bu uygulama henüz kendi başına geçerli EYP üretmez. Zaman damgası/iptal kontrolleri ve 5070 uygunluğu ayrıca doğrulanmalıdır.',wraplength=760).pack(anchor='w',pady=6)
    def entry(self,label,var,cmd=None):
        ttk.Label(self.f,text=label).pack(anchor='w');r=ttk.Frame(self.f);r.pack(fill='x',pady=(0,4));ttk.Entry(r,textvariable=var).pack(side='left',fill='x',expand=True)
        if cmd:ttk.Button(r,text='Seç / listele',command=cmd).pack(side='left',padx=3)
    def save(self,notify=True):
        self.settings.save({k:v.get() for k,v in [('module',self.module),('token',self.token),('cert_id',self.certid),('tsa',self.tsa),('imzager',self.imzager)]})
        if notify:messagebox.showinfo('Ayarlar','Kaydedildi. PIN saklanmadı.',parent=self.win)
    def choose_module(self):
        p=filedialog.askopenfilename(parent=self.win,filetypes=[('PKCS#11','*.so *.so.* *.dll *.dylib'),('Tüm dosyalar','*')]);
        if p:self.module.set(p);self.token.set('');self.certid.set('');self.save(False)
    def choose_imzager(self):
        if sys.platform=='darwin' and messagebox.askyesno('İmzager', 'macOS .app paketini mi seçeceksiniz?',parent=self.win):
            p=filedialog.askdirectory(parent=self.win,title='Güvendiğiniz İmzager .app paketi')
        else:
            p=filedialog.askopenfilename(parent=self.win,title='Güvendiğiniz kurulu İmzager başlatıcısı (.exe, .sh, .jar)')
        if p:self.imzager.set(p);self.save(False)
    def pick(self,items,title,callback):
        if not items:return messagebox.showwarning(title,'Kayıt bulunamadı.',parent=self.win)
        w=tk.Toplevel(self.win);w.title(title);w.geometry('780x280');lb=tk.Listbox(w);lb.pack(fill='both',expand=True,padx=6,pady=6)
        for display,_ in items:lb.insert('end',display)
        def select():
            if lb.curselection():callback(items[lb.curselection()[0]][1]);w.destroy()
        ttk.Button(w,text='Seç',command=select).pack(pady=6)
    def perform(self,fn):
        self.win.config(cursor='watch');self.win.update_idletasks()
        try:return fn()
        except Exception as e:messagebox.showerror('İşlem başarısız',str(e)+'\nPIN hatasında tekrar denemeden kart durumunu kontrol edin.',parent=self.win)
        finally:self.win.config(cursor='')
    def diagnose(self):
        result=self.perform(lambda:card_preflight(self.module.get(),bool(self.tsa.get() or self.visible.get())))
        if result:messagebox.showinfo('Kart kontrolü','Algılanan kartlar: '+', '.join(result)+'\nPIN denenmedi.',parent=self.win)
    def tokens(self):
        r=self.perform(lambda:list_tokens(self.module.get()))
        if r is not None:self.pick([(t,t) for t in r],'Kart seç',lambda t:(self.token.set(t),self.certid.set(''),self.save(False)))
    def pin(self):return simpledialog.askstring('Kart PIN','Kart PIN kodu (kaydedilmez):',show='*',parent=self.win)
    def certs(self):
        if not self.token.get():return messagebox.showwarning('Kart','Önce kart seçin.',parent=self.win)
        pin=self.pin()
        if pin is None:return
        r=self.perform(lambda:list_certs(self.module.get(),self.token.get(),pin))
        if r is not None:self.pick([(f'{sub} | {fp}',id) for id,sub,fp in r],'İmza sertifikası seç',lambda id:(self.certid.set(id),self.save(False)))
    def add_ca(self,root):
        p=filedialog.askopenfilename(parent=self.win,filetypes=[('Sertifika','*.pem *.crt *.cer *.der')]);
        if not p:return
        c=self.perform(lambda:read_cert(p));
        if c is None:return
        fp=c.fingerprint(hashes.SHA256()).hex().upper()
        if not messagebox.askyesno('Güven onayı',f'{c.subject.rfc4514_string()}\nSHA-256: {fp}\nBu sertifikayı resmî kaynaktan bağımsız doğruladınız mı?',parent=self.win):return
        result=self.perform(lambda:import_root(self.settings,p,root))
        if result:messagebox.showinfo('Sertifika eklendi',str(result[0]),parent=self.win)
    def show_store(self):
        self.settings.base.mkdir(parents=True,exist_ok=True)
        items=[]
        for folder in (self.settings.roots,self.settings.intermediates):
            for p in sorted(folder.glob('*.pem')):items.append((f'{folder.name}: {p.stem}',p))
        self.pick(items,'Sertifika deposu (seçerek kaldırabilirsiniz)',lambda p:(p.unlink() if messagebox.askyesno('Kaldır',f'{p.name} kaldırılsın mı?',parent=self.win) else None))
    def sign(self,pdf):
        if not self.module.get() or not self.token.get() or not self.certid.get():return messagebox.showwarning('Eksik ayar','Sürücü, kart ve sertifika seçin.',parent=self.win)
        if not self.perform(lambda:card_preflight(self.module.get(),bool(self.tsa.get() or self.visible.get()))):return
        src=filedialog.askopenfilename(parent=self.win,filetypes=[('PDF','*.pdf')] if pdf else [('Tüm dosyalar','*')]);
        if not src:return
        ext='.pdf' if pdf else '.p7s';dst=filedialog.asksaveasfilename(parent=self.win,defaultextension=ext,initialfile=Path(src).stem+'-imzali'+ext)
        if not dst:return
        if not messagebox.askyesno('İmzalama onayı',f'{src}\nKart: {self.token.get()}\nSertifika ID: {self.certid.get()}\nTSA: {self.tsa.get() or "yok"}\nBelgeyi imzalamayı onaylıyor musunuz?',parent=self.win):return
        pin=self.pin()
        if pin is None:return
        self.save(False);result=self.perform(lambda:sign_card(src,dst,self.module.get(),self.token.get(),self.certid.get(),pin,self.settings,pdf,self.tsa.get(),self.visible.get()))
        if result:messagebox.showinfo('İmza üretildi',f'{result}\nKriptografik çıktı üretildi. Güvenli e-imza niteliği ve İmzager kabulü ayrıca doğrulanmalıdır.',parent=self.win)
    def verify(self):
        p=filedialog.askopenfilename(parent=self.win,filetypes=[('PDF','*.pdf')]);
        if not p:return
        online=messagebox.askyesno('Çevrimiçi doğrulama','Sertifika iptal bilgileri ve zincir için ağ isteklerine izin verilsin mi? Hayır: çevrimdışı, iptal durumu kesin değil.',parent=self.win)
        r=self.perform(lambda:validate_pdf(p,self.settings,online))
        if r is None:return
        w=tk.Toplevel(self.win);w.title('Doğrulama ayrıntıları');w.geometry('780x600');t=tk.Text(w,wrap='word');t.pack(fill='both',expand=True);t.insert('end',('Çevrimiçi, iptal kontrolü katı mod.\n' if online else 'Çevrimdışı: iptal durumu kesin değil.\n')+'5070 uygunluk kararı değildir.\n\n'+('\n\n'.join(r) if r else 'İmza yok.'));t.config(state='disabled')
    def launch(self):
        p=Path(self.imzager.get());
        if not p.exists():return messagebox.showwarning('İmzager','Önce kurulu İmzager Kurumsal başlatıcısını seçin.',parent=self.win)
        if not messagebox.askyesno('Harici program',f'Güvendiğiniz bu program açılsın mı?\n{p}\nEYP 1.3 işlemini İmzager içinde tamamlayın.',parent=self.win):return
        self.save(False)
        def run():
            if sys.platform=='darwin' and p.suffix=='.app':return subprocess.Popen(['open',str(p)])
            if p.suffix=='.jar':return subprocess.Popen(['java','-jar',str(p)],cwd=p.parent)
            if p.suffix=='.sh':return subprocess.Popen(['bash',str(p)],cwd=p.parent)
            return subprocess.Popen([str(p)],cwd=p.parent)
        self.perform(run)
