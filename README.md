# ÖMER DOĞU PDF & E-İmza Studio

**Sürüm:** 5.1.0 — çok platformlu sürüm adayı (13.12.2026)  
**Yayıncı:** Ömer DOĞU Bilişim Müh. Yazılım AI Danışmanlık Hizmetleri  
**Kaynak lisansı:** GNU GPL v3 (`GPL-3.0-only`)  
**Depo:** https://github.com/dogu-omer/PDF-Edit-Renable-Signture-and-Add-Delete-

Yerel çalışan Türkçe PDF sayfa ve içerik düzenleyicisi ile kriptografik belge imzalama aracı. Bu sürüm 5.0.1 kod tabanını korur; imzalama ve doğrulama bileşenlerini Windows/macOS için uyarlayan teknik sürüm adayıdır. TÜBİTAK/BTK onayı veya 5070 uygunluk belgesi değildir.

## Özellikler

- Birleştirme, ayırma, sayfa sıralama/silme/döndürme, önizleme, görsel imza/kaşe.
- İçerik editörü: seçilen alandaki metin ve resmi ekleme, silme, değiştirme; Türkçe karakter; geri alma; farklı kaydetme. OCR, otomatik paragraf akışı ve güvenli redaksiyon sertifikasyonu yoktur.
- PKCS#12 ve kullanıcı tarafından kurulmuş PKCS#11/AKİS ile RSA/ECDSA temel imza, CAdES ayrık `.p7s`, deneysel tek imzalı PDF (`ETSI.CAdES.detached`).
- `SigningCertificateV2/ESSCertIDv2/issuerSerial`: sertifikanın gerçek CA DN ve seri numarası kullanılır. 5.0.1 düzeltmesi korunur, yazılım sertifikası aynı CMS motoruna geçirilir.
- Yerel test kimliği, sertifika parmak izi, kök/ara CA deposu ve açıkça seçilen güven zinciri. Matematiksel bütünlük, güven zinciri, iptal kontrolü ve hukuki nitelik farklı kontrollerdir.
- Gelişmiş pyHanko zaman damgası/görünür imza adaptörü deneysel; XAdES, LT/LTA ve yerel EYP üretimi tamamlanmamıştır. EYP 1.3 için kurulu lisanslı İmzager Kurumsal açılabilir.

## Platformlar ve kurulum

| Platform | Kaynaktan çalışma | Yerel paket | Durum |
|---|---|---|---|
| Ubuntu 26.04 x64/arm64 | Sistem Python | `.deb` | Debian/Linux test ortamında kaynak ve paket kontrolü; Ubuntu cihaz kabulü bekleniyor |
| Windows 11 x64 | Python 3.12 + Tk | Portable ZIP / Inno Setup `.exe` | Yerel derleme ve donanım testi gerekli |
| macOS Intel | Python 3.12 + Tk (x86_64) | `.app` / `.dmg` | Yerel derleme ve donanım testi gerekli |
| macOS Apple Silicon | Python 3.12 + Tk (arm64) | `.app` / `.dmg` | Yerel derleme ve donanım testi gerekli |

### Ubuntu

```bash
sudo apt update
sudo apt install ./dist/pdf-birlestirici_5.1.0-3_all.deb
pdf-studio
pdf-studio --diagnose
```

Ubuntu 26 hedeflenir; Universe deposu ve yeni PyMuPDF gerekir. DEB paketi uygulamanın önceki paket adını korur. Eski sürüm üzerine yükseltme mümkündür. App Center yerel paketlerde lisans/yayıncı alanlarını göstermeyebilir; imzalı APT deposu ayrıca gerekir.

### Windows 11 x64

