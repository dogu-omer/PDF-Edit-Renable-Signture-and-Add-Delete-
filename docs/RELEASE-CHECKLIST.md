# Sürüm kabul planı — 5.1.0

Durum: teknik sürüm adayı. Yayıncı: Ömer DOĞU Bilişim Müh. Yazılım AI Danışmanlık Hizmetleri.

## Teknik kabul
- [ ] Windows x64 temiz makinede portable EXE ve kurulum EXE, kaldırma, Türkçe dosya adları, tüm regresyonlar.
- [ ] macOS Intel ve ARM64 üzerinde DMG bağlama, uygulamayı açma, OpenSSL/AKİS mimarisi, regresyonlar.
- [ ] Ubuntu 26 gerçek cihaz kurulumu ve App Center gösterimi.
- [ ] PAdES ve CAdES: gerçek AKİS kartı, doğru sertifika/anahtar, yanlış PIN ve iptal, yeni çıktı, farklı belge ve tam kapsam; İmzager 2.10.7 kontrolü (issuerSerial dahil).
- [ ] Güven zinciri, zaman damgası ve iptal durumunun bağımsız testleri; gerekirse BTK/ETSI profilleri ve ilgili nitelik değerlendirmesi.
- [ ] İmzalı belgenin düzenleme sonrası tekrar imzalanması; mevcut imzanın korunacağına ilişkin yanlış beklentinin engellenmesi.
- [ ] OpenSSL, Python, tüm bağımlılıklar için güvenlik güncellemesi ve lisans envanteri; dağıtım öncesi karşılık gelen kaynak ve lisans yükümlülükleri.
- [ ] Windows Authenticode, macOS Developer ID/notarization, Linux GPG/APT imzaları ve doğrulanmış yayıncı anahtarları.
- [ ] SHA-256 özetleri, kaynak commit, test raporları ve kullanıcı kılavuzu; GitHub Releases yalnızca kabul sonrasında.

## Standartlar ve kaynaklar
- RFC 5035: https://www.rfc-editor.org/rfc/rfc5035
- TÜBİTAK AKİS: https://akiskart.bilgem.tubitak.gov.tr/destek/
- EYP teknik rehber: https://tccb.tr/resmiyazisma/eyp/ciktilar/
- GitHub hosted runners: https://docs.github.com/en/actions/reference/runners/github-hosted-runners
- PyInstaller: https://pyinstaller.org/en/stable/usage.html

Bu yazılımın kaynak kodunun yayımlanması, resmi kurum sertifikasyonu veya nitelikli elektronik imza uygunluk belgesi değildir.
