#!/usr/bin/python
# -*- coding: utf-8 -*-  # noqa: UP009
import datetime
import json
import os
import random
import tkinter as tk
from io import BytesIO

# import ssl
from tkinter import filedialog, font, messagebox

import pandas as pd
import requests
import ttkbootstrap as ttk
import tzlocal
from bs4 import BeautifulSoup
from PIL import Image, ImageTk
from ttkbootstrap.themes.standard import STANDARD_THEMES

# from ttkbootstrap.themes. import USER_THEMES
import ScrollableFrame2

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
        tk.Frame.__init__(self, parent)

        self.frame_zil = None
        self.save_button = None
        self.add_button = None
        self.title = None
        self.buttons = None
        self.sag_button = None
        self.sol_button = None
        self.ziller = None
        self.labels = None
        self.hafta_gunu = 0

        self.update()

    def ekle(self):
        F = tk.Frame(self.frame_zil.interior, background="white")
        E1 = tk.Entry(F)
        E1.insert(
            0, (self.ziller[-1][1].get() + "2" if len(self.ziller) > 0 else "zil")
        )
        E2 = tk.Entry(F)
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
        with open("ziller.json", "r", encoding="utf-8") as file:
            ziller2 = json.loads(file.read())

        save = {}
        for widgets in self.ziller:
            save[widgets[1].get()] = widgets[2].get()

        with open("ziller.json", "w", encoding="utf-8") as file:
            ziller2[settings["days"][self.hafta_gunu]] = save
            file.write(str(ziller2).replace("'", '"'))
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

        self.labels = tk.Frame(self, width=self.winfo_width())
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

        self.frame_zil = ScrollableFrame2.VerticalScrolledFrame(self)
        self.frame_zil.pack(fill=tk.Y, expand=True)

        self.ziller = []
        for x in range(len(list(ziller[settings["days"][self.hafta_gunu]].keys()))):
            F = tk.Frame(self.frame_zil.interior, background="white")
            E1 = tk.Entry(F)
            E1.insert(0, list(ziller[settings["days"][self.hafta_gunu]].keys())[x])
            E2 = tk.Entry(F)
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

        self.buttons = tk.Frame(self, width=self.frame_zil.winfo_width())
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
    except:
        return False


def switch_menu(menu: tk.Frame):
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


def temizle_yemek(yemekk, gunn):
    if gunn in list(yemekk.keys()) and isinstance(yemekk[gunn], str):
        return yemekk[gunn].replace("\n", " ").split("/")
    return []


def temizle_nobet(nobett, gunn):
    if gunn in list(nobett.keys()) and isinstance(nobett[gunn], str):
        return " ".join([x.capitalize() for x in nobett[gunn].split(" ")])
    return ""


def nobetci(file_directory: str | None = None):
    if not (file_directory is None):
        if os.path.isfile(file_directory):
            df = pd.read_excel(file_directory, index_col=0)
            gun = datetime.datetime.now().strftime("%d.%m.%Y")
            nobetler = df.to_dict()

            nobet1 = temizle_nobet(nobetler["1. KAT"], gun)
            nobet2 = temizle_nobet(nobetler["2. KAT"], gun)
            bellos = temizle_nobet(nobetler["BELLETMEN"], gun)

            return f"Nöbetçi Öğretmen:\n\n{nobet1}\n{nobet2}\n{bellos}"
        else:
            # pass
            # switch_menu(ayarlar_menu)
            return nobetci(file_open("nöbetçi Dosyası Bulunamadı", nobetci_liste_var))

            # messagebox.showinfo("Ayarlar Kaydedildi", "Uygulanması için programı yeniden başlatınız.")
    return False


def yemekyemek(file_directory: str | None = None):
    if not (file_directory is None):
        if os.path.isfile(file_directory):
            df = pd.read_excel(file_directory, index_col=0)
            gun = datetime.datetime.now(tz=timezone).strftime("%d.%m.%Y")
            yemekler = df.to_dict()

            temizle_yemek(yemekler["KAHVALTI"], gun)
            yemek_oglen = temizle_yemek(yemekler["ÖĞLEN"], gun)
            temizle_yemek(yemekler["AKŞAM"], gun)
            temizle_yemek(yemekler["ARA ÖĞÜN"], gun)

            return "Yemekler:\n\n{}".format("\n".join(yemek_oglen))
        else:
            # pass
            # switch_menu(ayarlar_menu)
            return yemekyemek(file_open("Yemek Dosyası Bulunamadı", yemek_liste_var))
    return False


