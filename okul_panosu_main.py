#!/usr/bin/python
# -*- coding: utf-8 -*-  # noqa: UP009
import datetime
import json
import os
import random
import re
import tkinter as tk
from io import BytesIO

# import ssl
from tkinter import filedialog, font, messagebox
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import ttkbootstrap as ttk
from bs4 import BeautifulSoup
from PIL import Image, ImageTk

try:
    from tzlocal import get_localzone

    timezone = get_localzone()
except ImportError:
    timezone = ZoneInfo("Europe/Istanbul")


class VerticalScrolledFrame(tk.Frame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.canvas = tk.Canvas(
            self, borderwidth=0, highlightthickness=0, background=BG
        )
        self.scrollbar = tk.Scrollbar(
            self, orient="vertical", command=self.canvas.yview, background=BG
        )
        self.interior = tk.Frame(self.canvas, background=BG)

        self.interior.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.interior, anchor="nw"
        )
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self.canvas_window, width=e.width),
        )

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")


"""
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    # Legacy Python that doesn't verify HTTPS certificates by default
    pass
else:
    # Handle target environment that doesn't support HTTPS verification
    ssl._create_default_http_context = _create_unverified_https_context
"""


class Settings(tk.Frame):
    def __init__(self, parent):
        tk.Frame.__init__(self, parent, background=BG)

        self.frame_zil: VerticalScrolledFrame(background=BG)  # type: ignore
        self.save_button = None
        self.add_button = None
        self.title: tk.Label
        self.buttons = None
        self.sag_button = None
        self.sol_button = None
        self.ziller: list = []
        self.labels = None
        self.hafta_gunu = 0

        self.update()
        # print(type(self.title))

    def ekle(self):
        F = tk.Frame(self.frame_zil.interior, background=BG)
        E1 = tk.Entry(F, background=FG)
        E1.insert(
            0, (self.ziller[-1][1].get() + "2" if len(self.ziller) > 0 else "zil")
        )
        E2 = tk.Entry(F, background=FG)
        E2.insert(0, (self.ziller[-1][2].get() if len(self.ziller) > 0 else "12:00"))

        def sil(a=(F, E1, E2)):
            self.ziller.remove(a)
            a[0].destroy()

        B = tk.Button(F, text="X", width=2, height=1, command=sil)
        self.ziller.append((F, E1, E2))

        E1.pack(side=tk.LEFT, anchor="center")
        E2.pack(side=tk.LEFT, anchor="center")
        B.pack(side=tk.LEFT, anchor="center")
        F.pack(pady=2)

    def kaydet(self):
        save = {}
        for widgets in self.ziller:
            save[widgets[1].get()] = widgets[2].get()

        settings["ziller"][settings["days"][self.hafta_gunu]] = save
        with open(settings_file, "w", encoding="utf-8") as file:
            json.dump(settings, file, ensure_ascii=False, indent=2)
        messagebox.showinfo(
            "Ziller Kaydedildi", "Uygulanması için programı yeniden başlatınız."
        )

    def sol(self):
        if self.hafta_gunu > 0:
            self.hafta_gunu -= 1
            self.title["text"] = settings["days"][self.hafta_gunu]
            self.update()

    def sag(self):
        if self.hafta_gunu < 6:
            self.hafta_gunu += 1
            self.title["text"] = settings["days"][self.hafta_gunu]
            self.update()

    def update(self):
        for widget in self.winfo_children():
            widget.destroy()

        self.labels = tk.Frame(self, width=self.winfo_width(), background=BG)
        self.labels.pack(pady=5)

        self.sol_button = tk.Button(
            self.labels, text="<", width=2, height=1, command=self.sol
        )
        self.sol_button.pack(side=tk.LEFT, padx=20)

        self.sag_button = tk.Button(
            self.labels, text=">", width=2, height=1, command=self.sag
        )
        self.sag_button.pack(side=tk.RIGHT, padx=20)

        self.title = tk.Label(
            self.labels,
            text=settings["days"][self.hafta_gunu],
            font=("Calibri", 20, "bold"),
            width=14,
        )
        self.title.pack(pady=10)

        self.frame_zil = VerticalScrolledFrame(self, background=BG)
        self.frame_zil.pack(fill=tk.Y, expand=True)

        self.ziller = []
        for x in range(len(list(ziller[settings["days"][self.hafta_gunu]].keys()))):
            F = tk.Frame(self.frame_zil.interior, background=BG)
            E1 = tk.Entry(F, background=FG)
            E1.insert(0, list(ziller[settings["days"][self.hafta_gunu]].keys())[x])
            E2 = tk.Entry(F, background=FG)
            E2.insert(0, list(ziller[settings["days"][self.hafta_gunu]].values())[x])

            def sil(a=(F, E1, E2)):
                print(a)
                self.ziller.remove(a)
                a[0].destroy()

            B = tk.Button(F, text="X", width=2, height=1, command=sil)
            self.ziller.append((F, E1, E2))

            E1.pack(side=tk.LEFT, anchor="center")
            E2.pack(side=tk.LEFT, anchor="center")
            B.pack(side=tk.LEFT, anchor="center")
            F.pack(pady=2)

        self.buttons = tk.Frame(self, width=self.frame_zil.winfo_width(), background=BG)
        self.buttons.pack(pady=5)

        self.add_button = tk.Button(
            self.buttons, text="Yeni Zil Ekle", command=self.ekle
        )
        self.add_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.save_button = tk.Button(self.buttons, text="Kaydet", command=self.kaydet)
        self.save_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)


