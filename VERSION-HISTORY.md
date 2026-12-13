# Sürüm geçmişi

Ömer DOĞU Bilişim Müh. Yazılım AI Danışmanlık Hizmetleri

| Sürüm | Geliştirme aşaması |
|---|---|
| 1.0.0 | PDF birleştirme |
| 1.1.0 | Ubuntu DEB paketleme |
| 2.0.0 | Sayfa düzenleme ve görsel imza |
| 3.0.0 | Kriptografik PDF/CAdES imzalama |
| 4.0.0 | İçerik editörü ve AKİS adaptörü |
| 5.0.0 | İçerik ve kart imzalama düzeltmeleri |
| 5.0.1 | SigningCertificateV2 issuerSerial uyumluluk düzeltmesi |
| 5.1.0 | Tam kaynak kodu, platforma özgü sürücü/OpenSSL keşfi, Windows/macOS native derleme adayları ve kurumsal belgeler |

Bu kayıt, sürüm arşivlerinin gelişim geçmişini açıklamaktadır; GitHub Releases yüklemesinin tamamlandığını göstermez. Eski sürümler tarihsel amaçlıdır. Gerçek İmzager kabul testi, EYP üretimi ve 5070 uygunluk doğrulaması henüz tamamlanmamıştır.

## 5.1.0 kaynak yayını

5.1.0 kaynakları `main` ve `release/5.1.0` dallarında yayımlanmıştır. [README](README.md), [kaynaklar](src/), [testler](tests/), [paketleme](packaging/) ve [kabul planı](docs/RELEASE-CHECKLIST.md) erişilebilir. Bu kaynak yayını kararlı veya mevzuatça sertifikalı bir binary yayını değildir. İlk native derleme [checkout aşamasında başarısız olmuştur](https://github.com/dogu-omer/PDF-Edit-Renable-Signture-and-Add-Delete-/actions/runs/49159401563). [Düzeltilmiş iş akışı](https://github.com/dogu-omer/PDF-Edit-Renable-Signture-and-Add-Delete-/actions/runs/49159519033) yeniden tetiklendi; sonuçlar Actions üzerinden izlenmelidir. Windows/macOS donanım ve mevzuat kabulü açık kalmaktadır.

### Native build corrections

- Git SHA-256 checkout verified on all three native runners.
- Fixed incompatible cryptography / pyHanko requirements and updated Windows OpenSSL path discovery.
- Native build workflow runs regression and smoke tests and prepares a draft release only if all three jobs succeed. Public binary distribution requires third-party license and corresponding-source review. Hardware acceptance remains outstanding.

### Windows MSI / Debian 13

Added WiX MSI packaging, installation and removal tests, Debian 13 container regression and installed GUI tests, SHA-256 manifests, and Debian-only prerelease automation. Native public binary release remains gated on third-party license review. Build status is tracked by Actions; no claim of successful release until assets exist.
