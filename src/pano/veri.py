"""Yemek ve nöbetçi listelerini (Excel) okuyup kartlarda gösterilecek metne çevirir."""

import datetime
import re

import pandas as pd


def tr_buyuk(metin: str) -> str:
    return metin.replace("i", "İ").replace("ı", "I").upper()


def tr_kucuk(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


def tr_baslik(metin: str) -> str:
    """"ÇİMEN TURGAY" -> "Çimen Turgay" (str.capitalize İ/ı harflerini bozar)."""
    return " ".join(tr_buyuk(k[:1]) + tr_kucuk(k[1:]) for k in metin.split())


def _tarih_metni(tarih) -> str:
    if isinstance(tarih, pd.Timestamp):
        return tarih.strftime("%d.%m.%Y")
    return str(tarih).strip()


def _tarihleri_duzenle(df: pd.DataFrame, sutun: str) -> pd.DataFrame:
    df[sutun] = pd.to_datetime(df[sutun], dayfirst=True, errors="coerce").dt.strftime(
        "%d.%m.%Y"
    )
    return df


# ---------- Nöbetçiler ----------

# Nöbetçi kartındaki satırlar: (anahtar, ekranda görünen etiket)
NOBET_SATIRLARI = [
    ("kat1", "1. Kat"),
    ("kat2", "2. Kat"),
    ("nobetci_bayan", "Bayan Nöbetçi"),
    ("belletmen", "Belletmen"),
    ("belletmen_bayan", "Bayan Belletmen"),
]


def nobet_sutunu(baslik) -> str | None:
    """Excel sütun başlığını panonun kullandığı anahtara çevirir.

    Okulun listelerinde aynı sütun farklı adlarla gelebiliyor; ör. "1. KAT",
    "1. Kat Nöbetçi Bay Öğretmen" veya "Nöbetçi\\nBayan Öğretmen". Tanınmayan
    başlıklar için None döner.
    """
    b = " ".join(tr_buyuk(str(baslik)).split())
    b = re.sub(r"(\d)\s*\.\s*", r"\1. ", b)

    if "TARİH" in b:
        return "tarih"
    bayan = "BAYAN" in b
    if "BELLETMEN" in b:
        return "belletmen_bayan" if bayan else "belletmen"
    if bayan:
        return "nobetci_bayan"
    if "1. KAT" in b:
        return "kat1"
    if "2. KAT" in b:
        return "kat2"
    return None


def temizle_nobet(nobetler: dict, gun: str) -> str:
    """{tarih: isim} sözlüğünden verilen günün ismini düzgün harflerle döndürür."""
    for tarih, nobet in nobetler.items():
        if _tarih_metni(tarih) != gun:
            continue
        if not isinstance(nobet, str):
            return ""
        return tr_baslik(nobet)
    return ""


def nobet_metni(dosya: str, gun: datetime.date) -> str:
    """Nöbetçi Excel dosyasından verilen günün kart metnini üretir."""
    df = pd.read_excel(dosya)

    sutunlar: dict[str, str] = {}
    for sutun in df.columns:
        anahtar = nobet_sutunu(sutun)
        if anahtar is not None and anahtar not in sutunlar:
            sutunlar[anahtar] = sutun

    if "tarih" not in sutunlar:
        return "Nöbetçi listesinde Tarih sütunu bulunamadı."

    tarih_sutunu = sutunlar["tarih"]
    nobetler = _tarihleri_duzenle(df, tarih_sutunu).set_index(tarih_sutunu).to_dict()
    gun_metni = gun.strftime("%d.%m.%Y")

    satirlar = []
    for anahtar, etiket in NOBET_SATIRLARI:
        if anahtar not in sutunlar:
            continue
        isim = temizle_nobet(nobetler.get(sutunlar[anahtar], {}), gun_metni)
        if isim:
            satirlar.append(f"{etiket}: {isim}")

    if not satirlar:
        return "Nöbetçi Öğretmenler:\n\nBugün için kayıt yok."
    return "Nöbetçi Öğretmenler:\n\n" + "\n".join(satirlar)


# ---------- Yemekler ----------

# Yemek kartı o saatteki tek öğünü gösterir: (başlangıç saati, Excel sütunu, başlık).
# Son satırın sütunu None: o saatten ertesi sabaha kadar öğün gösterilmez.
OGUN_SAATLERI = [
    (datetime.time(7, 0), "KAHVALTI", "Kahvaltı"),
    (datetime.time(9, 0), "ÖĞLEN", "Öğle Yemeği"),
    (datetime.time(14, 0), "AKŞAM", "Akşam Yemeği"),
    (datetime.time(20, 0), None, None),
]


def simdiki_ogun(saat: datetime.time) -> tuple[str | None, str | None]:
    """Verilen saatteki öğünün (Excel sütunu, başlık) bilgisini döndürür."""
    sonuc: tuple[str | None, str | None] = (None, None)  # gece yarısından ilk öğüne
    for baslangic, sutun, baslik in OGUN_SAATLERI:
        if saat >= baslangic:
            sonuc = (sutun, baslik)
    return sonuc


def temizle_yemek(yemekler: dict, gun: str) -> list[str]:
    """{tarih: "Çorba/Pilav/..."} sözlüğünden verilen günün yemeklerini listeler."""
    for tarih, yemek in yemekler.items():
        if _tarih_metni(tarih) != gun:
            continue
        if not isinstance(yemek, str):
            return []
        return [" ".join(item.split()) for item in yemek.split("/") if item.strip()]
    return []


def yemek_metni(dosya: str, zaman: datetime.datetime) -> str:
    """Yemek Excel dosyasından verilen andaki öğünün kart metnini üretir."""
    df = pd.read_excel(dosya)
    # Başlıklardaki satır sonu, fazla boşluk ve harf farkları eşlemeyi bozmasın
    df.columns = [" ".join(tr_buyuk(str(s)).split()) for s in df.columns]
    if "TARİH" not in df.columns:
        return "Yemek listesinde TARİH sütunu bulunamadı."

    sutun, baslik = simdiki_ogun(zaman.time())
    if sutun is None:
        return "Yemekler:\n\nÖğünler bugünlük bitti."

    yemekler = _tarihleri_duzenle(df, "TARİH").set_index("TARİH").to_dict()
    ogun = temizle_yemek(yemekler.get(sutun, {}), zaman.strftime("%d.%m.%Y"))
    if not ogun:
        return f"{baslik}:\n\nBugün için kayıt yok."
    return f"{baslik}:\n\n" + "\n".join(ogun)
