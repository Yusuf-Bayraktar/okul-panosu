import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from pano.veri import (
    nobet_metni,
    nobet_sutunu,
    simdiki_ogun,
    temizle_nobet,
    temizle_yemek,
    tr_baslik,
    yemek_metni,
)

TZ = ZoneInfo("Europe/Istanbul")
VERI = Path(__file__).resolve().parent.parent / "veri"


@pytest.mark.parametrize(
    ("baslik", "anahtar"),
    [
        ("Tarih", "tarih"),
        ("TARİH", "tarih"),
        ("Gün", None),
        ("1. KAT", "kat1"),
        ("1.Kat", "kat1"),
        ("1. Kat Nöbetçi Bay Öğretmen", "kat1"),
        ("2. Kat Nöbetçi Bay Öğretmen", "kat2"),
        ("BELLETMEN", "belletmen"),
        ("Belletmen Bay Öğretmen", "belletmen"),
        ("Belletmen Bayan Öğretmen", "belletmen_bayan"),
        ("Belletmen\nBayan Öğretmen", "belletmen_bayan"),
        ("Nöbetçi Bayan Öğretmen", "nobetci_bayan"),
        ("Nöbetçi\nBayan Öğretmen", "nobetci_bayan"),
        ("Nöbetçi", None),
    ],
)
def test_nobet_sutunu(baslik, anahtar):
    assert nobet_sutunu(baslik) == anahtar


def test_tr_baslik_turkce_harfleri_bozmaz():
    assert tr_baslik("TURGAY ÇİMEN") == "Turgay Çimen"
    assert tr_baslik("IŞIL  İNCE") == "Işıl İnce"


def test_temizle_nobet_tarih_turlerini_eslestirir():
    nobetler = {pd.Timestamp(2026, 8, 3): "MALİK KOÇ", "04.08.2026": float("nan")}
    assert temizle_nobet(nobetler, "03.08.2026") == "Malik Koç"
    assert temizle_nobet(nobetler, "04.08.2026") == ""
    assert temizle_nobet(nobetler, "05.08.2026") == ""


def test_nobet_metni_pdften_uretilen_2026_listesi():
    metin = nobet_metni(VERI / "2026ocakbelletmenlistesiexcel.xlsx", datetime.date(2026, 1, 1))
    assert metin == (
        "Nöbetçi Öğretmenler:\n\n"
        "1. Kat: Hüseyin Akçay\n"
        "Bayan Nöbetçi: Ayşen B. Karagöz Sığınç\n"
        "Belletmen: Erkan Hazar\n"
        "Bayan Belletmen: Gamze Akın"
    )


def test_nobet_metni_eski_kisa_basliklar():
    metin = nobet_metni(VERI / "martnobetlistesi2.xlsx", datetime.date(2026, 8, 3))
    assert "1. Kat: Malik Koç" in metin
    assert "2. Kat: Hüseyin Akçay" in metin
    assert "Bayan Belletmen: Pelin Ocak Tatlı" in metin


def test_nobet_metni_kayit_yok():
    metin = nobet_metni(VERI / "martnobetlistesi2.xlsx", datetime.date(2030, 1, 1))
    assert metin.endswith("Bugün için kayıt yok.")


def test_nobet_metni_tarih_sutunu_yok(tmp_path):
    dosya = tmp_path / "liste.xlsx"
    pd.DataFrame({"İsim": ["A"]}).to_excel(dosya, index=False)
    assert nobet_metni(dosya, datetime.date(2026, 1, 1)) == (
        "Nöbetçi listesinde Tarih sütunu bulunamadı."
    )


@pytest.mark.parametrize(
    ("saat", "ogun"),
    [
        ("00:00", None),
        ("06:59", None),
        ("07:00", "KAHVALTI"),
        ("08:59", "KAHVALTI"),
        ("09:00", "ÖĞLEN"),
        ("13:59", "ÖĞLEN"),
        ("14:00", "AKŞAM"),
        ("19:59", "AKŞAM"),
        ("20:00", None),
        ("23:59", None),
    ],
)
def test_simdiki_ogun(saat, ogun):
    assert simdiki_ogun(datetime.time.fromisoformat(saat))[0] == ogun


def test_temizle_yemek_bosluk_ve_bos_parcalar():
    yemekler = {"01.02.2026": "Ezogelin  Çorbası/Kıymalı\nBezelye/ "}
    assert temizle_yemek(yemekler, "01.02.2026") == ["Ezogelin Çorbası", "Kıymalı Bezelye"]


@pytest.mark.parametrize(
    ("saat", "metin"),
    [
        (8, "Kahvaltı:\n\nAçık büfe kahvaltı"),
        (12, "Öğle Yemeği:\n\nDomates Çorba\nSebzeli Tavuk\nBulgur Pilavı"),
        (15, "Akşam Yemeği:\n\nDomates Çorba\nSebzeli Tavuk\nBulgur Pilavı"),
        (21, "Yemekler:\n\nÖğünler bugünlük bitti."),
    ],
)
def test_yemek_metni_saate_gore(saat, metin):
    zaman = datetime.datetime(2026, 8, 3, saat, 0, tzinfo=TZ)
    assert yemek_metni(VERI / "martyemeklistesi2.xlsx", zaman) == metin


def test_yemek_metni_kayit_yok():
    zaman = datetime.datetime(2030, 1, 1, 12, 0, tzinfo=TZ)
    assert yemek_metni(VERI / "martyemeklistesi2.xlsx", zaman) == (
        "Öğle Yemeği:\n\nBugün için kayıt yok."
    )
