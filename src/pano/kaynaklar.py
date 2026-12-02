"""İnternetten ve klasörlerden gelen veriler: hava durumu ve duyurular.

Bu modül arayüze dokunmaz. Ağ istekleri ya önbelleklidir (hava durumu) ya da
arka plan thread'inde çalışır (site duyuruları); böylece pano donmaz.
"""

import datetime
import os
import re
import threading
from io import BytesIO
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from PIL import Image

# ---------- Hava durumu ----------

HAVA_KODLARI = {
    0: "Açık",
    1: "Çoğunlukla açık",
    2: "Parçalı bulutlu",
    3: "Kapalı",
    45: "Sisli",
    48: "Kırağılı sis",
    51: "Çiseleme",
    53: "Çiseleme",
    55: "Yoğun çiseleme",
    56: "Dondurucu çiseleme",
    57: "Dondurucu çiseleme",
    61: "Hafif yağmurlu",
    63: "Yağmurlu",
    65: "Kuvvetli yağmur",
    66: "Dondurucu yağmur",
    67: "Dondurucu yağmur",
    71: "Hafif kar",
    73: "Kar yağışlı",
    75: "Kuvvetli kar",
    77: "Kar taneli",
    80: "Sağanak",
    81: "Sağanak",
    82: "Kuvvetli sağanak",
    85: "Kar sağanağı",
    86: "Kuvvetli kar sağanağı",
    95: "Gök gürültülü",
    96: "Dolu ve gök gürültülü",
    99: "Dolu ve gök gürültülü",
}


class HavaDurumu:
    """Anahtarsız Open-Meteo API'sinden (sıcaklık, durum) alır.

    Open-Meteo verisi ~15 dakikada bir yenilenir; her 25 saniyede istek atmak
    hem gereksiz hem de istek sürerken arayüzü dondurur. Bu yüzden sonuç
    YENILEME_SURESI boyunca saklanır. İstek başarısız olursa son başarılı
    değer gösterilir ve bir dakika sonra tekrar denenir.
    """

    YENILEME_SURESI = datetime.timedelta(minutes=10)
    HATA_BEKLEME = datetime.timedelta(minutes=1)

    def __init__(self, enlem: float = 40.7654, boylam: float = 29.9408):
        self.enlem = enlem
        self.boylam = boylam
        self.deger: tuple[str, str] = ("—", "Bilinmiyor")
        self._sonraki_deneme: datetime.datetime | None = None

    def al(self, simdi: datetime.datetime) -> tuple[str, str]:
        if self._sonraki_deneme is not None and simdi < self._sonraki_deneme:
            return self.deger

        try:
            response = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": self.enlem,
                    "longitude": self.boylam,
                    "current": "temperature_2m,weather_code",
                    "timezone": "Europe/Istanbul",
                },
                timeout=5,
            )
            response.raise_for_status()
            current = response.json()["current"]
            self.deger = (
                f"{round(current['temperature_2m'])}°C",
                HAVA_KODLARI.get(current["weather_code"], "Bilinmiyor"),
            )
        except requests.exceptions.RequestException, KeyError, TypeError, ValueError:
            self._sonraki_deneme = simdi + self.HATA_BEKLEME
            return self.deger

        self._sonraki_deneme = simdi + self.YENILEME_SURESI
        return self.deger


# ---------- Duyurular ----------

OKUL_SITESI = "https://kocaelifenlisesi.meb.k12.tr/"
RESIM_UZANTILARI = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
_BASLIKLAR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

Duyuru = tuple[str, str]  # (başlık, görsel yolu)


def duyuru_basligi(dosya_adi: str) -> str:
    """Dosya adından başlık üretir: "01_Veli Toplantısı.jpg" -> "Veli Toplantısı"."""
    ad = os.path.splitext(dosya_adi)[0]
    ad = re.sub(r"^\d{1,3}[\s._-]+", "", ad)  # sıralama için verilen "01_" gibi ön ek
    return " ".join(ad.replace("_", " ").split()) or dosya_adi


def yerel_duyurular(klasor: str) -> list[Duyuru]:
    """Klasördeki görselleri dosya adı sırasıyla döndürür; açılamayanları atlar."""
    if not os.path.isdir(klasor):
        return []
    sonuc = []
    for ad in sorted(os.listdir(klasor), key=str.casefold):
        yol = os.path.join(klasor, ad)
        if ad.startswith(".") or not os.path.isfile(yol):
            continue
        if os.path.splitext(ad)[1].lower() not in RESIM_UZANTILARI:
            continue
        try:
            with Image.open(yol):  # yalnız başlığı okur
                pass
        except OSError:
            continue
        sonuc.append((duyuru_basligi(ad), yol))
    return sonuc


