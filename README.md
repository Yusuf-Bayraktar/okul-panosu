# Okul Panosu

Kocaeli Fen Lisesi (KFL) için hazırlanmış dijital okul panosu. Okuldaki bir ekranda tam ekran çalışır; saati, zil durumunu, YKS'ye kalan günü, hava durumunu, duyuruları, günün yemeğini ve nöbetçi öğretmenleri tek ekranda gösterir. Yemek ve nöbet listelerini Excel dosyalarından okur.

## Özellikler

- **Tarih ve saat**, saniyede bir güncellenir
- **Zil sistemi:** O anki ders/teneffüs ve bir sonraki zile kalan süre. Her gün için ayrı zil programı tanımlanabilir.
- **YKS sayacı:** Okul açılışından YKS'ye kadar geçen sürenin göstergesi ve kalan gün sayısı
- **Hava durumu:** Kocaeli için anlık sıcaklık ve durum ([Open-Meteo](https://open-meteo.com), anahtar gerekmez)
- **Duyurular:** `duyurular/` klasörüne konan görseller; klasör boşsa okulun web sitesindeki duyurular
- **Yemek menüsü:** O saatteki öğün: 07.00-09.00 kahvaltı, 09.00-14.00 öğle, 14.00-20.00 akşam yemeği. 20.00'den sonra "Öğünler bugünlük bitti" yazar.
- **Nöbetçi öğretmenler:** Günün kat nöbetçileri, bayan nöbetçi ve belletmenler
- **Özlü sözler:** Ayarlardaki listeden rastgele bir söz

Duyuru ve özlü söz her 25 saniyede, hava durumu 10 dakikada, okul sitesi 30 dakikada bir yenilenir. Yemek kartı öğün saati, nöbet kartı gün değişince güncellenir; uzun listelerde yazı karta sığacak kadar küçülür.

## Kurulum

Python 3.14 gerekir. Proje [uv](https://docs.astral.sh/uv/) ile yönetilir:

```bash
uv sync
```

uv kullanmıyorsanız bağımlılıkları pip ile kurabilirsiniz:

```bash
pip install pandas openpyxl ttkbootstrap pillow tzlocal requests beautifulsoup4 pdfplumber
```

## Çalıştırma

```bash
uv run python okul_panosu_main.py
```

Pano tam ekran açılır. Ayarlar ve veriler (`settings.json`, `veri/`, `duyurular/`) bu dosyanın bulunduğu klasörden okunur. Proje klasöründeyken `uv run pano` komutu da aynı işi yapar; bu komut ayarları içinde bulunulan klasörden okur.

| Kısayol | İşlev |
|---|---|
| `F11` | Tam ekranı aç / kapat |
| `Esc` | Pano ile ayarlar ekranı arasında geçiş |

## Ayarlar

Tüm ayarlar `settings.json` dosyasında tutulur. Bu ayarlar programdaki ayarlar ekranından da değiştirilebilir; değişikliklerin uygulanması için programı yeniden başlatmak gerekir. Dosya yoksa varsayılan ayarlarla oluşturulur.

| Anahtar | Açıklama |
|---|---|
| `okul_adi`, `title` | Ekranda görünen okul adı ve pencere başlığı |
| `bg_theme` | ttkbootstrap teması (ör. `solarized-dark`) |
| `files.yemek_listesi` | Yemek listesi Excel dosyası |
| `files.nobetci_listesi` | Nöbetçi listesi Excel dosyası |
| `files.duyuru_klasor` | Elle eklenen duyuru görsellerinin klasörü (varsayılan `duyurular`) |
| `files.resim_klasor` | Siteden indirilen duyuru görsellerinin klasörü |
| `dates.okul_acilis`, `dates.yks` | YKS sayacı için başlangıç ve sınav tarihi (`GG.AA.YYYY`) |
| `days`, `ziller` | Günler ve her günün zil programı (`"1.Ders": "09:00"` biçiminde) |
| `sozler` | Özlü sözler listesi |

Dosya yolları göreli verilebilir (ör. `veri/martyemeklistesi2.xlsx`). Göreli yollar proje klasörüne göre çözülür; böylece aynı ayarlar Windows'ta ve macOS'ta çalışır. Yol bulunamazsa program açılışta dosya seçmenizi ister.

## Duyurular

Duyuru göstermek için görselleri `duyurular/` klasörüne koyun (`.png`, `.jpg`, `.gif`, `.bmp`, `.webp`). Pano klasörü her 25 saniyede bir kontrol eder, yeniden başlatmak gerekmez.

- Başlık dosya adından alınır: `01_Veli Toplantısı.jpg` ekranda "Veli Toplantısı" olarak görünür. Baştaki sayı yalnız sırayı belirler, `_` boşluğa çevrilir.
- Görseller dosya adı sırasıyla döner ve oranı bozulmadan sığdırılır.
- Klasörde görsel yoksa duyurular okulun web sitesinden alınır. Site de erişilemezse son alınan duyurular, hiç yoksa "Duyuru bulunamadı" gösterilir.

## Yemek ve nöbet listeleri

Okulun yayımladığı aylık PDF listeleri, `araclar/` altındaki betiklerle Excel'e çevrilir:

```bash
uv run python araclar/pdf_to_excel_yemekler.py
```

```bash
uv run python araclar/pdf_to_excel_nobetciler.py
```

Betikler PDF'leri `veri/` klasöründen okur ve Excel dosyasını yine oraya yazar. Dosya adları her betiğin sonundaki `__main__` bloğunda yer alır.

Panonun beklediği sütunlar:

- **Yemek listesi:** `TARİH`, `KAHVALTI`, `ÖĞLEN`, `AKŞAM`, `ARA ÖĞÜN`. Yemekler hücre içinde `/` ile ayrılır.
- **Nöbetçi listesi:** `Tarih` ile 1. kat, 2. kat, belletmen, bayan nöbetçi ve bayan belletmen sütunları. Başlıklar farklı yazılabilir (`1. KAT` veya `1. Kat Nöbetçi Bay Öğretmen` gibi); pano bunları kendisi eşler. Boş olan satırlar kartta gösterilmez.

Tarihler `GG.AA.YYYY` biçiminde olmalıdır.

## Geliştirme

```bash
uv run pytest
```

```bash
uv run ruff check .
```

Testler arayüzü açmaz; zil, yemek ve nöbet, ayarlar, duyurular ve PDF dönüşümünü dener. Arayüz dışındaki modüller tkinter'a bağlı değildir.

## Dosya Yapısı

```
okul_panosu_main.py   Panoyu başlatan dosya
src/pano/             Kod
  ayarlar.py          settings.json okuma/yazma, dosya yolları
  veri.py             Yemek ve nöbetçi listelerini okuma
  zil.py              Zil programı ve kalan süre
  kaynaklar.py        Hava durumu ve duyurular (klasör ve okul sitesi)
  arayuz.py           Pano ve ayarlar ekranı
tests/                pytest testleri
settings.json         Ayarlar
duyurular/            Elle eklenen duyuru görselleri
Resimler/             Siteden indirilen duyuru görselleri
veri/                 Yemek ve nöbetçi listeleri (PDF ve Excel)
araclar/              PDF listelerini Excel'e çeviren betikler
belgeler/             Tasarım görselleri, sunum ve duyuru belgeleri
ui_denemesi/          Kart tabanlı koyu arayüz denemesi (kendi settings.json'u ile)
eski_surum/           Önceki sürüm (okulPanosu.py)
denemeler/            Deneme betikleri ve geçici dosyalar
plan.md               Yol haritası
```

## Yol Haritası

Planlanan geliştirmeler ve yapılanlar [plan.md](plan.md) dosyasındadır.

## Geliştirenler

Yusuf Bayraktar ve Yusuf Hasan Onkun
