import pandas as pd
import tabula


def pdf_to_excel(pdf_file_path, excel_file_path):
    # Read PDF file
    tables = tabula.read_pdf(pdf_file_path, pages="all")

    # Write each table to a separate sheet in the Excel file
    with pd.ExcelWriter(excel_file_path) as writer:
        for i, table in enumerate(tables):
            table.to_excel(writer, sheet_name=f"Sheet{i + 1}")


pdf_to_excel("martyemeklistesi.pdf", "liste.xlsx")
"""
df = ("martyemeklistesi.pdf")
tabula.convert_into(df, "test.csv", output_format="csv", stream=True)
"""
data = tabula.read_pdf("martyemeklistesi.pdf", pages="1")[0]
# tabula.convert_into("martyemeklistesi.pdf", "example.csv", output_format="csv", pages='1')
data.to_excel("example.xlsx")