def file_open(title: str = "Select a File", text_var: tk.StringVar | None = None):
    filePath = filedialog.askopenfilename(
        initialdir=current_dir,
        title=title,
        filetype=(("Excel File", ".xlsx"), ("All Files", "*.*")),
    )
    text_var.set(filePath)
    return filePath


def get_weather(
    website_url="https://weather.com/tr-TR/weather/today/l/a9f1b602789b18490af6eca782e76a7167e2d8e27398a1eb6bb1ae20c47522b8",
):
    with requests.Session() as session:
        response = session.get(url=website_url)
        soup = BeautifulSoup(response.text, "html.parser")
        derece = soup.find("span", {"class": "CurrentConditions--tempValue--MHmYY"})
        durum = soup.find("div", {"class": "CurrentConditions--phraseValue--mZC_p"})

        return 32, "Güneşli"
        return derece.text, durum.text


def component_resize(component=None, width=1, height=1):
    if component != None:
        component["width"] = int(width)
        component["height"] = int(height)


def save_images():
    global titles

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
        url="https://kocaelifenlisesi.meb.k12.tr", params=params, headers=headers
    )
    soup = BeautifulSoup(response.text, "html.parser")
    row = soup.find("div", {"class": "owl-carousel owl-theme main-carousel"})
    div_haber = soup.find("div", {"class": "col-xl-4 haberler mt-4 mt-xl-0"})

    for i, src in enumerate(row.find_all("img")):
        img = Image.open(
            BytesIO(
                requests.get("https://kocaelifenlisesi.meb.k12.tr" + src["src"]).content
            )
        )
        img.save(images_dir(f"img_{i}.png"))

    for title in div_haber.find_all("p"):
        titles.append(title.text)
    return "sa"


