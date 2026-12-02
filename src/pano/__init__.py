"""Okul panosu: zil, YKS sayacı, hava durumu, duyurular, yemek ve nöbetçi listesi."""

from pathlib import Path


def main(kok: str | Path | None = None):
    """Panoyu açar. kok verilmezse çalışılan klasör kullanılır."""
    from pano.arayuz import calistir  # tkinter yalnız pano açılırken yüklensin

    calistir(kok)
