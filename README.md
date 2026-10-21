# ****Okul Panosu****

KFL adına yapılmış bir okul panosu projesi. içerisinde birçok özellik barındırır ve kullanımı oldukça kolaydır. Verileri excel dosyalarından okur.

## **Özellikler**

- Hava Durumu
- Güncel duyurular
- Zil Sistemi
- YKS'ye kalan gün metriği
- Yemekhanedeki günün menüsü
- Okul/Yurt nöbetçi öğretmenlerin listesi
- Tarih ve Saat
- Özlü sözler bölümü

## **Kurulum**

```bash
pip install pandas ttkbootstrap tzlocal requests openpyxl bs4 --break-system-packages
```

## **Dosya Yapısı**

- `okul_panosu_main.py` — panonun ana dosyası (`python okul_panosu_main.py`)
- `settings.json` — ayarların kaydedildiği dosya; göreli dosya yolları ana dosyanın klasörüne göre çözülür
- `Resimler/` — duyuru için indirilen resimlerin depolandığı klasör
- `veri/` — yemek ve nöbetçi listeleri (okulun PDF'leri ve panonun okuduğu Excel dosyaları)
- `araclar/` — PDF listelerini Excel'e çeviren betikler (`pdf_to_excel_yemekler.py`, `pdf_to_excel_nobetciler.py`)
- `belgeler/` — tasarım görselleri, sunum ve duyuru belgeleri
- `ui_denemesi/` — farklı bir arayüz denemesi (`okul_panosu_yeni.py`)
- `eski_surum/` — önceki sürüm (`okulPanosu.py`)
- `denemeler/` — küçük deneme betikleri ve geçici dosyalar
- `src/pano2024/` — ileride taşınacak paket yapısı