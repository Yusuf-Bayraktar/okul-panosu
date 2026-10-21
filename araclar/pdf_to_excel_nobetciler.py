from pathlib import Path

import pandas as pd
import pdfplumber

VERI_KLASORU = Path(__file__).resolve().parent.parent / "veri"

COLUMNS = [
    "Tarih",
    "Gün",
    "Nöbetçi Bayan Öğretmen",
    "Belletmen Bayan Öğretmen",
    "1. Kat Nöbetçi Bay Öğretmen",
    "2. Kat Nöbetçi Bay Öğretmen",
    "Belletmen Bay Öğretmen"
]


def temizle_metin(metin: str | None) -> str:
    if not metin:
        return ""

    return " ".join(str(metin).replace("\n", " ").split())


def pdf_to_excel(pdf_path: str | Path, excel_path: str | Path) -> None:
    pdf_path = Path(pdf_path)
    excel_path = Path(excel_path)

    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF dosyası bulunamadı: {pdf_path}")

    rows: list[list[str]] = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if not row:
                        continue
                    row = [temizle_metin(cell) for cell in row]

                    if row[0] == "Tarih":
                        continue
                    if len(row) != len(COLUMNS):
                        continue
                    
                    rows.append(row)

    df = pd.DataFrame(rows, columns=COLUMNS)

    df["Tarih"] = pd.to_datetime(
        df["Tarih"],
        format="%d.%m.%Y",
        errors="coerce",
    ).dt.strftime("%d.%m.%Y")

    df = df.dropna(subset=["Tarih"])

    df.to_excel(excel_path, index=False)


if __name__ == "__main__":
    pdf_to_excel(
        VERI_KLASORU / "2026ocakbelletmenlistesi.pdf",
        VERI_KLASORU / "2026ocakbelletmenlistesiexcel.xlsx",
    )
