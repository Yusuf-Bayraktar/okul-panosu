# Yol Haritası

Okul panosunun bundan sonraki adımları. Kod `src/pano/` paketinde, `okul_panosu_main.py` onu başlatır; hedef platform Windows, ancak kod macOS'ta da çalışmalı.

## Kısa vade

- [x] **Nöbetçi listesi sütunları:** Pano `1. KAT`, `2. KAT` ve `BELLETMEN` sütunlarını arıyor. `araclar/pdf_to_excel_nobetciler.py` ise `1. Kat Nöbetçi Bay Öğretmen` gibi uzun adlar üretiyor; bu yüzden 2026 listeleriyle nöbetçi kartı boş kalıyor. Sütun adları tek bir yerde eşlenmeli ve okulun PDF'lerindeki farklı başlıklara dayanıklı olmalı.
- [x] **Bayan öğretmen nöbetleri:** `Nöbetçi Bayan Öğretmen` ve `Belletmen Bayan Öğretmen` sütunları okunup karta eklenmeli.
- [x] **`Resimler/` görselleri:** Pano her açılışta duyuru görsellerini yeniden indirdiği için `Resimler/img_*.png` dosyaları sürekli değişmiş görünüyor. Depodan çıkarılıp `.gitignore`'a eklenmeli.
- [x] **Ayar ekranından seçilen dosyalar:** Dosya seçici mutlak yol kaydediyor. Seçilen dosya proje klasörü içindeyse göreli yol olarak kaydedilmeli; böylece ayarlar Windows ve macOS arasında taşınabilir kalır.

## Orta vade

- [x] **Tüm öğünler:** Yemek kartında şimdilik yalnızca öğle yemeği gösteriliyor. Kahvaltı, akşam yemeği ve ara öğün de eklenmeli (veri zaten okunuyor).
- [x] **Duyurular için sağlam bir yöntem:** Şu an okul sitesinin HTML'i belirli CSS sınıflarına göre ayrıştırılıyor ve kodda sabit bir çerez değeri var. Site değişirse pano yer tutucu görsel gösteriyor. RSS/duyuru akışı, elle yönetilen bir duyuru klasörü veya benzeri daha kararlı bir kaynağa geçilmeli.
- [x] **Hava durumu:** weather.com HTML ayrıştırması kırılgan; Open-Meteo zaten yedek olarak kullanılıyor. Doğrudan Open-Meteo'ya geçilip weather.com kısmı kaldırılabilir.

## Uzun vade

- [x] **Paket yapısına geçiş:** Kod `src/pano/` paketine taşındı, `uv run pano` komutu panoyu başlatıyor:
  - `ayarlar.py`: `settings.json` okuma, yazma ve varsayılanlar
  - `veri.py`: yemek ve nöbetçi Excel okuma
  - `zil.py`: zil programı ve kalan süre hesabı
  - `kaynaklar.py`: hava durumu ve duyuru çekme
  - `arayuz.py`: Tkinter/ttkbootstrap ekranları
- [x] **Global değişkenlerin azaltılması:** Arayüz bileşenleri ve durum `Pano` sınıfında; mantık arayüzden ayrı test edilebiliyor.
- [x] **Testler:** Zil hesabı, tarih eşleştirme, ayarlar, duyurular, hava durumu ve PDF'ten Excel'e dönüşüm için `tests/` altında `pytest` testleri var.
- [ ] **UI denemesi:** `ui_denemesi/` altındaki kart tabanlı koyu arayüz beğenilirse ana sürüme taşınmalı; aksi halde arşivlenmeli. `okul_panosu_yeni.py` ve `okul_panosu_yeni_ui.py` birebir aynı, biri silinebilir.

## Temizlik

- [x] `eski_surum/` (önceki sürüm ve çalışması için gereken dosyalar) ve `archive/` (Pano 1, Pano2023, Pano2) repo dışındaki `../pano-archive/` klasörüne taşındı.
- [x] `denemeler/` olduğu gibi `../pano-archive/denemeler/` klasörüne taşındı.
- [x] `pyproject.toml` içine `pillow` doğrudan bağımlılık olarak eklenmeli ve proje açıklaması doldurulmalı.