def is_packed(frame: tk.Frame):
    try:
        frame.pack_info()
        return True
    except tk.TclError:
        return False


def switch_menu(menu: tk.Frame | ttk.Frame | tk.Event | None = None):
    if isinstance(menu, tk.Event):
        menu = None
    if isinstance(menu, (tk.Frame, ttk.Frame)):
        for m in menuler:
            m.pack_forget()
        menu.pack(expand=True, fill="both")
    else:
        for m in menuler:
            if is_packed(m):
                m.pack_forget()
                menuler[(menuler.index(m) + 1) % len(menuler)].pack(
                    expand=True, fill="both"
                )
                break


def temizle_yemek(yemekler: dict, gun: str) -> list[str]:
    for tarih, yemek in yemekler.items():
        if isinstance(tarih, pd.Timestamp):
            tarih = tarih.strftime("%d.%m.%Y")
        else:
            tarih = str(tarih).strip()

        if tarih != gun:
            continue

        if not isinstance(yemek, str):
            return []

        return [item.strip() for item in yemek.replace("\n", " ").split("/") if item.strip()]

    return []


def tr_buyuk(metin: str) -> str:
    return metin.replace("i", "İ").replace("ı", "I").upper()


def tr_kucuk(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


# Nöbetçi kartındaki satırlar: (anahtar, ekranda görünen etiket)
NOBET_SATIRLARI = [
    ("kat1", "1. Kat"),
    ("kat2", "2. Kat"),
    ("nobetci_bayan", "Bayan Nöbetçi"),
    ("belletmen", "Belletmen"),
    ("belletmen_bayan", "Bayan Belletmen"),
]


def nobet_sutunu(baslik) -> str | None:
    """Excel sütun başlığını panonun kullandığı anahtara çevirir.

    Okulun listelerinde aynı sütun farklı adlarla gelebiliyor; ör. "1. KAT",
    "1. Kat Nöbetçi Bay Öğretmen" veya "Nöbetçi\\nBayan Öğretmen". Tanınmayan
    başlıklar için None döner.
    """
    b = " ".join(tr_buyuk(str(baslik)).split())
    b = re.sub(r"(\d)\s*\.\s*", r"\1. ", b)

    if "TARİH" in b:
        return "tarih"
    bayan = "BAYAN" in b
    if "BELLETMEN" in b:
        return "belletmen_bayan" if bayan else "belletmen"
    if bayan:
        return "nobetci_bayan"
    if "1. KAT" in b:
        return "kat1"
    if "2. KAT" in b:
        return "kat2"
    return None


def temizle_nobet(nobetler: dict, gun: str) -> str:
    for tarih, nobet in nobetler.items():
        if isinstance(tarih, pd.Timestamp):
            tarih = tarih.strftime("%d.%m.%Y")
        else:
            tarih = str(tarih).strip()

        if tarih != gun:
            continue

        if not isinstance(nobet, str):
            return ""

        return " ".join(
            tr_buyuk(x[:1]) + tr_kucuk(x[1:]) for x in nobet.split()
        )
    return ""


def veri_yolu(yol: str) -> str:
    # Göreli yollar (ör. "veri/liste.xlsx") programın klasörüne göre çözülür;
    # böylece ayarlar Windows ve macOS'ta aynı kalır.
    if os.path.isabs(yol):
        return yol
    return os.path.join(current_dir, yol)


def nobetci(file_directory: str | None = None):
    if not (file_directory is None):
        file_directory = veri_yolu(file_directory)
        if os.path.isfile(file_directory):
            df = pd.read_excel(file_directory)  # , index_col=0)

            sutunlar: dict[str, str] = {}
            for sutun in df.columns:
                anahtar = nobet_sutunu(sutun)
                if anahtar is not None and anahtar not in sutunlar:
                    sutunlar[anahtar] = sutun

            if "tarih" not in sutunlar:
                return "Nöbetçi listesinde Tarih sütunu bulunamadı."

            tarih_sutunu = sutunlar["tarih"]
            df[tarih_sutunu] = pd.to_datetime(
                df[tarih_sutunu], dayfirst=True, errors="coerce"
            ).dt.strftime("%d.%m.%Y")
            gun = datetime.datetime.now(tz=timezone).strftime("%d.%m.%Y")
            nobetler = df.set_index(tarih_sutunu).to_dict()

            satirlar = []
            for anahtar, etiket in NOBET_SATIRLARI:
                if anahtar not in sutunlar:
                    continue
                isim = temizle_nobet(nobetler.get(sutunlar[anahtar], {}), gun)
                if isim:
                    satirlar.append(f"{etiket}: {isim}")

            if not satirlar:
                return "Nöbetçi Öğretmenler:\n\nBugün için kayıt yok."
            return "Nöbetçi Öğretmenler:\n\n" + "\n".join(satirlar)
        else:
            secilen = file_open("Nöbetçi Dosyası Bulunamadı", nobetci_liste_var)
            if secilen:
                return nobetci(secilen)
            return "Nöbetçi listesi seçilmedi."
    return "Nöbetçi listesi seçilmedi."


def yemekyemek(file_directory: str | None = None):
    if file_directory is not None:
        file_directory = veri_yolu(file_directory)
        if os.path.isfile(file_directory):
            df = pd.read_excel(file_directory)  # , index_col=0
            df["TARİH"] = pd.to_datetime(df["TARİH"], dayfirst=True, errors="coerce").dt.strftime("%d.%m.%Y")
            gun = datetime.datetime.now(tz=timezone).strftime("%d.%m.%Y")
            yemekler = df.set_index("TARİH").to_dict()

            yemek_sabah = temizle_yemek(yemekler.get("KAHVALTI", {"": "piyuv"}), gun)  # noqa: F841
            yemek_oglen = temizle_yemek(yemekler.get("ÖĞLEN", {}), gun)
            yemek_aksam = temizle_yemek(yemekler.get("AKŞAM", {}), gun)  # noqa: F841
            yemek_ara = temizle_yemek(yemekler.get("ARA ÖĞÜN", {}), gun)  # noqa: F841

            # print(yemekler)
            # print(yemekler.get("KAHVALTI", {"": "piyuv"}))

            return "Yemekler:\n\n{}".format("\n".join(yemek_oglen))
        else:
            secilen = file_open("Yemek Dosyası Bulunamadı", yemek_liste_var)
            if secilen:
                return yemekyemek(secilen)
            return "Yemek listesi seçilmedi."
    return "Yemek listesi seçilmedi."


def file_open(title: str = "Select a File", text_var: tk.StringVar | None = None):
    filePath = filedialog.askopenfilename(
        initialdir=current_dir,
        title=title,
        filetypes=(("Excel File", "*.xlsx"), ("All Files", "*.*")),
    )
    filePath = goreli_yol(filePath) if filePath else filePath
    if text_var is not None and filePath:
        text_var.set(filePath)
    return filePath


def goreli_yol(yol: str) -> str:
    # Proje klasörünün içindeki dosyalar göreli kaydedilir (ör. "veri/liste.xlsx");
    # böylece settings.json Windows ve macOS arasında taşınabilir kalır.
    # Klasör dışındaki dosyalar (ör. başka bir sürücü) mutlak yol olarak kalır.
    if not yol or not os.path.isabs(yol):
        return yol
    try:
        goreli = os.path.relpath(os.path.normpath(yol), current_dir)
    except ValueError:  # Windows'ta farklı sürücü
        return yol
    if goreli == os.pardir or goreli.startswith(os.pardir + os.sep):
        return yol
    return goreli.replace(os.sep, "/")


def get_weather(
    website_url="https://weather.com/tr-TR/weather/today/l/a9f1b602789b18490af6eca782e76a7167e2d8e27398a1eb6bb1ae20c47522b8",
):
    # burayı silmek lazım
    try:
        with requests.Session() as session:
            response = session.get(
                url=website_url, timeout=5, headers={"User-Agent": "Mozilla/5.0"}
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            derece = soup.find("span", {"class": "CurrentConditions--tempValue--MHmYY"})
            durum = soup.find("div", {"class": "CurrentConditions--phraseValue--mZC_p"})
            if derece is not None and durum is not None:
                return derece.get_text(strip=True), durum.get_text(strip=True)
    except requests.exceptions.RequestException, AttributeError:
        pass

    # weather.com HTML yapısı değiştiği için anahtarsız Open-Meteo ile Kocaeli hava durumunu çekiyoruz.
    try:
        response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": 40.7654,
                "longitude": 29.9408,
                "current": "temperature_2m,weather_code",
                "timezone": "Europe/Istanbul",
            },
            timeout=5,
        )
        response.raise_for_status()
        current = response.json()["current"]
        weather_codes = {
            0: "Açık",
            1: "Çoğunlukla açık",
            2: "Parçalı bulutlu",
            3: "Kapalı",
            45: "Sisli",
            48: "Sisli",
            51: "Çiseleme",
            53: "Çiseleme",
            55: "Çiseleme",
            61: "Yağmurlu",
            63: "Yağmurlu",
            65: "Kuvvetli yağmur",
            71: "Kar yağışlı",
            73: "Kar yağışlı",
            75: "Kuvvetli kar",
            80: "Sağanak",
            81: "Sağanak",
            82: "Kuvvetli sağanak",
            95: "Gök gürültülü",
            96: "Gök gürültülü",
            99: "Gök gürültülü",
        }
        return f"{round(current['temperature_2m'])}°C", weather_codes.get(
            current["weather_code"], "Bilinmiyor"
        )
    except requests.exceptions.RequestException, KeyError, TypeError, ValueError:
        return "—", "Bilinmiyor"


