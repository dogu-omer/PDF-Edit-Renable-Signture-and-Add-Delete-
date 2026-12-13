# PDF Edit

Linux üzerinde PDF sayfalarını ve seçilebilir metni düzenlemek için komut satırı aracı.

## Kurulum

Python 3.10 veya üzeri, `venv` ve Türkçe karakterler için DejaVu Sans yazı tipi
gereklidir (örneğin Debian/Ubuntu'da `python3-venv` ve `fonts-dejavu-core`).

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python pdf_edit.py --help
```

## Kullanım

Sayfa numaraları 1'den başlar. Çıktı dosyası önceden var olmamalıdır; giriş
dosyaları değiştirilmez.

```sh
# Başka bir PDF'nin sayfalarını 2. sayfadan önce ekle (atılmazsa sona eklenir).
python pdf_edit.py insert belge.pdf eklenecek.pdf sonuc.pdf --before 2
# Sayfaları belirtilen sırada ayrı bir PDF'ye çıkar.
python pdf_edit.py extract belge.pdf secilen.pdf --pages 3 1
# Sayfaları sil.
python pdf_edit.py delete belge.pdf kalan.pdf --pages 2 4
# Bir sayfaya metin ekle (koordinatlar sayfanın sol üstünden PDF noktasıdır;
# y, metnin taban çizgisidir).
python pdf_edit.py add-text belge.pdf yazili.pdf --page 1 --x 72 --y 120 --text "Merhaba"
# Seçilebilir metnin eşleşmelerini değiştir veya boş metinle sil.
python pdf_edit.py replace-text belge.pdf yeni.pdf --page 1 --find "Eski" --text "Yeni"
python pdf_edit.py replace-text belge.pdf silinmis.pdf --page 1 --find "Eski" --text ""
```

Metin komutları varsayılan olarak `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`
kullanır; başka bir TrueType yazı tipi `--font` ile belirtilebilir. Metin eklerken
boyut `--size` ile ayarlanabilir. Komuta özel seçenekler için örneğin
`python pdf_edit.py add-text --help` çalıştırın.

## Sınırlar

- Bu araç tam özellikli görsel bir PDF editörü değildir. Metin değiştirme,
  seçilebilir metni arar, bulunduğu alanı siler ve yeni metni o alana yerleştirir;
  özgün yazı tipi ve biçimlendirme korunmaz. Yeni metin alana sığmazsa işlem
  başarısız olur. Silme alanıyla kesişen komşu karakterler de silinebilir;
  sonucu kontrol edin.
- Taranmış sayfalardaki görüntü metni için OCR yapılmaz. Parola korumalı
  PDF'ler desteklenmez. Hassas veri temizliği için çıktının bütün içeriğini
  ayrıca doğrulayın.
- PDF'yi değiştirmek mevcut dijital imzaları geçersiz kılabilir. E-imza,
  PAdES ve CAdES imzalama henüz uygulanmamıştır.

Testleri çalıştırmak için: `python -m unittest discover -s tests -v`.
