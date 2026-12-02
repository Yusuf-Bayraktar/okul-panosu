"""Panoyu başlatır: `uv run python okul_panosu_main.py`

Kod `src/pano/` paketindedir. Ayarlar ve veriler (settings.json, veri/, duyurular/)
bu dosyanın bulunduğu klasörden okunur; böylece dosyaya çift tıklayarak ya da
başka bir klasörden çalıştırıldığında da aynı ayarlar kullanılır.
"""

import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "src"))  # paket kurulmadan (pip ile) de çalışsın

from pano import main

if __name__ == "__main__":
    main(KOK)