Python 3.12 x64 (Tk dahil) ve güvenilir bir OpenSSL 3.x kurulumu gerekir. AKİS sürücüsünü kullanacağınız mimariye uygun olarak TÜBİTAK'tan kurun. PowerShell'de proje klasöründe:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-card.txt
.\.venv\Scripts\python.exe src\pdf_studio.py
```

OpenSSL bulunmazsa kendi güvenilir kurulumunuzun yolunu oturumda ayarlayın:

```powershell
$env:OD_OPENSSL_PATH = 'C:\Program Files\OpenSSL-Win64\bin\openssl.exe'
.\.venv\Scripts\python.exe src\pdf_studio.py --diagnose
```

Windows native derleme: Inno Setup 6 ve PyInstaller gerekir; aşağıdaki komut hedef Windows ortamında çalıştırılır.

```powershell
.\.venv\Scripts\python.exe -m pip install 'pyinstaller>=6,<7'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe packaging\build_native.py
```

Portable ZIP içindeki `.exe` tek başına taşınamaz; bütün klasörü çıkarın. Kurulum `.exe` mevcutsa kurulum sihirbazını kullanın. Bunlar OpenSSL ve gerçek AKİS sürücüsünü içermez. Windows Authenticode imzası olmadan SmartScreen uyarısı görülebilir.

### macOS Intel ve Apple Silicon

Python.org veya güvenilir paket yöneticisinden Python 3.12 ve Tk kurun. Homebrew kullanıyorsanız `brew install openssl@3`. Python, AKİS ve uygulama mimarileri aynı olmalıdır. `uname -m` mimariyi gösterir.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-card.txt
.venv/bin/python src/pdf_studio.py
.venv/bin/python src/pdf_studio.py --diagnose
.venv/bin/python -m pip install 'pyinstaller>=6,<7'
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python packaging/build_native.py
```

DMG, hedef mimaride derlenir. OpenSSL yolu gerektiğinde `export OD_OPENSSL_PATH="$(brew --prefix openssl@3)/bin/openssl"` (terminalden başlatılan uygulama için). Finder'dan açılan uygulama yaygın Homebrew yollarını otomatik arar. Apple Developer ID ve notarization olmadan Gatekeeper uyarısı çıkabilir; güvenlik kontrolünü genel olarak kapatmayın.

## İçerik düzenleme

Ana pencerede **İçerik editörü** → PDF seç → mevcut metin veya görsele tıklayın ya da alanı çizerek yeni içerik ekleyin → işlemi seçin → Farklı kaydet. Metin sığmazsa alanı büyütün veya puntoyu küçültün. Seçilen alandaki karakterler kaldırılır; sayfanın diğer içeriği yeniden akmaz. Görsel silme/değiştirme için görselin tümünü seçin. Döndürülmüş sayfayı 0° yapın. Önce düzenleyin, sonra imzalayın; önceki imzalar yeniden yazımla geçersiz olabilir. İmzalı orijinali muhafaza edin.

## AKİS ve sertifikalar

