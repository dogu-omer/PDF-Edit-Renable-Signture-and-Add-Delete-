# PDF Studio 5.1.0 — Test raporu

Tarih: 13.12.2026. Önceki 5.0.1 arşivinden türetilen çok platformlu sürüm adayı.

- Linux test ortamında `python -m unittest discover -s tests -v`: 43 test, 0 hata.
- `tests/gui_smoke.py`: uygulama, PDF önizleme, içerik ve kart paneli başarılı.
- `tests/gui_v5.py`: grafik düğmeleri, seçili sayfa, metin/resim düzenleme, geri alma, kayıt, kart paneli başarılı.
- `src/pdf_studio.py --smoke-test`: başarılı (sanal Linux ekranı).
- Önceki `issuerSerial` regresyonları dahil; RSA/ECDSA, PAdES/CAdES bütünlüğü, değiştirilmiş içerik, PKCS#12 ve taklit PKCS#11 kartı kontrolleri başarılı.
- Windows/macOS sürücü yolu testleri Linux'ta taklit girdiler ile yapılmıştır; Windows ve macOS üzerinde gerçek native test yapılmamıştır.
- Fiziksel AKİS, İmzager, EYP, zaman damgası, 5070 uygunluk ve Windows Authenticode/macOS notarization doğrulaması yoktur. Native paketler GitHub Actions veya ilgili işletim sisteminde üretilmelidir.
