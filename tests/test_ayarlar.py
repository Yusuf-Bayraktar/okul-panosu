import json
import os

from pano.ayarlar import Ayarlar


def test_dosya_yoksa_varsayilanla_olusturur(tmp_path):
    ayarlar = Ayarlar(tmp_path)
    assert (tmp_path / "settings.json").is_file()
    assert ayarlar["files"]["duyuru_klasor"] == "duyurular"


def test_eski_ayarlara_eksik_anahtarlari_ekler(tmp_path):
    eski = {"okul_adi": "KFL", "files": {"resim_klasor": "Resimler"}, "ziller": "bozuk"}
    (tmp_path / "settings.json").write_text(json.dumps(eski), encoding="utf-8")

    ayarlar = Ayarlar(tmp_path)

    assert ayarlar["okul_adi"] == "KFL"
    assert ayarlar["files"]["duyuru_klasor"] == "duyurular"
    assert ayarlar["files"]["yemek_listesi"] == ""
    assert set(ayarlar["ziller"]) >= set(ayarlar["days"])
    kayitli = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert kayitli["files"]["duyuru_klasor"] == "duyurular"


def test_bozuk_json_varsayilana_doner(tmp_path):
    (tmp_path / "settings.json").write_text("{bozuk", encoding="utf-8")
    assert Ayarlar(tmp_path)["title"] == "Okul Panosu"


def test_yol_ve_goreli(tmp_path):
    ayarlar = Ayarlar(tmp_path)
    tam = os.path.join(ayarlar.kok, "veri", "a.xlsx")

    assert ayarlar.yol("veri/a.xlsx") == tam
    assert ayarlar.goreli(tam) == "veri/a.xlsx"
    assert ayarlar.goreli("veri/a.xlsx") == "veri/a.xlsx"
    assert ayarlar.goreli("") == ""

    disarida = str(tmp_path.parent / "baska.xlsx")
    assert ayarlar.goreli(disarida) == disarida
    assert ayarlar.yol(disarida) == disarida
