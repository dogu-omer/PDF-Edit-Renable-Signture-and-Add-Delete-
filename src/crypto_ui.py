# SPDX-License-Identifier: GPL-3.0-only
"""Tkinter UI for local signing. No network or password persistence."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
try:
    from .crypto_engine import sign_pades, sign_cades, verify_pades, verify_cades, create_local_identity, PUBLISHER
except ImportError:
    from crypto_engine import sign_pades, sign_cades, verify_pades, verify_cades, create_local_identity, PUBLISHER

PDF=[('PDF','*.pdf *.PDF')]
CERT=[('PKCS#12','*.p12 *.pfx *.P12 *.PFX')]
PEM=[('PEM sertifikası','*.pem *.crt *.cer')]
SIG=[('CMS/CAdES imzası','*.p7s *.p7m *.der')]
WARNING='Bu modül PKCS#12 dosyasıyla kriptografik imza oluşturur. Nitelikli e-imza, güvenilir zaman damgası veya iptal doğrulaması sağlamaz. PAdES uyumluluğu deneysel; mevcut imzalar üzerine yeni imza eklenmez.'

class CryptoPanel:
    def __init__(self, parent, run):
        self.run=run; self.window=tk.Toplevel(parent); self.window.title('Dijital imza ve doğrulama | PDF Studio 5.0'); self.window.geometry('760x470'); self.window.minsize(650,400)
        f=ttk.Frame(self.window,padding=18); f.pack(fill='both',expand=True)
        ttk.Label(f,text='Dijital imza ve doğrulama',font=('Sans',16,'bold')).pack(anchor='w')
        ttk.Label(f,text=PUBLISHER,wraplength=650).pack(anchor='w',pady=(3,10))
        ttk.Label(f,text=WARNING,wraplength=660,foreground='#855818').pack(anchor='w',pady=(0,12))
        for name,action in [('PAdES – PDF içine kriptografik imza (deneysel)',lambda:self.sign(True)),('CAdES-BES – Ayrı .p7s imzası',lambda:self.sign(False)),('PDF imzasını kontrol et',lambda:self.verify(True)),('CAdES / CMS imzasını kontrol et',lambda:self.verify(False)),('Yerel kimlik oluştur (şifreli .p12 + açık .pem)',self.identity)]:
            ttk.Button(f,text=name,command=action).pack(fill='x',pady=4)
        ttk.Label(f,text='Özel anahtar / .p12 dosyası size aittir; paylaşmayın. Doğrulamada alıcı önceden güvendiği PEM dosyasını seçmelidir.',wraplength=650).pack(anchor='w',pady=10)
    def choose(self,title,types):
        return filedialog.askopenfilename(parent=self.window,title=title,filetypes=types+[('Tüm dosyalar','*')])
    def save(self,title,name,ext,types):
        return filedialog.asksaveasfilename(parent=self.window,title=title,initialfile=name,defaultextension=ext,filetypes=types)
    def execute(self,fn):
        self.window.config(cursor='watch'); self.window.update_idletasks()
        try: return fn()
        except Exception as exc: messagebox.showerror('İşlem başarısız',str(exc),parent=self.window)
        finally: self.window.config(cursor='')
    def sign(self,pdf):
        source=self.choose('İmzalanacak orijinal dosya',PDF if pdf else [])
        if not source: return
        identity=self.choose('Yetkili olduğunuz PKCS#12 sertifikası',CERT)
        if not identity: return
        password=simpledialog.askstring('Sertifika parolası','PKCS#12 parolası:',show='*',parent=self.window)
        if password is None: return
        name=Path(source).stem+'-imzali.pdf' if pdf else Path(source).name+'.p7s'
        dest=self.save('İmzalı çıktı',name,'.pdf' if pdf else '.p7s',PDF if pdf else SIG)
        if not dest: return
        if not messagebox.askokcancel('İmzalama onayı',f'{Path(source).name}\n{WARNING}\nİmzalamayı onaylıyor musunuz?',parent=self.window): return
        result=self.execute(lambda:(sign_pades if pdf else sign_cades)(source,identity,password,dest))
        if result: messagebox.showinfo('İmzalandı',f'Çıktı: {result}\nİmza bütünlüğü yerel olarak kontrol edildi. Hukuki geçerlilik onayı değildir.',parent=self.window)
    def verify(self,pdf):
        source=self.choose('İmzalı PDF' if pdf else 'Orijinal imzalanan belge',PDF if pdf else [])
        if not source: return
        sig=None if pdf else self.choose('Ayrı CAdES / CMS imzası',SIG)
        if not pdf and not sig: return
        ca=None
        if messagebox.askyesno('Güven kaynağı','Önceden güvenilirliğini doğruladığınız PEM sertifikasını / kök zincirini seçmek ister misiniz?\nHayır: yalnızca kriptografik bütünlük kontrolü.',parent=self.window):
            ca=self.choose('Önceden güvenilen sertifika',PEM)
            if not ca: return
        results=self.execute(lambda:verify_pades(source,ca) if pdf else [verify_cades(sig,source,ca)])
        if results is None:return
        if not results:return messagebox.showwarning('İmza bulunamadı','PDF içinde imza alanı bulunamadı.',parent=self.window)
        report=tk.Toplevel(self.window); report.title('İmza kontrolü – sonuç'); report.geometry('720x420')
        text=tk.Text(report,wrap='word',padx=10,pady=10); text.pack(fill='both',expand=True)
        for i,r in enumerate(results,1):
            trust='Seçilen sertifika deposuna göre zincir doğrulandı' if r.trusted is True else 'Zincir doğrulanmadı' if r.trusted is False else 'Kontrol edilmedi'
            text.insert('end',f'İmza {i}\nBütünlük: {"DOĞRULANDI" if r.integrity else "BAŞARISIZ"}\nSertifika güveni: {trust}\nSertifika konusu: {r.subject or "—"}\nSHA-256 parmak izi: {r.fingerprint or "—"}\n{r.detail}\n\n')
        text.insert('end','Not: İptal, güvenilir zaman damgası, belge görünümü ve nitelikli e-imza mevzuat uygunluğu kontrol edilmez.'); text.configure(state='disabled')
    def identity(self):
        if not messagebox.askokcancel('Yerel kimlik','Bu işlem kendi kendine imzalı bir sertifika oluşturur; resmî elektronik mühür veya NES değildir. Kurum adı doğrulanmış kimlik anlamına gelmez. Özel anahtarınızı saklayın.',parent=self.window):return
        name=simpledialog.askstring('İsim','Sertifika sahibi adı:',parent=self.window)
        if not name:return
        org=simpledialog.askstring('Kurum','Kurum adı:',initialvalue=PUBLISHER,parent=self.window)
        if not org:return
        password=simpledialog.askstring('Parola','En az 12 karakter; güçlü benzersiz parola:',show='*',parent=self.window)
        if password is None:return
        confirmation=simpledialog.askstring('Parola doğrulama','Parolayı tekrar yazın:',show='*',parent=self.window)
        if password!=confirmation:return messagebox.showerror('Parola','Parolalar eşleşmedi.',parent=self.window)
        p12=self.save('Özel anahtar – paylaşmayın','yerel-kimlik.p12','.p12',CERT)
        if not p12:return
        pem=self.save('Açık sertifika – alıcıyla paylaşılabilir','acik-sertifika.pem','.pem',PEM)
        if not pem:return
        fp=self.execute(lambda:create_local_identity(p12,pem,password,name,org))
        if fp:messagebox.showinfo('Yerel kimlik oluşturuldu',f'Özel anahtar: {p12}\nAçık sertifika: {pem}\nSHA-256: {fp}\n\nParmak izini bağımsız güvenilir kanaldan paylaşın. .p12 dosyasını paylaşmayın.',parent=self.window)