def site_duyurulari(resim_klasoru: str, site: str = OKUL_SITESI) -> list[Duyuru]:
    """Okul sitesinin ana sayfasındaki slayttan (başlık, görsel) çiftlerini indirir.

    Başlık, görselin alt metninden alınır; böylece başlık ve görsel hep aynı
    duyuruya aittir. Hata olursa nedenini yazdırır ve boş liste döndürür.
    """
    try:
        response = requests.get(site, headers=_BASLIKLAR, timeout=8)
        response.raise_for_status()
        alan = BeautifulSoup(response.text, "html.parser").select_one("div.main-carousel")
        if alan is None:
            raise ValueError("duyuru slaytı bulunamadı, sayfa yapısı değişmiş olabilir")
        gorseller = alan.select("div.item img")
    except (requests.exceptions.RequestException, ValueError) as hata:
        print(f"Duyurular siteden alınamadı: {hata}")
        return []

    os.makedirs(resim_klasoru, exist_ok=True)
    sonuc = []
    for img in gorseller:
        src = str(img.get("src") or "")
        if not src:
            continue
        baslik = " ".join(str(img.get("alt") or "").split()) or "Duyuru"
        yol = os.path.join(resim_klasoru, f"img_{len(sonuc)}.png")
        try:
            yanit = requests.get(urljoin(site, src), headers=_BASLIKLAR, timeout=8)
            yanit.raise_for_status()
            with Image.open(BytesIO(yanit.content)) as resim:
                # Önce geçici dosyaya yaz: ekranda gösterilen dosya yarım kalmasın
                resim.convert("RGB").save(yol + ".tmp", format="PNG")
            os.replace(yol + ".tmp", yol)
        except (requests.exceptions.RequestException, OSError) as hata:
            print(f"Duyuru görseli indirilemedi ({baslik}): {hata}")
            continue
        sonuc.append((baslik, yol))
    if not sonuc:
        print("Duyurular siteden alınamadı: slaytta indirilebilen görsel yok")
    return sonuc


def yer_tutucu_duyuru(resim_klasoru: str) -> Duyuru:
    yol = os.path.join(resim_klasoru, "yer_tutucu.png")
    if not os.path.isfile(yol):
        os.makedirs(resim_klasoru, exist_ok=True)
        Image.new("RGB", (800, 500), color=(230, 230, 230)).save(yol)
    return ("Duyuru bulunamadı", yol)


class DuyuruKaynagi:
    """Gösterilecek duyuru listesini tutar: yerel klasörde görsel varsa onlar,
    yoksa okul sitesi, o da yoksa yer tutucu.

    Site YENILEME_SURESI'nde bir arka planda yenilenir; başarısız olursa son
    başarılı liste kalır ve HATA_BEKLEME sonra tekrar denenir. Thread yalnız
    `_yeni` alanına yazar, listeyi ana döngü `yenile()` içinde alır.
    """

    YENILEME_SURESI = datetime.timedelta(minutes=30)
    HATA_BEKLEME = datetime.timedelta(minutes=5)

    def __init__(self, yerel_klasor: str, resim_klasoru: str, site: str = OKUL_SITESI):
        self.yerel_klasor = yerel_klasor
        self.resim_klasoru = resim_klasoru
        self.site = site
        self.duyurular: list[Duyuru] = []
        self._site_duyurulari: list[Duyuru] = []
        self._sonraki_deneme: datetime.datetime | None = None
        self._deneme_zamani: datetime.datetime | None = None
        self._calisiyor = False
        self._yeni: list[Duyuru] | None = None

    def _site_indir(self) -> list[Duyuru]:
        return site_duyurulari(self.resim_klasoru, self.site)

    def _arka_planda(self):
        self._yeni = self._site_indir()
        self._calisiyor = False

    def _sonucu_al(self, sonuc: list[Duyuru], simdi: datetime.datetime):
        if sonuc:
            self._site_duyurulari = sonuc
            self._sonraki_deneme = simdi + self.YENILEME_SURESI
        else:
            self._sonraki_deneme = simdi + self.HATA_BEKLEME

    def yenile(self, simdi: datetime.datetime, bekle: bool = False) -> list[Duyuru]:
        """Listeyi günceller ve döndürür. bekle=True ise site indirmesi beklenir
        (açılışta ilk ekran boş kalmasın diye)."""
        yerel = yerel_duyurular(self.yerel_klasor)
        if yerel:
            self.duyurular = yerel
            return self.duyurular

        if self._yeni is not None:  # arka plandaki indirme bitti
            self._sonucu_al(self._yeni, self._deneme_zamani)
            self._yeni = None

        zamani_geldi = self._sonraki_deneme is None or simdi >= self._sonraki_deneme
        if not self._calisiyor and zamani_geldi:
            self._deneme_zamani = simdi
            if bekle:
                self._sonucu_al(self._site_indir(), simdi)
            else:
                self._calisiyor = True
                self._sonraki_deneme = simdi + self.YENILEME_SURESI  # sonuç gelince düzelir
                threading.Thread(target=self._arka_planda, daemon=True).start()

        self.duyurular = self._site_duyurulari or [yer_tutucu_duyuru(self.resim_klasoru)]
        return self.duyurular
