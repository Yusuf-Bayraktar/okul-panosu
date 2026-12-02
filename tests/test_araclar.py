"""PDF'ten Excel'e dönüşüm: depodaki PDF'ler yeniden çevrilip depodaki Excel'le karşılaştırılır."""

from pathlib import Path

import pandas as pd
import pytest

from araclar import pdf_to_excel_nobetciler, pdf_to_excel_yemekler

VERI = Path(__file__).resolve().parent.parent / "veri"


@pytest.mark.parametrize(
    ("modul", "pdf", "excel"),
    [
        (pdf_to_excel_nobetciler, "2026ocakbelletmenlistesi.pdf", "2026ocakbelletmenlistesiexcel.xlsx"),
        (pdf_to_excel_yemekler, "2026subatyemeklistesi.pdf", "2026subatyemeklistesiexcel.xlsx"),
    ],
)
def test_pdf_depodaki_excel_ile_ayni(modul, pdf, excel, tmp_path):
    cikti = tmp_path / "cikti.xlsx"
    modul.pdf_to_excel(VERI / pdf, cikti)

    beklenen = pd.read_excel(VERI / excel)
    pd.testing.assert_frame_equal(pd.read_excel(cikti), beklenen)
    assert list(beklenen.columns) == modul.COLUMNS
    assert len(beklenen) >= 16  # Ocak PDF'inde 16 gün var (yarıyıl tatili)


def test_nobetci_satiri():
    df = pd.read_excel(VERI / "2026ocakbelletmenlistesiexcel.xlsx")
    ilk = df.iloc[0]
    assert ilk["Tarih"] == "01.01.2026"
    assert ilk["1. Kat Nöbetçi Bay Öğretmen"] == "HÜSEYİN AKÇAY"


def test_pdf_yoksa_hata(tmp_path):
    with pytest.raises(FileNotFoundError):
        pdf_to_excel_yemekler.pdf_to_excel(tmp_path / "yok.pdf", tmp_path / "x.xlsx")
