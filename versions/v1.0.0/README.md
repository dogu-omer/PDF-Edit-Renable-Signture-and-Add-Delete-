# PDF Birleştirici 1.0
Ubuntu 26.04 / 26.10 için Python 3, Tkinter ve pypdf ile hazırlanmış yerel uygulama.

## Kurulum
Arşivi çıkarın, klasörde terminal açın:

```bash
sudo apt update
sudo apt install python3-tk python3-pypdf
bash kur.sh
```
Uygulamalar menüsünde **PDF Birleştirici** arayın. Kurulum olmadan çalıştırmak için `/usr/bin/python3 pdf_birlestirici.py` komutunu kullanın.

## Kullanım
PDF ekle ile en az iki dosya seçin. Bir satırı seçip Yukarı/Aşağı ile sıralayın. Kaldır, seçili satırları listeden çıkarır; diskteki dosyaları silmez. Birleştir ve kaydet ile yeni bir PDF oluşturun. Kaynak PDF'nin üzerine yazma engellenir. Var olan başka bir çıktı dosyası seçilirse kayıt iletişim kutusundaki üzerine yazma uyarısını kontrol edin.

## Sınırlar
Şifreli PDF'ler desteklenmez. Dijital imzalar yeni PDF'de geçerli imza olarak korunmaz; imzalı orijinalleri ayrıca saklayın. Yer imleri içe aktarılmaz. Formlar, PDF/A uygunluğu ve özel PDF özellikleri garanti edilmez. Çok büyük belgelerde arayüz işlem sırasında bekleyebilir. Program ağ erişimi kullanmaz. Kurulum için paket indirmek gerekebilir.

## Testler
`/usr/bin/python3 -m unittest -v` (kaynak klasöründe). Altı birleştirme testi ve sanal Linux ekranında temel GUI işlemleri kontrol edilmiştir. Kullanıcının Ubuntu 26 bilgisayarında test edilmemiştir.

## Kaldırma
`bash kaldir.sh`