def resize(e: tk.Event):
    global img_item, image, titles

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

        meter_size = min(e.width, e.height)
        metre.configure(
            metersize=int(meter_size * (1 / 4) - 20),
            textfont=("Helvetica", int(meter_size * (1 / 35)), "bold"),
            subtextfont=("Helvetica", int(meter_size * (1 / 65)), "bold"),
            meterthickness=int(meter_size * (1 / 65)),
        )

        saat["font"] = font.Font(size=min(e.width, e.height) // 25, weight="bold")
        tarih["font"] = font.Font(size=min(e.width, e.height) // 25, weight="bold")
        durum["font"] = font.Font(size=min(e.width, e.height) // 25, weight="bold")
        kalan_sure["font"] = font.Font(size=min(e.width, e.height) // 25, weight="bold")
        sozlabel["font"] = font.Font(size=min(e.width, e.height) // 50, weight="bold")

        baslik["font"] = font.Font(size=min(e.width, e.height) // 20, weight="bold")
        duyuru_title["font"] = font.Font(
            size=min(e.width, e.height) // 50, weight="bold"
        )
        # print(font.Font(size=min(e.width, e.height) // 50, weight="bold").measure(duyuru_title["text"]))
        credit["font"] = font.Font(size=min(e.width, e.height) // 65, weight="bold")

        derecelabel["font"] = font.Font(
            size=min(e.width, e.height) // 20, weight="bold"
        )
        durumlabel["font"] = font.Font(size=min(e.width, e.height) // 30, weight="bold")
        yemekliste["font"] = font.Font(size=min(e.width, e.height) // 30, weight="bold")
        nobetciliste["font"] = font.Font(
            size=min(e.width, e.height) // 30, weight="bold"
        )

        sozlabel["wraplength"] = e.width // 4 - 10
        image = ImageTk.PhotoImage(
            Image.open(
                images_dir("img_{}.png".format(titles.index(duyuru_title["text"])))
            ).resize((e.width // 2, e.height // 8 * 5))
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
    metre.configure(amountused=(yks - now).days, amounttotal=(yks - ilk).days)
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
    global image, img_item

    hava_durumu = get_weather()
    derecelabel["text"] = hava_durumu[0]
    durumlabel["text"] = hava_durumu[1]

    sozlabel["text"] = random.choice(sozler)
    duyuru_title["text"] = random.choice(titles)

    s_width, s_height, *_ = [
        int(x) for x in screen.winfo_geometry().replace("+", "x").split("x")
    ]
    if s_width < screen.winfo_screenmmwidth():
        s_width = screen.winfo_screenmmwidth()
        s_height = screen.winfo_screenmmheight()
    image = ImageTk.PhotoImage(
        Image.open(images_dir(f"img_{titles.index(duyuru_title['text'])}.png")).resize(
            (s_width // 2, s_height // 8 * 5)
        )
    )
    duyuru.itemconfigure(img_item, image=image)

    duyuru.after(25000, degisim)


def fullscreen(e):
    screen.attributes("-fullscreen", not screen.attributes("-fullscreen"))


def images_dir(img_path: str | None = None):
    if not (img_path is None):
        return os.path.join(current_dir, settings["files"]["resim_klasor"], img_path)


def get_time(list_of_zil):
    saat_dakika: tuple[int, int] = tuple(int(x) for x in list_of_zil[-1].split(":"))
    return datetime.datetime(
        now.year, now.month, now.day, saat_dakika[0], saat_dakika[1]
    ) - datetime.timedelta(
        days=(now.weekday() - days.index(list_of_zil[1]) + list_of_zil[0] * 7)
    )


def save_settings():
    settings["okul_adi"] = okul_adi_var.get()
    settings["files"]["nobetci_listesi"] = nobetci_liste_var.get()
    settings["files"]["yemek_listesi"] = yemek_liste_var.get()

    with open("settings.json", "w+", encoding="utf-8") as file:
        file.write(str(settings).replace("'", '"'))
        messagebox.showinfo(
            "Ayarlar Kaydedildi", "Uygulanması için programı yeniden başlatınız."
        )


with open("settings.json", "r+", encoding="utf-8") as file:
    settings = json.loads(file.read())

current_dir = os.getcwd()
titles = []
THEMES = {**STANDARD_THEMES}
bg_theme = THEMES[settings["bg_theme"]]["colors"]["primary"]
sozler = settings["sozler"]
ziller: dict[str, dict[str, str]] = settings["ziller"]
days = tuple(ziller.keys())

list_zil = []
for tag_day, item_day in ziller.items():
    for tag_saat, item_saat in item_day.items():
        list_zil.append([0, tag_day, tag_saat, item_saat])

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

ana_menu = tk.Frame(screen)
ana_menu.pack(expand=True, fill="both")

# ----------Frame----------
saat_alan = tk.Frame(
    ana_menu, width=200, height=150, highlightbackground=bg_theme, highlightthickness=2
)
derse_kalan_alan = tk.Frame(
    ana_menu, width=200, height=150, highlightbackground=bg_theme, highlightthickness=2
)
yks_alan = tk.Frame(
    ana_menu, width=200, height=150, highlightbackground=bg_theme, highlightthickness=2
)
bilgi_alan = tk.Frame(
    ana_menu, width=200, height=150, highlightbackground=bg_theme, highlightthickness=2
)

baslik_alan = tk.Frame(
    ana_menu, width=400, height=150, highlightbackground=bg_theme, highlightthickness=2
)
duyuru_alan = tk.Frame(
    ana_menu, width=400, height=450, highlightbackground=bg_theme, highlightthickness=2
)

havadurumu_alan = tk.Frame(
    ana_menu, width=200, height=150, highlightbackground=bg_theme, highlightthickness=2
)
yemek_alan = tk.Frame(
    ana_menu, width=200, height=225, highlightbackground=bg_theme, highlightthickness=2
)
nobetci_alan = tk.Frame(
    ana_menu, width=200, height=225, highlightbackground=bg_theme, highlightthickness=2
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

ayarlar_menu = tk.Frame(screen)
ayarlar_menu.pack(expand=True, fill="both")

ziller_alan = tk.Frame(
    ayarlar_menu,
    width=300,
    height=600,
    highlightbackground=bg_theme,
    highlightthickness=2,
)
genel_ayar_alan = tk.Frame(
    ayarlar_menu,
    width=500,
    height=300,
    highlightbackground=bg_theme,
    highlightthickness=2,
)
yazilar_alan = tk.Frame(
    ayarlar_menu,
    width=500,
    height=300,
    highlightbackground=bg_theme,
    highlightthickness=2,
)

ziller_alan.grid(row=0, column=0, sticky="nwes", rowspan=2)
genel_ayar_alan.grid(row=0, column=1, sticky="nwes")
yazilar_alan.grid(row=1, column=1, sticky="nwes")

zil_frame_kaydetme = Settings(ziller_alan)
zil_frame_kaydetme.pack(fill="both", expand=True)

yemek_liste_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=bg_theme, highlightthickness=0
)
yemek_liste_frame.grid(row=1, column=1, sticky="nwes")

nobet_liste_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=bg_theme, highlightthickness=0
)
nobet_liste_frame.grid(row=2, column=1, sticky="nwes")

okul_adi_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=bg_theme, highlightthickness=0
)
okul_adi_frame.grid(row=3, column=1, sticky="nwes")

okul_tarih_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=bg_theme, highlightthickness=0
)
okul_tarih_frame.grid(row=4, column=1, sticky="nwes")

okul_tarih2_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=bg_theme, highlightthickness=0
)
okul_tarih2_frame.grid(row=5, column=1, sticky="nwes")

save_button_frame = tk.Frame(
    genel_ayar_alan, highlightbackground=bg_theme, highlightthickness=0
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
    command=lambda x: file_open(text_var=yemek_liste_var),
)
yemek_save_button.pack(side=tk.RIGHT, padx=5, anchor="center")
yemek_liste_txt.pack(side=tk.LEFT, padx=5, fill="x", expand=True, anchor="center")

nobetci_liste_txt = ttk.Entry(nobet_liste_frame, textvariable=nobetci_liste_var)
nobetci_save_button = ttk.Button(
    nobet_liste_frame,
    text="Dosya Seç",
    command=lambda x: file_open(text_var=nobetci_liste_var),
)
nobetci_save_button.pack(side=tk.RIGHT, padx=5, anchor="center")
nobetci_liste_txt.pack(side=tk.LEFT, padx=5, fill="x", expand=True, anchor="center")

save_button = ttk.Button(
    save_button_frame, text="Kaydet", bootstyle="success", command=save_settings
)
save_button.pack(anchor="center")

menuler = [ana_menu, ayarlar_menu]

timezone = tzlocal.get_localzone()
ilk = datetime.datetime.strptime(settings["dates"]["okul_acilis"], "%d.%m.%Y").replace(
    tzinfo=timezone
)
now = datetime.datetime.now(tz=timezone)
yks = datetime.datetime.strptime(settings["dates"]["yks"], "%d.%m.%Y").replace(
    tzinfo=timezone
)

# print(datetime.datetime.strptime(settings["dates"]["okul_acilis"], '%d.%m.%Y') - datetime.datetime.strptime(settings["dates"]["yks"], '%d.%m.%Y'))

metre = ttk.Meter(
    yks_alan,
    metersize=130,
    padding=10,
    amountused=(yks - now).days,
    amounttotal=(yks - ilk).days,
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
    yemek_alan, text=yemekyemek(settings["files"]["yemek_listesi"]), justify="left"
)
yemekliste.pack(fill=tk.BOTH, expand=True)

nobetciliste = tk.Label(
    nobetci_alan, text=nobetci(settings["files"]["nobetci_listesi"])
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

duyuru = tk.Canvas(duyuru_alan)
duyuru.pack(expand=True, fill="both", pady=(5, 5))

image = ImageTk.PhotoImage(
    Image.open(images_dir(f"img_{0}.png")).resize(
        (screen.winfo_screenwidth() // 2, screen.winfo_screenheight() // 8 * 5)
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
print("%25")
save_images()
print("%50")
zaman()
print("%75")
degisim()
print("%100")

nobetci_liste_txt.insert(
    -1, string=settings["files"]["nobetci_listesi"]
)  # os.path.join(current_dir, settings["files"]["nobetci_listesi"])
yemek_liste_txt.insert(-1, string=settings["files"]["yemek_listesi"])
nobetciliste["text"] = nobetci(settings["files"]["nobetci_listesi"])
yemekliste["text"] = yemekyemek(settings["files"]["yemek_listesi"])


screen.mainloop()