def component_resize(component=None, width=1, height=1):
    if component is not None:
        component["width"] = int(width)
        component["height"] = int(height)


def save_images():
    global titles
    titles = []

    os.makedirs(
        os.path.join(current_dir, settings["files"]["resim_klasor"]), exist_ok=True
    )

    try:
        session = requests.Session()
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
            "Cookie": "__atuvc=1%7C11%2C1%7C12%2C0%7C13%2C0%7C14%2C1%7C15; __utmz=94102791.1695717018.5.2.utmcsr=google|utmccn=(organic)|utmcmd=organic|utmctr=(not%20provided); __utma=94102791.601451462.1666681422.1695721575.1695723907.8; __utmc=94102791; __utmb=94102791.6.10.1695723907",
        }
        params = {
            "na_id": "2022102507034214400428171098",
            "format": "html",
            "platformId": 1,
        }
        response = session.get(
            url="https://kocaelifenlisesi.meb.k12.tr",
            params=params,
            headers=headers,
            timeout=8,
        )
        soup = BeautifulSoup(response.text, "html.parser")
        row = soup.find("div", {"class": "owl-carousel owl-theme main-carousel"})
        div_haber = soup.find("div", {"class": "col-xl-4 haberler mt-4 mt-xl-0"})

        if row is None or div_haber is None:
            raise ValueError("Sayfa yapısı değişmiş, duyuru alanı bulunamadı.")

        base_url = "https://kocaelifenlisesi.meb.k12.tr/"
        for i, src in enumerate(row.find_all("img")):
            src_url = urljoin(base_url, str(src.get("src", "")))
            if not src_url:
                continue
            response = requests.get(src_url, timeout=8, headers=headers)
            response.raise_for_status()
            with Image.open(BytesIO(response.content)) as img:
                img.convert("RGB").save(images_dir(f"img_{i}.png"))

        for title in div_haber.find_all("p"):
            text = title.get_text(" ", strip=True)
            if text:
                titles.append(text)
    except requests.exceptions.RequestException, ValueError, AttributeError, OSError:
        pass

    if not titles or not os.path.isfile(images_dir("img_0.png")):
        # Site erişilemezse veya yapısı değiştiyse boş bir yer tutucu görsel oluştur
        placeholder_title = "Duyuru bulunamadı"
        placeholder = Image.new("RGB", (800, 500), color=(230, 230, 230))
        placeholder.save(images_dir("img_0.png"))
        titles = [placeholder_title]

    return "sa"  # :)


