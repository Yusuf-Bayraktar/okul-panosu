import datetime
from zoneinfo import ZoneInfo

import pytest

from pano.zil import Zil, kalan_sure_metni, zil_durumu, zil_listesi

TZ = ZoneInfo("Europe/Istanbul")
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
ZILLER = {
    "Pazartesi": {"1.Ders": "08:30", "Teneffüs": "09:10", "Dersler Bitti": "15:00"},
    "Cuma": {"1.Ders": "08:30", "Dersler Bitti": "12:00"},
}


def an(gun: int, saat: int, dakika: int, saniye: int = 0) -> datetime.datetime:
    """30 Kasım 2026 Pazartesi'den itibaren gun. gün."""
    gun_tarihi = datetime.date(2026, 11, 30) + datetime.timedelta(days=gun)
    return datetime.datetime.combine(gun_tarihi, datetime.time(saat, dakika, saniye), tzinfo=TZ)


@pytest.fixture
def liste():
    return zil_listesi(ZILLER, GUNLER)


def test_zil_listesi_gune_ve_saate_gore_siralar():
    ziller = {"Cuma": {"b": "10:00", "a": "09:00"}, "Pazartesi": {"c": "12:00"}}
    assert [z.etiket for z in zil_listesi(ziller, GUNLER)] == ["c", "a", "b"]


@pytest.mark.parametrize("saat", ["", "9", "25:00", "08:30:00", "sekiz", None])
def test_zil_listesi_bozuk_saatleri_atlar(saat):
    assert zil_listesi({"Pazartesi": {"x": saat, "y": "08:00"}}, GUNLER) == [
        Zil(0, datetime.time(8, 0), "y")
    ]


def test_zil_listesi_bilinmeyen_gunu_atlar():
    assert zil_listesi({"Bayram": {"x": "08:00"}}, GUNLER) == []


def test_ders_sirasinda(liste):
    assert zil_durumu(liste, an(0, 8, 45)) == ("1.Ders", "00:25:00")


def test_tam_zil_aninda_yeni_dilim_baslar(liste):
    assert zil_durumu(liste, an(0, 9, 10)) == ("Teneffüs", "05:50:00")


def test_salise_asagi_yuvarlanir(liste):
    t = an(0, 8, 45).replace(microsecond=999_999)
    assert zil_durumu(liste, t) == ("1.Ders", "00:24:59")


def test_gun_sonundan_sonraki_gune(liste):
    # Pazartesi 15:00'ten sonra sıradaki zil Cuma 08:30
    assert zil_durumu(liste, an(0, 16, 0)) == ("Dersler Bitti", "3 gün 16:30:00")


def test_hafta_basa_doner(liste):
    # Pazar gecesi: son zil Cuma 12:00, sıradaki Pazartesi 08:30
    assert zil_durumu(liste, an(6, 23, 0)) == ("Dersler Bitti", "09:30:00")


def test_ilk_zilden_once_gecen_haftanin_son_dilimi(liste):
    assert zil_durumu(liste, an(0, 0, 0, 30)) == ("Dersler Bitti", "08:29:30")


def test_bos_program():
    assert zil_durumu([], an(0, 9, 0)) == ("Zil programı yok", "--:--:--")


@pytest.mark.parametrize(
    ("sure", "metin"),
    [
        (datetime.timedelta(seconds=5), "00:00:05"),
        (datetime.timedelta(hours=23, minutes=59, seconds=59), "23:59:59"),
        (datetime.timedelta(days=1), "1 gün 00:00:00"),
        (datetime.timedelta(seconds=-3), "00:00:00"),
    ],
)
def test_kalan_sure_metni(sure, metin):
    assert kalan_sure_metni(sure) == metin