1. [Resmî AKİS sürücüleri](https://akiskart.bilgem.tubitak.gov.tr/destek/) veya [Kamu SM sürücü servisi](https://kamusm.bilgem.tubitak.gov.tr/islemler/surucu_yukleme_servisi/) üzerinden doğru sürücüyü kurun. Program sürücüleri yeniden dağıtmaz.
2. AKİS / EYP panelinde otomatik bulunan yolu kontrol edin veya güvenilir `akisp11.dll` / `libakisp11.so` / `libakisp11.dylib` dosyasını seçin. Kütüphane mimarisini doğrulayın; Windows x64 için SysWOW64 kullanılmaz. macOS arm64 için arm64 kütüphane gerekir.
3. Kartı kontrol et, kart etiketi ve sertifika ID seçimi. PIN sadece işlem sırasında sorulur, saklanmaz. Temel imza için TSA boş ve görünür imza kapalı olmalı. PAdES veya CAdES imzala; asıl belgeyi ve farklı çıktı yolunu seçin. Yanlış PIN'i tekrar tekrar denemeyin.
4. [Resmî Kamu SM sertifika deposundan](https://kamusm.bilgem.tubitak.gov.tr/depo/sertifikalar/depo.jsp) alınan kökleri bağımsız parmak izi kontrolüyle yükleyin; ara CA'ları ayrı tutun. Çevrimdışı doğrulama iptal durumunu belirlemez. Çevrimiçi pyHanko adaptörü deneysel.
5. İmzager'de yeni imzayı yeniden doğrulayın. Daha önce imzalanmış PDF'nin `issuerSerial` alanı sonradan değiştirilemez; imzasız belgeyi yeniden imzalayın. Gerçek AKİS, İmzager ve BTK/ETSI profil kabulü henüz doğrulanmamıştır.

## EYP ve 5070

Yerel `.eyp` üretimi yoktur. Kurulu ve lisanslı İmzager Kurumsal başlatıcısını seçerek EYP işlemini orada tamamlayın. [Resmî teknik rehber ve API](https://tccb.tr/resmiyazisma/eyp/ciktilar/). Belge bütünlüğü tek başına güvenli e-imza veya nitelikli elektronik mühür anlamına gelmez. Kendi kendine imzalı kimlik, test amaçlıdır. Nitelikli e-imza, mevzuat, sertifika, güvenli imza oluşturma aracı ve uygun doğrulama süreçlerine bağlıdır.

## Kaynak yapısı ve test

`src/`: ana Tkinter uygulaması, PDF sayfa motoru, içerik editörü, PKCS#12/CMS/PAdES motoru, PKCS#11 adaptörü, platform keşfi, UI ve tanılama. `tests/`: birim/regresyon ve grafik arayüz testleri. `packaging/`: DEB, Inno Setup ve PyInstaller yerel derleme. `.github/workflows/`: hedef platformlarda derleme adayı ve test iş akışı.

```bash
python -m unittest discover -s tests -v
python src/pdf_studio.py --smoke-test
# Linux sanal ekranında:
PYTHONPATH=src:. xvfb-run -a python tests/gui_smoke.py
xvfb-run -a python tests/gui_v5.py
```

Linux sonuçları için `TEST-RESULTS.md`; platform kabul ölçütleri için `docs/RELEASE-CHECKLIST.md`. Yerel testler Windows/macOS native derleme veya gerçek AKİS kart kabulü değildir. GitHub Actions dosyası derleme adayı üretir; imzasız binary otomatik olarak kararlı sürüm olarak yayımlanmaz.

## Lisans, güvenlik ve dağıtım

GPL-3.0-only kaynak lisansı, `LICENSE`. [THIRD-PARTY.md](THIRD-PARTY.md) üçüncü taraf lisans/karşılık gelen kaynak değerlendirmesi; PyMuPDF AGPL/ticari lisanslıdır. [SECURITY.md](SECURITY.md) güvenlik. PIN, özel anahtar, kişisel sertifika, müşteri belgesi ve yerel ayarlar GitHub'a konulmamalıdır. Yayıncı metadata'sı kod imzalama sertifikası değildir. Her platformda imzalı yazılım dağıtımı ayrı süreçtir.

## Windows MSI / Debian 13 paketleme

- Windows x64: EXE (Inno Setup), portable ZIP, MSI (WiX 5.0.2; makine genelinde kurulum). EXE ve MSI alternatif kurulum biçimleridir; ikisini birlikte kurmayın.
- Debian 13: `bash packaging/build-deb.sh` ile `dist/pdf-birlestirici_5.1.0-3_all.deb` oluşturulur; sistem paketleri kullanılır. GitHub Actions Debian 13 konteynerinde regresyon ve kurulu arayüz testlerini çalıştırır.
- [Derleme sonuçları](../../actions) ve [Releases](../../releases): başarılı paketler ve SHA-256 dosyaları. Native paketlerin herkese açık yayınından önce üçüncü taraf lisans/kaynak yükümlülükleri incelenmelidir. Bu paketler AKİS/İmzager veya 5070 kabul belgesi değildir.
