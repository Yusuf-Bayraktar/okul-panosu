"""settings.json okuma, yazma, varsayılanlar ve dosya yolları."""

import datetime
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

try:
    from tzlocal import get_localzone

    SAAT_DILIMI = get_localzone()
except ImportError:
    SAAT_DILIMI = ZoneInfo("Europe/Istanbul")


def simdi() -> datetime.datetime:
    return datetime.datetime.now(tz=SAAT_DILIMI)


def varsayilan_ayarlar() -> dict:
    return {
        "bg_theme": "solar",
        "BORDER": "litera",
        "title": "Okul Panosu",
        "okul_adi": "kafale",
        "days": [
            "Pazartesi",
            "Salı",
            "Çarşamba",
            "Perşembe",
            "Cuma",
            "Cumartesi",
            "Pazar",
        ],
        "sozler": [
            "Başarı, küçük çabaların tekrar tekrar yapılmasıdır.",
            "Ayağını tokenınına göre uzat.",
            "AI'ın geleceği parlak, ama insanın geleceği daha parlak.",
            "Hayatta en hakiki mürşit ilimdir, fendir.",
            "Başarı, azim ve kararlılıkla gelir.",
            "Hayatta en önemli şey, kendine inanmak ve güvenmektir.",
            "Başarı, hayal gücünün sınırlarını zorlamaktır.",
            "Hayatta en önemli şey, başkalarına yardım etmektir.",
            "Başarı, sabır ve azimle gelir.",
            "Hayatta en önemli şey, kendini geliştirmektir.",
            "Hatasız program olmaz.",
            "Yazıcının şahidi tarayıcı.",
            "Ak anti-virüs kara gün içindir.",
            "İşleyen program bug tutmaz.",
            "Windowsu seven maviye katlanır.",
            "Çökecek windows bilgisayarda durmaz.",
            "Bugünün işini görev zamanlayıcısına bırakma.",
            "Bana işlemcini söyle sana kim olduğunu söyleyeyim.",
            "Fizik, evrenin işletim sistemidir. Steven R. Garman",
            "İnsan, hala dünyadaki en sıra dışı bilgisayardır. John Kennedy",
            "Yazılım bir gazdır; kabını doldurmak için genişler. Nathan Myhrvold",
            "Pencereden fırlatıp atamayacağınız bir bilgisayara asla güvenmeyin. Steve Wozniak",
            "Bir makineyi hızlı kılan donanım. Hızlı bir makineyi yavaşlatan yazılımdır. Craig Bruce",
            "Bilgisayarlar, kendilerinden önce mevcut olmayan problemleri çözmek için doğmuştur. Bill Gates",
            "Bilgisayar yapmasını istediğinizi yapacaktır, ancak sonuç aklınızda olandan çok farklı olabilir. Joseph Weizenbaum",
            "Bilgisayar torrentle sıvanmaz.",
            "Virüsten ağzı yanan, orijinali üfleyerek kullanır.",
            "UNUTMAYIN; TERCİHİNİZ GELECEĞİNİZDİR. KFL"
        ],
        "dates": {
            "okul_acilis": simdi().strftime("%d.%m.%Y"),
            "yks": (simdi() + datetime.timedelta(days=300)).strftime("%d.%m.%Y"),
        },
        "files": {
            "resim_klasor": "Resimler",
            "duyuru_klasor": "duyurular",
            "nobetci_listesi": "",
            "yemek_listesi": "",
        },
        "ziller": {
            "Pazartesi": {
                "zil1": "08:30",
                "zil2": "09:20",
                "zil3": "10:10",
                "zil4": "11:00",
                "zil5": "11:50",
                "zil6": "12:40",
                "zil7": "13:30",
            },
            "Salı": {},
            "Çarşamba": {},
            "Perşembe": {},
            "Cuma": {},
            "Cumartesi": {},
            "Pazar": {},
        },
    }


class Ayarlar:
    """Panonun klasörü (kok) ve oradaki settings.json.

    Göreli yollar (ör. "veri/liste.xlsx") kok klasörüne göre çözülür; böylece
    aynı ayarlar Windows ve macOS'ta çalışır.
    """

    def __init__(self, kok: str | Path):
        self.kok = Path(kok).resolve()
        self.dosya = self.kok / "settings.json"
        self.veri = self._yukle()

    def __getitem__(self, anahtar: str):
        return self.veri[anahtar]

    def __setitem__(self, anahtar: str, deger):
        self.veri[anahtar] = deger

    def _yukle(self) -> dict:
        varsayilan = varsayilan_ayarlar()
        if not self.dosya.is_file():
            self.veri = varsayilan
            self.kaydet()
            return varsayilan

        try:
            with open(self.dosya, encoding="utf-8") as dosya:
                veri = json.load(dosya)
        except OSError, json.JSONDecodeError:
            veri = varsayilan_ayarlar()

        for anahtar, deger in varsayilan.items():
            if anahtar not in veri or not isinstance(veri[anahtar], type(deger)):
                veri[anahtar] = deger

        # Yeni eklenen dosya anahtarları eski settings.json dosyalarına da eklensin
        for anahtar, deger in varsayilan["files"].items():
            veri["files"].setdefault(anahtar, deger)

        if not veri.get("days"):
            veri["days"] = list(varsayilan["days"])
        if not veri.get("ziller"):
            veri["ziller"] = varsayilan["ziller"]
        for gun in veri["days"]:
            veri["ziller"].setdefault(gun, {})

        self.veri = veri
        try:
            self.kaydet()
        except OSError:
            pass
        return veri

    def kaydet(self):
        with open(self.dosya, "w", encoding="utf-8") as dosya:
            json.dump(self.veri, dosya, ensure_ascii=False, indent=2)

    def yol(self, yol: str) -> str:
        """Ayarlardaki yolu tam yola çevirir; mutlak yollar olduğu gibi kalır."""
        if os.path.isabs(yol):
            return yol
        return os.path.join(self.kok, yol)

    def goreli(self, yol: str) -> str:
        """Kok klasörünün içindeki dosyayı göreli yola çevirir (ör. "veri/a.xlsx").

        Klasör dışındaki dosyalar (ör. başka bir sürücü) mutlak yol olarak kalır.
        """
        if not yol or not os.path.isabs(yol):
            return yol
        try:
            goreli = os.path.relpath(os.path.normpath(yol), self.kok)
        except ValueError:  # Windows'ta farklı sürücü
            return yol
        if goreli == os.pardir or goreli.startswith(os.pardir + os.sep):
            return yol
        return goreli.replace(os.sep, "/")

    def dosya_yolu(self, anahtar: str, ad: str = "") -> str:
        """settings["files"][anahtar] klasörünün içindeki bir dosyanın tam yolu."""
        return os.path.join(self.yol(self.veri["files"][anahtar]), ad)
