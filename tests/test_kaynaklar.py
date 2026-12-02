import datetime
from io import BytesIO

import pytest
import requests
from PIL import Image

from pano import kaynaklar
from pano.kaynaklar import (
    DuyuruKaynagi,
    HavaDurumu,
    duyuru_basligi,
    site_duyurulari,
    yerel_duyurular,
)

T0 = datetime.datetime(2026, 12, 2, 8, 0, tzinfo=datetime.UTC)


def dk(n: float) -> datetime.datetime:
    return T0 + datetime.timedelta(minutes=n)


class Yanit:
    def __init__(self, text: str = "", content: bytes = b"", json_veri=None, durum=200):
        self.text, self.content, self._json, self.status_code = text, content, json_veri, durum

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(str(self.status_code))

    def json(self):
        return self._json


def png() -> bytes:
    tampon = BytesIO()
    Image.new("RGB", (40, 20), (10, 20, 30)).save(tampon, format="PNG")
    return tampon.getvalue()


# ---------- Hava durumu ----------


def test_hava_onbellek_ve_hata(monkeypatch):
    istekler = []
    yanitlar = [
        Yanit(json_veri={"current": {"temperature_2m": 5.6, "weather_code": 61}}),
        requests.exceptions.ConnectionError(),
        Yanit(json_veri={"current": {"temperature_2m": -1.2, "weather_code": 999}}),
    ]

    def sahte_get(*_a, **_k):
        istekler.append(1)
        yanit = yanitlar.pop(0)
        if isinstance(yanit, Exception):
            raise yanit
        return yanit

    monkeypatch.setattr(kaynaklar.requests, "get", sahte_get)
    hava = HavaDurumu()

    assert hava.al(dk(0)) == ("6°C", "Hafif yağmurlu")
    assert hava.al(dk(9)) == ("6°C", "Hafif yağmurlu")  # önbellekten
    assert len(istekler) == 1
    assert hava.al(dk(10)) == ("6°C", "Hafif yağmurlu")  # hata: son değer kalır
    assert hava.al(dk(10.5)) == ("6°C", "Hafif yağmurlu")  # 1 dk beklenir
    assert len(istekler) == 2
    assert hava.al(dk(11)) == ("-1°C", "Bilinmiyor")
    assert len(istekler) == 3


# ---------- Yerel duyurular ----------


@pytest.mark.parametrize(
    ("ad", "baslik"),
    [
        ("01_Veli Toplantısı.jpg", "Veli Toplantısı"),
        ("2-Bilim_Fuarı 2026.png", "Bilim Fuarı 2026"),
        ("2026-2027 Takvim.png", "2026-2027 Takvim"),
        ("Duyuru.PNG", "Duyuru"),
        ("01_.png", "01_.png"),
    ],
)
def test_duyuru_basligi(ad, baslik):
    assert duyuru_basligi(ad) == baslik


def test_yerel_duyurular_sirali_ve_yalniz_gecerli_gorseller(tmp_path):
    Image.new("RGB", (10, 10)).save(tmp_path / "02_İkinci.png")
    Image.new("RGB", (10, 10)).save(tmp_path / "01_birinci.jpg")
    (tmp_path / "03_bozuk.png").write_text("resim değil")
    (tmp_path / "not.txt").write_text("x")
    (tmp_path / ".gizli.png").write_bytes(png())
    (tmp_path / "klasor.png").mkdir()

    assert [b for b, _ in yerel_duyurular(str(tmp_path))] == ["birinci", "İkinci"]


def test_yerel_klasor_yoksa_bos(tmp_path):
    assert yerel_duyurular(str(tmp_path / "yok")) == []


# ---------- Site duyuruları ----------

SAYFA = """
<div class="owl-carousel owl-theme main-carousel">
  <div class="item"><a href="/a"><img alt="VELİ  TOPLANTISI" src="/r/1.jpg"></a></div>
  <div class="item"><a href="/b"><img alt="" src="r/2.jpg"></a></div>
  <div class="item"><a href="/c"><img alt="Kırık" src="/r/kirik.jpg"></a></div>
</div>
<div class="haberler"><p>Bu başlık kullanılmamalı</p></div>
"""


def sahte_site(sayfa: str):
    def get(url, **_k):
        if url.endswith("/"):
            return Yanit(text=sayfa)
        if "kirik" in url:
            return Yanit(durum=404)
        return Yanit(content=png())

    return get


def test_site_duyurulari_baslik_gorselin_alt_metninden(monkeypatch, tmp_path):
    monkeypatch.setattr(kaynaklar.requests, "get", sahte_site(SAYFA))
    sonuc = site_duyurulari(str(tmp_path), "https://okul.example/")
    assert [b for b, _ in sonuc] == ["VELİ TOPLANTISI", "Duyuru"]
    assert [p.split("/")[-1] for _, p in sonuc] == ["img_0.png", "img_1.png"]
    assert not list(tmp_path.glob("*.tmp"))


def test_site_yapisi_degismisse_bos(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(kaynaklar.requests, "get", sahte_site("<html></html>"))
    assert site_duyurulari(str(tmp_path), "https://okul.example/") == []
    assert "sayfa yapısı değişmiş" in capsys.readouterr().out


# ---------- Duyuru kaynağı ----------


class SahteKaynak(DuyuruKaynagi):
    """Site indirmesini sayar; thread yerine hemen sonuç verir."""

    def __init__(self, tmp_path, cevaplar):
        super().__init__(str(tmp_path / "duyurular"), str(tmp_path / "Resimler"))
        self.cevaplar = cevaplar
        self.cagrilar = 0

    def _site_indir(self):
        self.cagrilar += 1
        return self.cevaplar.pop(0)


@pytest.fixture
def senkron_thread(monkeypatch):
    class Hemen:
        def __init__(self, target, daemon):
            self.target = target

        def start(self):
            self.target()

    monkeypatch.setattr(kaynaklar.threading, "Thread", Hemen)


def basliklar(liste):
    return [b for b, _ in liste]


def test_kaynak_yerel_klasor_oncelikli(tmp_path):
    kaynak = SahteKaynak(tmp_path, [[("Site", "s.png")]])
    (tmp_path / "duyurular").mkdir()
    Image.new("RGB", (10, 10)).save(tmp_path / "duyurular" / "Yerel.png")
    assert basliklar(kaynak.yenile(dk(0), bekle=True)) == ["Yerel"]
    assert kaynak.cagrilar == 0


def test_kaynak_site_yenileme_ve_hata(tmp_path, senkron_thread):
    kaynak = SahteKaynak(tmp_path, [[("A", "a.png")], [], [("B", "b.png")]])

    assert basliklar(kaynak.yenile(dk(0), bekle=True)) == ["A"]
    assert basliklar(kaynak.yenile(dk(29))) == ["A"]
    assert kaynak.cagrilar == 1
    kaynak.yenile(dk(30))  # arka planda indirir, başarısız
    assert basliklar(kaynak.yenile(dk(31))) == ["A"]  # eski liste kalır
    assert kaynak.cagrilar == 2
    kaynak.yenile(dk(35))  # 5 dk sonra tekrar dener
    assert basliklar(kaynak.yenile(dk(35.5))) == ["B"]
    assert kaynak.cagrilar == 3


def test_kaynak_hic_duyuru_yoksa_yer_tutucu(tmp_path):
    kaynak = SahteKaynak(tmp_path, [[]])
    assert basliklar(kaynak.yenile(dk(0), bekle=True)) == ["Duyuru bulunamadı"]
    assert (tmp_path / "Resimler" / "yer_tutucu.png").is_file()