def resize(e: tk.Event):
    global image  # global img_item, image, titles

    if isinstance(e.widget, ttk.Window):
        for row in range(8):
            ana_menu.rowconfigure(row, minsize=e.height / 8)
            ayarlar_menu.rowconfigure(row, minsize=e.height / 2)
            genel_ayar_alan.rowconfigure(row, minsize=50)

        ana_menu.columnconfigure(0, minsize=e.width * 0.25)
        ana_menu.columnconfigure(1, minsize=e.width * 0.50)
        ana_menu.columnconfigure(2, minsize=e.width * 0.25)

        ayarlar_menu.columnconfigure(0, minsize=e.width * 0.35)
        ayarlar_menu.columnconfigure(1, minsize=e.width * 0.65)

        genel_ayar_alan.columnconfigure(0, minsize=e.width * 0.10)
        genel_ayar_alan.columnconfigure(1, minsize=e.width * 0.45)
        genel_ayar_alan.columnconfigure(2, minsize=e.width * 0.10)

        meter_size = max(min(e.width, e.height), 50)
        metre.configure(
            metersize=max(int(meter_size * (1 / 4) - 20), 50),
            textfont=("Helvetica", max(int(meter_size * (1 / 35)), 8), "bold"),
            subtextfont=("Helvetica", max(int(meter_size * (1 / 65)), 7), "bold"),
            meterthickness=max(int(meter_size * (1 / 65)), 3),
        )

        saat["font"] = font.Font(
            size=max(min(e.width, e.height) // 25, 8), weight="bold"
        )
        tarih["font"] = font.Font(
            size=max(min(e.width, e.height) // 25, 8), weight="bold"
        )
        durum["font"] = font.Font(
            size=max(min(e.width, e.height) // 25, 8), weight="bold"
        )
        kalan_sure["font"] = font.Font(
            size=max(min(e.width, e.height) // 25, 8), weight="bold"
        )
        sozlabel["font"] = font.Font(
            size=max(min(e.width, e.height) // 50, 8), weight="bold"
        )

        baslik["font"] = font.Font(
            size=max(min(e.width, e.height) // 20, 10), weight="bold"
        )
        duyuru_title["font"] = font.Font(
            size=max(min(e.width, e.height) // 50, 8), weight="bold"
        )
        # print(font.Font(size=max(min(e.width, e.height) // 50, 8), weight="bold").measure(duyuru_title["text"]))
        credit["font"] = font.Font(
            size=max(min(e.width, e.height) // 65, 8), weight="bold"
        )

        derecelabel["font"] = font.Font(
            size=max(min(e.width, e.height) // 20, 10), weight="bold"
        )
        durumlabel["font"] = font.Font(
            size=max(min(e.width, e.height) // 30, 9), weight="bold"
        )
        yemekliste["font"] = font.Font(
            size=max(min(e.width, e.height) // 30, 9), weight="bold"
        )
        nobetciliste["font"] = font.Font(
            size=max(min(e.width, e.height) // 30, 9), weight="bold"
        )
        nobetciliste["wraplength"] = max(e.width // 4 - 10, 50)

        sozlabel["wraplength"] = max(e.width // 4 - 10, 50)
        idx = (
            titles.index(duyuru_title["text"]) if duyuru_title["text"] in titles else 0
        )
        image_path = images_dir(f"img_{idx}.png")
        if not os.path.isfile(image_path):
            image_path = images_dir("img_0.png")
        with Image.open(image_path) as img:
            image = ImageTk.PhotoImage(
                img.copy().resize((max(e.width // 2, 1), max(e.height // 8 * 5, 1)))
            )
        duyuru.itemconfigure(img_item, image=image)


def zaman():
    def gmtimee(a):
        if len(a) < 8:
            return "0" + a
        else:
            return a

    global now
    now = datetime.datetime.now(timezone)
    metre.configure(
        amountused=min(max((yks - now).days, 0), meter_total), amounttotal=meter_total
    )
    saat.configure(text=now.strftime("%H:%M:%S"))
    tarih.configure(text=now.strftime("%d/%m/%Y"))

    for prev_item, item, next_item in zip(
        (prev_item_of_list + list_zil[:-1]),
        list_zil,
        (list_zil[1:] + next_item_of_list),
    ):
        first_time = get_time(prev_item).replace(tzinfo=timezone)
        second_time = get_time(item).replace(tzinfo=timezone)
        third_time = get_time(next_item).replace(tzinfo=timezone)

        if first_time <= now < second_time:
            durum["text"] = prev_item[2]
            lissst = (str(second_time - now)).replace(".", ":").split(":")
            kalan_sure["text"] = gmtimee(f"{lissst[0]}:{lissst[1]}:{lissst[2]}")
        elif second_time <= now < third_time:
            durum["text"] = item[2]
            lissst = (str(third_time - now)).replace(".", ":").split(":")
            kalan_sure["text"] = gmtimee(f"{lissst[0]}:{lissst[1]}:{lissst[2]}")

        # print(f"{tag_day} -> {tag_saat} : {item_saat}")
        # print(f"{prev_item} - {item} - {next_item}")
        # print(type(first_time))

    """
    for i in range(0, len(ziller.keys())):
        alfa = tuple(map(int, list(ziller.values())[i].split(":")))
        alfa2 = datetime.timedelta(hours=alfa[0], minutes=alfa[1])
        beta = tuple(map(int, list(ziller.values())[(i + 1) % len(ziller.keys())].split(":")))
        beta2 = datetime.timedelta(hours=beta[0], minutes=beta[1], days=(i + 1) // len(ziller.keys()))
        teta = datetime.timedelta(hours=now.hour, minutes=now.minute, seconds=now.second)

        if teta > alfa2 and teta < beta2:
            durum["text"] = list(ziller.keys())[i]
            if len(str(beta2 - teta)) < 8:
                kalan_sure["text"] = "0" + str(beta2 - teta)
            else:
                kalan_sure["text"] = str(beta2 - teta)
    """

    durum.after(1000, zaman)


def degisim():
    global image  # global image, img_item

    hava_durumu = get_weather()
    derecelabel["text"] = hava_durumu[0]
    durumlabel["text"] = hava_durumu[1]

    sozlabel["text"] = random.choice(sozler)
    duyuru_title["text"] = random.choice(titles) if titles else "Duyuru bulunamadı"

    s_width = max(screen.winfo_width(), 1)
    s_height = max(screen.winfo_height(), 1)
    idx = titles.index(duyuru_title["text"]) if duyuru_title["text"] in titles else 0
    image_path = images_dir(f"img_{idx}.png")
    if not os.path.isfile(image_path):
        image_path = images_dir("img_0.png")
    with Image.open(image_path) as img:
        image = ImageTk.PhotoImage(
            img.copy().resize((max(s_width // 2, 1), max(s_height // 8 * 5, 1)))
        )
    duyuru.itemconfigure(img_item, image=image)

    duyuru.after(25000, degisim)


def fullscreen(e):
    screen.attributes("-fullscreen", not screen.attributes("-fullscreen"))


def images_dir(img_path: str | None = None):
    if not (img_path is None):
        return os.path.join(current_dir, settings["files"]["resim_klasor"], img_path)
    raise ImportError


def get_time(list_of_zil):
    saat, dakika = map(int, list_of_zil[-1].split(":"))
    saat_dakika: tuple[int, int] = (saat, dakika)
    # saat_dakika: tuple[int, int] = tuple(int(x) for x in list_of_zil[-1].split(":"))
    return datetime.datetime(
        now.year, now.month, now.day, saat_dakika[0], saat_dakika[1], tzinfo=timezone
    ) - datetime.timedelta(
        days=(now.weekday() - days.index(list_of_zil[1]) + list_of_zil[0] * 7)
    )


def save_settings():
    settings["okul_adi"] = okul_adi_var.get()
    settings["files"]["nobetci_listesi"] = goreli_yol(nobetci_liste_var.get().strip())
    settings["files"]["yemek_listesi"] = goreli_yol(yemek_liste_var.get().strip())
    settings["dates"]["okul_acilis"] = _dateentry_get(yks_ilk_de)
    settings["dates"]["yks"] = _dateentry_get(yks_son_de)

    with open(settings_file, "w", encoding="utf-8") as file:
        json.dump(settings, file, ensure_ascii=False, indent=2)
    messagebox.showinfo(
        "Ayarlar Kaydedildi", "Uygulanması için programı yeniden başlatınız."
    )


current_dir = os.path.dirname(os.path.abspath(__file__))
settings_file = os.path.join(current_dir, "settings.json")


def _default_settings():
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
            "Hayatta en önemli şey, kendini geliştirmektir."],
        "dates": {
            "okul_acilis": datetime.datetime.now(timezone).strftime("%d.%m.%Y"),
            "yks": (
                datetime.datetime.now(timezone) + datetime.timedelta(days=300)
            ).strftime("%d.%m.%Y"),
        },
        "files": {
            "resim_klasor": "Resimler",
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


def _load_settings():
    if not os.path.isfile(settings_file):
        data = _default_settings()
        with open(settings_file, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        return data

    try:
        with open(settings_file, "r", encoding="utf-8") as file:
            data = json.load(file)
    except OSError, json.JSONDecodeError:
        data = _default_settings()

    defaults = _default_settings()
    for key, value in defaults.items():
        if key not in data or not isinstance(data[key], type(value)):
            data[key] = value

    if not data.get("days"):
        data["days"] = list(defaults["days"])
    if not data.get("ziller"):
        data["ziller"] = defaults["ziller"]
    for day in data["days"]:
        data["ziller"].setdefault(day, {})

    try:
        with open(settings_file, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
    except OSError:
        pass
    return data


settings = _load_settings()
titles = []
sozler = settings["sozler"] or [""]
ziller: dict[str, dict[str, str]] = settings["ziller"]
days = tuple(settings.get("days") or ziller.keys())

list_zil = []
for tag_day, item_day in ziller.items():
    for tag_saat, item_saat in item_day.items():
        try:
            datetime.datetime.strptime(item_saat, "%H:%M").replace(tzinfo=timezone)
        except TypeError, ValueError:
            continue
        list_zil.append([0, tag_day, tag_saat, item_saat])

if not list_zil:
    # Saat ayarları bozuksa bile programın açılmasını sağla.
    ziller[days[0]] = {"zil1": "08:30", "zil2": "09:20"}
    list_zil = [[0, days[0], "zil1", "08:30"], [0, days[0], "zil2", "09:20"]]

prev_item_of_list = [list_zil[-1].copy()]
next_item_of_list = [list_zil[0].copy()]
prev_item_of_list[0][0] = -1
next_item_of_list[0][0] = 1


screen = ttk.Window(
    themename=settings["bg_theme"],
    title=settings["title"],
    size=(800, 500),
    minsize=(800, 500),
)
screen.attributes("-fullscreen", True)

style: ttk.Style = screen.style
theme_colors = style.colors

# print(type(theme_colors))

BG = theme_colors.bg  # type: ignore
FG = theme_colors.fg  # type: ignore
INPUT_BG = theme_colors.inputbg  # type: ignore
INPUT_FG = theme_colors.inputfg  # type: ignore
BORDER = theme_colors.border  # type: ignore

ana_menu = tk.Frame(screen, background=BG)
ana_menu.pack(expand=True, fill="both")

# ----------Frame----------
saat_alan = tk.Frame(
    ana_menu,
    width=200,
    height=150,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)
derse_kalan_alan = tk.Frame(
    ana_menu,
    width=200,
    height=150,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)
yks_alan = tk.Frame(
    ana_menu,
    width=200,
    height=150,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)
bilgi_alan = tk.Frame(
    ana_menu,
    width=200,
    height=150,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)

baslik_alan = tk.Frame(
    ana_menu,
    width=400,
    height=150,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)
duyuru_alan = tk.Frame(
    ana_menu,
    width=400,
    height=450,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)

havadurumu_alan = tk.Frame(
    ana_menu,
    width=200,
    height=150,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)
yemek_alan = tk.Frame(
    ana_menu,
    width=200,
    height=225,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)
nobetci_alan = tk.Frame(
    ana_menu,
    width=200,
    height=225,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)

saat_alan.grid(row=0, column=0, sticky="nwes", rowspan=2)
derse_kalan_alan.grid(row=2, column=0, sticky="nwes", rowspan=2)
yks_alan.grid(row=4, column=0, sticky="nwes", rowspan=2)
bilgi_alan.grid(row=6, column=0, sticky="nwes", rowspan=2)

baslik_alan.grid(row=0, column=1, sticky="nwes", rowspan=2)
duyuru_alan.grid(row=2, column=1, sticky="nwes", rowspan=6)

havadurumu_alan.grid(row=0, column=2, sticky="nwes", rowspan=2)
yemek_alan.grid(row=2, column=2, sticky="nwes", rowspan=3)
nobetci_alan.grid(row=5, column=2, sticky="nwes", rowspan=3)

ayarlar_menu = tk.Frame(screen, background=BG)
ayarlar_menu.pack(expand=True, fill="both")

ziller_alan = tk.Frame(
    ayarlar_menu,
    width=300,
    height=600,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)
genel_ayar_alan = tk.Frame(
    ayarlar_menu,
    width=500,
    height=300,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)
yazilar_alan = tk.Frame(
    ayarlar_menu,
    width=500,
    height=300,
    highlightbackground=BORDER,
    highlightthickness=2,
    background=BG,
)

ziller_alan.grid(row=0, column=0, sticky="nwes", rowspan=2)
genel_ayar_alan.grid(row=0, column=1, sticky="nwes")
yazilar_alan.grid(row=1, column=1, sticky="nwes")

zil_frame_kaydetme = Settings(ziller_alan)
zil_frame_kaydetme.pack(fill="both", expand=True)

yemek_liste_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=BORDER, highlightthickness=0, background=BG
)
yemek_liste_frame.grid(row=1, column=1, sticky="nwes")

nobet_liste_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=BORDER, highlightthickness=0, background=BG
)
nobet_liste_frame.grid(row=2, column=1, sticky="nwes")

okul_adi_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=BORDER, highlightthickness=0, background=BG
)
okul_adi_frame.grid(row=3, column=1, sticky="nwes")

okul_tarih_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=BORDER, highlightthickness=0, background=BG
)
okul_tarih_frame.grid(row=4, column=1, sticky="nwes")

okul_tarih2_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=BORDER, highlightthickness=0, background=BG
)
okul_tarih2_frame.grid(row=5, column=1, sticky="nwes")

save_button_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=BORDER, highlightthickness=0, background=BG
)
save_button_frame.grid(row=7, column=1, sticky="nwes")

# ----------Settings----------
yks_son_label = ttk.Label(okul_tarih2_frame, text="YKS Sınav Tarihi:")
yks_son_de = ttk.DateEntry(okul_tarih2_frame)
yks_son_label.pack(side=tk.LEFT, padx=5, anchor="center")
yks_son_de.pack(side=tk.RIGHT, padx=5, fill="x", expand=True, anchor="center")

yks_ilk_label = ttk.Label(okul_tarih_frame, text="Okul Açılış Tarihi:")
yks_ilk_de = ttk.DateEntry(okul_tarih_frame)
yks_ilk_label.pack(side=tk.LEFT, padx=5, anchor="center")
yks_ilk_de.pack(side=tk.RIGHT, padx=5, fill="x", expand=True, anchor="center")


def _dateentry_get(entry):
    try:
        return entry.get_date().strftime("%d.%m.%Y")
    except AttributeError, ValueError:
        return entry.get()


def _set_dateentry(entry, value):
    try:
        entry.entry.delete(0, tk.END)
        entry.entry.insert(0, value)
    except AttributeError:
        entry.delete(0, tk.END)
        entry.insert(0, value)


_set_dateentry(yks_ilk_de, settings["dates"]["okul_acilis"])
_set_dateentry(yks_son_de, settings["dates"]["yks"])

okul_adi_var = tk.StringVar()
nobetci_liste_var = tk.StringVar()
yemek_liste_var = tk.StringVar()
# okul_adi_var.trace("w", change_okul_adi)

okul_adi_label = ttk.Label(okul_adi_frame, text="Okul Adı:")
okul_adi_txt = ttk.Entry(okul_adi_frame, textvariable=okul_adi_var)
okul_adi_var.set(settings["okul_adi"])
okul_adi_label.pack(side=tk.LEFT, padx=5, anchor="center")
okul_adi_txt.pack(side=tk.RIGHT, padx=5, fill="x", expand=True, anchor="center")

yemek_liste_txt = ttk.Entry(yemek_liste_frame, textvariable=yemek_liste_var)
yemek_save_button = ttk.Button(
    yemek_liste_frame,
    text="Dosya Seç",
    command=lambda: file_open(text_var=yemek_liste_var),
)
yemek_save_button.pack(side=tk.RIGHT, padx=5, anchor="center")
yemek_liste_txt.pack(side=tk.LEFT, padx=5, fill="x", expand=True, anchor="center")

nobetci_liste_txt = ttk.Entry(nobet_liste_frame, textvariable=nobetci_liste_var)
nobetci_save_button = ttk.Button(
    nobet_liste_frame,
    text="Dosya Seç",
    command=lambda: file_open(text_var=nobetci_liste_var),
)
nobetci_save_button.pack(side=tk.RIGHT, padx=5, anchor="center")
nobetci_liste_txt.pack(side=tk.LEFT, padx=5, fill="x", expand=True, anchor="center")

save_button = ttk.Button(
    save_button_frame, text="Kaydet", bootstyle="success", command=save_settings
)
save_button.pack(anchor="center")

menuler = [ana_menu, ayarlar_menu]

ilk = datetime.datetime.strptime(settings["dates"]["okul_acilis"], "%d.%m.%Y").replace(
    tzinfo=timezone
)
now = datetime.datetime.now(tz=timezone)
yks = datetime.datetime.strptime(settings["dates"]["yks"], "%d.%m.%Y").replace(
    tzinfo=timezone
)

# print(datetime.datetime.strptime(settings["dates"]["okul_acilis"], '%d.%m.%Y') - datetime.datetime.strptime(settings["dates"]["yks"], '%d.%m.%Y'))

meter_total = max((yks - ilk).days, 1)
meter_used = min(max((yks - now).days, 0), meter_total)

metre = ttk.Meter(
    yks_alan,
    metersize=130,
    padding=10,
    amountused=meter_used,
    amounttotal=meter_total,
    metertype="full",
    subtext="YKS'ye kalan gün",
    interactive=False,
    textfont=("Helvetica", 20, "bold"),
    subtextfont=("Helvetica", 10, "bold"),
    meterthickness=10,
    #     bootstyle=ttk.DEFAULT
)
metre.pack(expand=True)

# ----------Components----------
baslik = ttk.Label(baslik_alan, text=settings["okul_adi"], anchor="center")
baslik.pack(expand=True)

saat = ttk.Label(saat_alan, text="00:00:00", anchor="center")
saat.pack(expand=True)

tarih = ttk.Label(saat_alan, text="1/1/2000", anchor="center")
tarih.pack(expand=True)

durum = ttk.Label(derse_kalan_alan, text="1.Ders", anchor="center")
durum.pack(expand=True)

kalan_sure = ttk.Label(derse_kalan_alan, text="00:10:00", anchor="center")
kalan_sure.pack(expand=True)

yemekliste = tk.Label(
    yemek_alan,
    text=yemekyemek(settings["files"]["yemek_listesi"]),
    justify="left",
    background=BG,
    foreground=FG,
)
yemekliste.pack(fill=tk.BOTH, expand=True)

nobetciliste = tk.Label(
    nobetci_alan,
    text=nobetci(settings["files"]["nobetci_listesi"]),
    justify="left",
    background=BG,
    foreground=FG,
)
nobetciliste.pack(fill=tk.BOTH, expand=True)

derecelabel = ttk.Label(havadurumu_alan, text="25°", anchor="center")
derecelabel.pack(expand=True)

durumlabel = ttk.Label(havadurumu_alan, text="Güneşli", anchor="center")
durumlabel.pack(expand=True)

sozlabel = ttk.Label(bilgi_alan, text=sozler[0], anchor="center", wraplength=200)
sozlabel.pack(expand=True)

duyuru_title = ttk.Label(duyuru_alan, text="Kocaeli Fen Lisesi", anchor="center")
duyuru_title.pack(fill="x", pady=(5, 0))

duyuru = tk.Canvas(duyuru_alan, background=BG, highlightthickness=0)
duyuru.pack(expand=True, fill="both", pady=(5, 5))

save_images()  # img_0.png (veya yer tutucu görsel) burada oluşturulur
with Image.open(images_dir("img_0.png")) as initial_image:
    image = ImageTk.PhotoImage(
        initial_image.copy().resize(
            (
                max(screen.winfo_screenwidth() // 2, 1),
                max(screen.winfo_screenheight() // 8 * 5, 1),
            )
        )
    )
img_item = duyuru.create_image(0, 0, image=image, anchor=tk.NW)

credit = ttk.Label(
    duyuru_alan, text="Yusuf Bayraktar && Yusuf Hasan Onkun", anchor="center"
)
credit.pack(fill="x")

screen.bind("<Configure>", resize)
screen.bind("<F11>", fullscreen)
screen.bind("<Escape>", switch_menu)

print("%0")
switch_menu(ana_menu)
print("%50")
zaman()
print("%75")
degisim()
print("%100")

nobetci_liste_txt.insert(
    tk.END, string=settings["files"]["nobetci_listesi"]
)  # os.path.join(current_dir, settings["files"]["nobetci_listesi"])
yemek_liste_txt.insert(tk.END, string=settings["files"]["yemek_listesi"])
nobetciliste["text"] = nobetci(settings["files"]["nobetci_listesi"])
yemekliste["text"] = yemekyemek(settings["files"]["yemek_listesi"])


screen.mainloop()
