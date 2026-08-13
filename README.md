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

- `okul_panosu.py` — çoğu özelliğin bulunduğu ana dosya
- `settings.json` — ayarların kaydedildiği dosya
- `Resimler/` — duyuru için indrilen resimlerin depolandığı klasör