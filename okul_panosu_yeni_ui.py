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
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import ttkbootstrap as ttk
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageTk
from ttkbootstrap.themes import standard

try:
    from tzlocal import get_localzone

    timezone = get_localzone()
except ImportError:
    timezone = ZoneInfo("Europe/Istanbul")


# ============================ Tasarım belirteçleri ============================
# Koyu, sakin bir zemin üzerinde yuvarlak köşeli kartlar; tek vurgu rengi yeşil.

INK = "#0A0A0B"  # sayfa zemini
SURFACE = "#161618"  # kart zemini
SURFACE_2 = "#1C1C1F"  # girdi alanları / iç yüzeyler
LINE = "#232326"  # kart kenarlığı
TEXT = "#F5F5F7"  # birincil metin
TEXT_MUTED = "#8A8A90"  # ikincil metin
TEXT_FAINT = "#5C5C62"  # etiketler / üçüncül metin
ACCENT = "#22C55E"  # vurgu
ACCENT_SOFT = "#4ADE80"  # vurgu metni
ACCENT_DIM = "#14351F"  # vurgu rozet zemini
TRACK = "#2A2A2E"  # ölçer kanalı

THEME_NAME = "pano_koyu"
THEME_COLORS = {
    "primary": ACCENT,
    "secondary": TRACK,
    "success": ACCENT,
    "info": "#3B82F6",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "light": TRACK,
    "dark": INK,
    "bg": SURFACE,
    "fg": TEXT,
    "selectbg": TRACK,
    "selectfg": TEXT,
    "border": LINE,
    "inputfg": TEXT,
    "inputbg": SURFACE_2,
    "active": LINE,
}

RADIUS = 22  # kart köşe yarıçapı
EDGE = 30  # sayfa kenar boşluğu
GAP = 18  # kartlar arası boşluk
CARD_PAD = 26  # kart iç boşluğu

# Yazı tipi: sistemde bulunan ilk tercih kullanılır (pencere açıldıktan sonra seçilir).
FONT = "Helvetica"
FONT_TERCIHLERI = (
    "Inter",
    "SF Pro Display",
    "Segoe UI Variable Display",
    "Segoe UI",
    "Helvetica Neue",
    "Helvetica",
    "DejaVu Sans",
    "Arial",
)

# Tipografi ölçeği bu birime göre hesaplanır (bkz. resize).
BIRIM = 1080
_INCE_BOSLUK = " "


def _font_sec():
    """Sistemde bulunan ilk tercih edilen yazı tipini seçer."""
    global FONT
    try:
        mevcut = {aile.lower() for aile in font.families()}
    except tk.TclError:
        return FONT
    for aile in FONT_TERCIHLERI:
        if aile.lower() in mevcut:
            FONT = aile
            break
    return FONT


def yazi(bolen, agirlik="normal", en_az=9):
    """Ekran birimine oranlı yazı tipi. Negatif boyut = piksel."""
    return (FONT, -max(int(BIRIM / bolen), en_az), agirlik)


def aralikli(metin: str) -> str:
    """Etiketlerde harf aralığını taklit eder (Tk'de letter-spacing yok)."""
    return _INCE_BOSLUK.join(metin.upper())


def _zemin(parent) -> str:
    """Bir üst öğenin arka plan rengini döndürür."""
    try:
        return str(parent.cget("background"))
    except tk.TclError:
        return SURFACE


# ---------------------- Yuvarlak köşeli yüzey çizimi ----------------------
# Köşeler yüksek çözünürlükte üretilip küçültülür (kenar yumuşatma için),
# düz kenarlar ise doğrudan doldurulur; böylece kart boyutundan bağımsız hızlıdır.

_KARO_ONBELLEK: dict = {}


def _kose_karolari(yaricap, dolgu, kenar, dis, kalinlik):
    anahtar = (yaricap, dolgu, kenar, dis, kalinlik)
    karolar = _KARO_ONBELLEK.get(anahtar)
    if karolar is None:
        oran = 4
        boy = yaricap * 2
        buyuk = Image.new("RGB", (boy * oran, boy * oran), dis)
        ImageDraw.Draw(buyuk).rounded_rectangle(
            (0, 0, boy * oran - 1, boy * oran - 1),
            radius=yaricap * oran,
            fill=dolgu,
            outline=kenar,
            width=max(kalinlik * oran, 1),
        )
        kucuk = buyuk.resize((boy, boy), Image.LANCZOS)
        karolar = (
            kucuk.crop((0, 0, yaricap, yaricap)),
            kucuk.crop((yaricap, 0, boy, yaricap)),
            kucuk.crop((0, yaricap, yaricap, boy)),
            kucuk.crop((yaricap, yaricap, boy, boy)),
        )
        _KARO_ONBELLEK[anahtar] = karolar
    return karolar


def yuvarlak_yuzey(
    genislik, yukseklik, yaricap=RADIUS, dolgu=SURFACE, kenar=LINE, dis=INK, kalinlik=1
):
    genislik = max(int(genislik), 1)
    yukseklik = max(int(yukseklik), 1)
    yaricap = max(min(int(yaricap), genislik // 2, yukseklik // 2), 0)

    yuzey = Image.new("RGB", (genislik, yukseklik), dolgu)
    if kenar != dolgu and kalinlik > 0:
        ciz = ImageDraw.Draw(yuzey)
        ciz.rectangle((0, 0, genislik - 1, kalinlik - 1), fill=kenar)
        ciz.rectangle((0, yukseklik - kalinlik, genislik - 1, yukseklik - 1), fill=kenar)
        ciz.rectangle((0, 0, kalinlik - 1, yukseklik - 1), fill=kenar)
        ciz.rectangle((genislik - kalinlik, 0, genislik - 1, yukseklik - 1), fill=kenar)

    if yaricap > 0:
        sol_ust, sag_ust, sol_alt, sag_alt = _kose_karolari(
            yaricap, dolgu, kenar, dis, kalinlik
        )
        yuzey.paste(sol_ust, (0, 0))
        yuzey.paste(sag_ust, (genislik - yaricap, 0))
        yuzey.paste(sol_alt, (0, yukseklik - yaricap))
        yuzey.paste(sag_alt, (genislik - yaricap, yukseklik - yaricap))

    return ImageTk.PhotoImage(yuzey)


def yuvarlat(gorsel: Image.Image, yaricap: int, dis: str) -> Image.Image:
    """Bir görselin köşelerini yuvarlatır, boşluğu `dis` rengiyle doldurur."""
    gorsel = gorsel.convert("RGB")
    oran = 2
    maske = Image.new("L", (gorsel.width * oran, gorsel.height * oran), 0)
    ImageDraw.Draw(maske).rounded_rectangle(
        (0, 0, gorsel.width * oran - 1, gorsel.height * oran - 1),
        radius=max(yaricap, 1) * oran,
        fill=255,
    )
    maske = maske.resize(gorsel.size, Image.LANCZOS)
    return Image.composite(gorsel, Image.new("RGB", gorsel.size, dis), maske)


class Kart(tk.Canvas):
    """Yuvarlak köşeli, kenar yumuşatmalı kart. Alt öğeler `.govde` içine konur.

    `dikey_esnek=False` iken kartın yüksekliği içeriğe göre belirlenir;
    `True` iken kart yerleşimden gelen alanı doldurur.
    """

    def __init__(
        self,
        parent,
        *,
        ic_bosluk=CARD_PAD,
        yaricap=RADIUS,
        dolgu=SURFACE,
        kenar=LINE,
        dis=None,
        dikey_esnek=False,
    ):
        dis = dis or _zemin(parent)
        super().__init__(
            parent,
            background=dis,
            highlightthickness=0,
            borderwidth=0,
            width=10,
            height=10,
        )
        self._ic_bosluk = ic_bosluk
        self._yaricap = yaricap
        self._dolgu = dolgu
        self._kenar = kenar
        self._dis = dis
        self._dikey_esnek = dikey_esnek
        self._olcu = (0, 0)
        self._arka = None
        self._bekleyen = None

        self._arka_item = self.create_image(0, 0, anchor="nw")
        self.govde = tk.Frame(self, background=dolgu)
        self._govde_item = self.create_window(
            ic_bosluk, ic_bosluk, anchor="nw", window=self.govde
        )

        self.bind("<Configure>", self._olcu_degisti)
        self.govde.bind("<Configure>", lambda e: self._yukseklik_planla())
        self._yukseklik_planla()

    def _olcu_degisti(self, event):
        if (event.width, event.height) != self._olcu:
            self._olcu = (event.width, event.height)
            self._arka = yuvarlak_yuzey(
                event.width,
                event.height,
                self._yaricap,
                self._dolgu,
                self._kenar,
                self._dis,
            )
            self.itemconfigure(self._arka_item, image=self._arka)

        self.itemconfigure(
            self._govde_item, width=max(event.width - 2 * self._ic_bosluk, 1)
        )
        if self._dikey_esnek:
            self.itemconfigure(
                self._govde_item, height=max(event.height - 2 * self._ic_bosluk, 1)
            )
        else:
            self._yukseklik_planla()

    def _yukseklik_planla(self):
        """İçeriğe göre yükseklik ayarını bir sonraki boşluğa erteler."""
        if self._dikey_esnek or self._bekleyen is not None:
            return
        self._bekleyen = self.after_idle(self._yukseklik_ayarla)

    def _yukseklik_ayarla(self):
        # Kart görünür alandan taşan bir tuval penceresi barındırdığında Tk
        # <Configure> üretmez; bu yüzden ölçü istenen yükseklikten okunur.
        self._bekleyen = None
        istenen = self.govde.winfo_reqheight() + 2 * self._ic_bosluk
        if istenen != int(self.cget("height")):
            self.configure(height=istenen)


class Rozet(tk.Canvas):
    """Hap biçimli küçük etiket (DUYURU, Canlı ...)."""

    def __init__(
        self, parent, metin, *, renk=ACCENT_SOFT, dolgu=ACCENT_DIM, kenar=None, nokta=None
    ):
        dis = _zemin(parent)
        super().__init__(
            parent, background=dis, highlightthickness=0, borderwidth=0, width=10, height=10
        )
        self._metin = metin
        self._renk = renk
        self._dolgu = dolgu
        self._kenar = kenar or dolgu
        self._nokta = nokta
        self._dis = dis
        self._arka = None
        self.yenile(yazi(76, "bold"))

    def metin_ayarla(self, metin):
        self._metin = metin
        self.yenile(self._yazi_tipi)

    def yenile(self, yazi_tipi):
        self._yazi_tipi = yazi_tipi
        olcer = font.Font(font=yazi_tipi)
        satir = olcer.metrics("linespace")

        yatay = max(int(satir * 0.95), 8)
        dikey = max(int(satir * 0.48), 4)
        nokta_capi = max(int(satir * 0.42), 5) if self._nokta else 0
        nokta_arasi = max(int(satir * 0.40), 4) if self._nokta else 0

        genislik = olcer.measure(self._metin) + 2 * yatay + nokta_capi + nokta_arasi
        yukseklik = satir + 2 * dikey
        self.configure(width=genislik, height=yukseklik)

        self.delete("all")
        self._arka = yuvarlak_yuzey(
            genislik, yukseklik, yukseklik // 2, self._dolgu, self._kenar, self._dis
        )
        self.create_image(0, 0, anchor="nw", image=self._arka)

        x = yatay
        if self._nokta:
            orta = yukseklik / 2
            self.create_oval(
                x,
                orta - nokta_capi / 2,
                x + nokta_capi,
                orta + nokta_capi / 2,
                fill=self._nokta,
                outline="",
            )
            x += nokta_capi + nokta_arasi
        self.create_text(
            x,
            yukseklik / 2,
            anchor="w",
            text=self._metin,
            fill=self._renk,
            font=yazi_tipi,
        )


# ------------------------- Ortak metin öğeleri -------------------------


def kart_etiketi(parent, metin):
    """Kartların üstündeki küçük, aralıklı, sönük başlık."""
    return tk.Label(
        parent,
        text=aralikli(metin),
        background=_zemin(parent),
        foreground=TEXT_FAINT,
        font=yazi(68, "bold"),
        anchor="w",
        justify="left",
    )


def kart_degeri(parent, metin="", bolen=22, renk=TEXT, hiza="w"):
    return tk.Label(
        parent,
        text=metin,
        background=_zemin(parent),
        foreground=renk,
        font=yazi(bolen, "bold"),
        anchor=hiza,
        justify="left",
    )


def kart_alt_degeri(parent, metin="", bolen=44, renk=TEXT_MUTED, hiza="w"):
    return tk.Label(
        parent,
        text=metin,
        background=_zemin(parent),
        foreground=renk,
        font=yazi(bolen),
        anchor=hiza,
        justify="left",
    )


def govde_metni(metin: str) -> str:
    """Kart başlığı zaten gösterildiği için veri metnindeki başlık satırını ayıklar."""
    parcalar = metin.split("\n\n", 1)
    icerik = parcalar[1] if len(parcalar) == 2 else metin
    satirlar = [s.strip() for s in icerik.splitlines()]
    return "\n".join(s for s in satirlar if s) or "—"


def _giris_kutusu(parent, **kw):
    return tk.Entry(
        parent,
        background=SURFACE_2,
        foreground=TEXT,
        insertbackground=TEXT,
        disabledbackground=SURFACE_2,
        readonlybackground=SURFACE_2,
        relief="flat",
        highlightthickness=1,
        highlightbackground=LINE,
        highlightcolor=TRACK,
        font=yazi(62),
        **kw,
    )


def _dugme(parent, metin, komut, *, vurgu=False, genislik=None):
    return tk.Button(
        parent,
        text=metin,
        command=komut,
        background=ACCENT if vurgu else SURFACE_2,
        foreground=INK if vurgu else TEXT,
        activebackground=ACCENT_SOFT if vurgu else LINE,
        activeforeground=INK if vurgu else TEXT,
        relief="flat",
        borderwidth=0,
        highlightthickness=0,
        cursor="hand2",
        padx=14,
        pady=6,
        font=yazi(62, "bold"),
        **({"width": genislik} if genislik else {}),
    )


class VerticalScrolledFrame(tk.Frame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.canvas = tk.Canvas(
            self, borderwidth=0, highlightthickness=0, background=SURFACE
        )
        # Klasik tk kaydırma çubuğu Windows'ta renklendirilemediği için
        # temayı izleyen ttk sürümü kullanılır.
        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
            bootstyle="secondary-round",
        )
        self.interior = tk.Frame(self.canvas, background=SURFACE)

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
        tk.Frame.__init__(self, parent, background=SURFACE)

        self.frame_zil: VerticalScrolledFrame(background=SURFACE)  # type: ignore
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

    def _zil_satiri(self, ad, saat):
        F = tk.Frame(self.frame_zil.interior, background=SURFACE)
        E1 = _giris_kutusu(F)
        E1.insert(0, ad)
        E2 = _giris_kutusu(F, width=8)
        E2.insert(0, saat)

        def sil(a=None):
            self.ziller.remove(a)
            a[0].destroy()

        satir = (F, E1, E2)
        B = _dugme(F, "✕", lambda: sil(satir))
        self.ziller.append(satir)

        E1.pack(side=tk.LEFT, anchor="center", fill="x", expand=True, ipady=5)
        E2.pack(side=tk.LEFT, anchor="center", padx=(8, 0), ipady=5)
        B.pack(side=tk.LEFT, anchor="center", padx=(8, 0))
        F.pack(fill="x", pady=4, padx=(0, 6))
        return satir

    def ekle(self):
        self._zil_satiri(
            (self.ziller[-1][1].get() + "2" if len(self.ziller) > 0 else "zil"),
            (self.ziller[-1][2].get() if len(self.ziller) > 0 else "12:00"),
        )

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

        self.labels = tk.Frame(self, background=SURFACE)
        self.labels.pack(fill="x", pady=(0, 18))

        self.sol_button = _dugme(self.labels, "‹", self.sol)
        self.sol_button.pack(side=tk.LEFT)

        self.sag_button = _dugme(self.labels, "›", self.sag)
        self.sag_button.pack(side=tk.RIGHT)

        self.title = tk.Label(
            self.labels,
            text=settings["days"][self.hafta_gunu],
            background=SURFACE,
            foreground=TEXT,
            font=yazi(38, "bold"),
        )
        self.title.pack(expand=True)

        self.frame_zil = VerticalScrolledFrame(self, background=SURFACE)
        self.frame_zil.pack(fill="both", expand=True)

        self.ziller = []
        gun_ziller = ziller[settings["days"][self.hafta_gunu]]
        for ad, saat in list(gun_ziller.items()):
            self._zil_satiri(ad, saat)

        self.buttons = tk.Frame(self, background=SURFACE)
        self.buttons.pack(fill="x", pady=(18, 0))

        self.add_button = _dugme(self.buttons, "Yeni Zil Ekle", self.ekle)
        self.add_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

        self.save_button = _dugme(self.buttons, "Kaydet", self.kaydet, vurgu=True)
        self.save_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))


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

        return [
            item.strip() for item in yemek.replace("\n", " ").split("/") if item.strip()
        ]

    return []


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

        return " ".join([x.capitalize() for x in nobetler[gun].split(" ")])
    return ""


def nobetci(file_directory: str | None = None):
    if not (file_directory is None):
        if os.path.isfile(file_directory):
            df = pd.read_excel(file_directory)  # , index_col=0)
            df["Tarih"] = pd.to_datetime(
                df["Tarih"], dayfirst=True, errors="coerce"
            ).dt.strftime("%d.%m.%Y")
            gun = datetime.datetime.now(tz=timezone).strftime("%d.%m.%Y")
            nobetler = df.set_index("Tarih").to_dict()

            nobet1 = temizle_nobet(nobetler.get("1. KAT", {}), gun)
            nobet2 = temizle_nobet(nobetler.get("2. KAT", {}), gun)
            bellos = temizle_nobet(nobetler.get("BELLETMEN", {}), gun)

            return f"Nöbetçi Öğretmen:\n\n{nobet1}\n{nobet2}\n{bellos}"
        else:
            secilen = file_open("Nöbetçi Dosyası Bulunamadı", nobetci_liste_var)
            if secilen:
                return nobetci(secilen)
            return "Nöbetçi listesi seçilmedi."
    return "Nöbetçi listesi seçilmedi."


def yemekyemek(file_directory: str | None = None):
    if file_directory is not None:
        if os.path.isfile(file_directory):
            df = pd.read_excel(file_directory)  # , index_col=0
            df["TARİH"] = pd.to_datetime(
                df["TARİH"], dayfirst=True, errors="coerce"
            ).dt.strftime("%d.%m.%Y")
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
    if text_var is not None and filePath:
        text_var.set(filePath)
    return filePath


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
    except (requests.exceptions.RequestException, AttributeError):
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
    except (requests.exceptions.RequestException, KeyError, TypeError, ValueError):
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
    except (requests.exceptions.RequestException, ValueError, AttributeError, OSError):
        pass

    if not titles or not os.path.isfile(images_dir("img_0.png")):
        # Site erişilemezse veya yapısı değiştiyse boş bir yer tutucu görsel oluştur
        placeholder_title = "Duyuru bulunamadı"
        placeholder = Image.new("RGB", (800, 500), color=(230, 230, 230))
        placeholder.save(images_dir("img_0.png"))
        titles = [placeholder_title]

    return "sa"  # :)


_duyuru_durumu: tuple = (None, 0, 0)


def duyuru_gorseli(zorla: bool = False):
    """Seçili duyuru görselini kart alanına oranını koruyarak yerleştirir."""
    global image, _duyuru_durumu

    genislik = max(duyuru.winfo_width(), 1)
    yukseklik = max(duyuru.winfo_height(), 1)
    if genislik < 20 or yukseklik < 20:
        return

    idx = titles.index(duyuru_title["text"]) if duyuru_title["text"] in titles else 0
    if not zorla and _duyuru_durumu == (idx, genislik, yukseklik):
        return
    _duyuru_durumu = (idx, genislik, yukseklik)

    image_path = images_dir(f"img_{idx}.png")
    if not os.path.isfile(image_path):
        image_path = images_dir("img_0.png")

    with Image.open(image_path) as img:
        kopya = img.copy()
        kopya.thumbnail((genislik, yukseklik), Image.LANCZOS)
        image = ImageTk.PhotoImage(yuvarlat(kopya, 16, SURFACE))

    duyuru.itemconfigure(img_item, image=image)
    duyuru.coords(img_item, genislik / 2, yukseklik / 2)


_pencere_olcusu: tuple = (0, 0)


def resize(e: tk.Event):
    global BIRIM, _pencere_olcusu

    if not isinstance(e.widget, ttk.Window):
        return
    if (e.width, e.height) == _pencere_olcusu:
        return
    _pencere_olcusu = (e.width, e.height)

    # Tipografi ölçeği: çok geniş ekranlarda yazıların şişmemesi için
    # yükseklik ile 16:9 karşılığı genişliğin küçüğü esas alınır.
    BIRIM = max(min(e.height, e.width * 9 / 16), 320)

    baslik["font"] = yazi(21, "bold")
    duyuru_title["font"] = yazi(30, "bold")
    credit["font"] = yazi(76)

    saat["font"] = yazi(19, "bold")
    tarih["font"] = yazi(44)
    durum["font"] = yazi(30, "bold")
    kalan_sure["font"] = yazi(44)
    derecelabel["font"] = yazi(22, "bold")
    durumlabel["font"] = yazi(44)

    yemekliste["font"] = yazi(46)
    nobetciliste["font"] = yazi(46)
    yks_yazi["font"] = yazi(48)
    sozlabel["font"] = yazi(62)

    for etiket in kart_etiketleri:
        etiket["font"] = yazi(68, "bold")

    duyuru_rozeti.yenile(yazi(76, "bold"))
    canli_rozeti.yenile(yazi(70, "bold"))

    olcer = max(int(BIRIM / 8.5), 70)
    metre.configure(
        metersize=olcer,
        meterthickness=max(int(BIRIM / 130), 4),
        textfont=yazi(34, "bold"),
        subtextfont=yazi(70, "bold"),
    )

    sozlabel["wraplength"] = max(int(e.width * 0.23) - 2 * (EDGE + CARD_PAD), 80)
    yemekliste["wraplength"] = max(int(e.width * 0.23) - 2 * (EDGE + CARD_PAD), 80)
    nobetciliste["wraplength"] = max(int(e.width * 0.23) - 2 * (EDGE + CARD_PAD), 80)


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
    hava_durumu = get_weather()
    derecelabel["text"] = hava_durumu[0]
    durumlabel["text"] = hava_durumu[1]

    sozlabel["text"] = random.choice(sozler)
    duyuru_title["text"] = random.choice(titles) if titles else "Duyuru bulunamadı"

    duyuru_gorseli(zorla=True)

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
    settings["files"]["nobetci_listesi"] = nobetci_liste_var.get()
    settings["files"]["yemek_listesi"] = yemek_liste_var.get()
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
            "Hayatta en önemli şey, kendini geliştirmektir.",
        ],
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
    except (OSError, json.JSONDecodeError):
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
        except (TypeError, ValueError):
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


# Pano paleti ttkbootstrap teması olarak kaydedilir; böylece Meter, Entry,
# Button ve DateEntry gibi ttk bileşenleri de aynı koyu dili kullanır.
standard.STANDARD_THEMES[THEME_NAME] = {"type": "dark", "colors": dict(THEME_COLORS)}

screen = ttk.Window(
    themename=THEME_NAME,
    title=settings["title"],
    size=(800, 500),
    minsize=(800, 500),
)
screen.attributes("-fullscreen", True)
screen.configure(background=INK)

style: ttk.Style = screen.style

_font_sec()
BIRIM = max(min(screen.winfo_screenheight(), screen.winfo_screenwidth() * 9 / 16), 320)

# Ölçerin boş kalan kısmı (kanal) referans tasarımdaki sönük halkaya çekilir.
style.configure("success.Meter.TLabel", space=TRACK, background=SURFACE)
style.configure("Metersubtxt.TLabel", background=SURFACE, foreground=TEXT_MUTED)
# Halka yeşil kalırken ortadaki sayı beyaz okunur.
style.configure("PanoSayac.TLabel", background=SURFACE, foreground=TEXT)

# Ayarlar ekranındaki ttk bileşenleri kart yüzeyi üzerinde durur.
style.configure("TLabel", background=SURFACE, foreground=TEXT)
style.configure("TFrame", background=SURFACE)

kart_etiketleri: list[tk.Label] = []


def _etiketle(parent, metin):
    etiket = kart_etiketi(parent, metin)
    kart_etiketleri.append(etiket)
    return etiket


# ================================ Ana pano ================================

ana_menu = tk.Frame(screen, background=INK)
ana_menu.pack(expand=True, fill="both")

alt_bant = tk.Frame(ana_menu, background=INK)
alt_bant.pack(side="bottom", fill="x")

govde = tk.Frame(ana_menu, background=INK)
govde.pack(side="top", fill="both", expand=True, padx=EDGE, pady=(EDGE, GAP))

govde.rowconfigure(0, weight=1)
govde.columnconfigure(0, weight=23, uniform="pano")
govde.columnconfigure(1, weight=54, uniform="pano")
govde.columnconfigure(2, weight=23, uniform="pano")

sol_sutun = tk.Frame(govde, background=INK)
orta_sutun = tk.Frame(govde, background=INK)
sag_sutun = tk.Frame(govde, background=INK)

sol_sutun.grid(row=0, column=0, sticky="nsew")
orta_sutun.grid(row=0, column=1, sticky="nsew", padx=GAP)
sag_sutun.grid(row=0, column=2, sticky="nsew")

# ---------------------------- Sol sütun ----------------------------
saat_alan = Kart(sol_sutun)
saat_alan.pack(fill="x")

derse_kalan_alan = Kart(sol_sutun)
derse_kalan_alan.pack(fill="x", pady=(GAP, 0))

yks_alan = Kart(sol_sutun)
yks_alan.pack(fill="x", pady=(GAP, 0))

bilgi_alan = tk.Frame(sol_sutun, background=INK)
bilgi_alan.pack(side="bottom", fill="x", pady=(GAP, 0))

# ---------------------------- Orta sütun ----------------------------
baslik_alan = tk.Frame(orta_sutun, background=INK)
baslik_alan.pack(fill="x", pady=(0, GAP))

duyuru_alan = Kart(orta_sutun, dikey_esnek=True)
duyuru_alan.pack(fill="both", expand=True)

# ---------------------------- Sağ sütun ----------------------------
havadurumu_alan = Kart(sag_sutun)
havadurumu_alan.pack(fill="x")

yemek_alan = Kart(sag_sutun, dikey_esnek=True)
yemek_alan.pack(fill="both", expand=True, pady=(GAP, 0))

nobetci_alan = Kart(sag_sutun, dikey_esnek=True)
nobetci_alan.pack(fill="both", expand=True, pady=(GAP, 0))

# ---------------------------- Alt bant ----------------------------
tk.Frame(alt_bant, background=LINE, height=1).pack(fill="x")
alt_ic = tk.Frame(alt_bant, background=INK)
alt_ic.pack(fill="x", padx=EDGE, pady=14)


# =============================== Ayarlar ===============================

ayarlar_menu = tk.Frame(screen, background=INK)
ayarlar_menu.pack(expand=True, fill="both")

ayar_govde = tk.Frame(ayarlar_menu, background=INK)
ayar_govde.pack(fill="both", expand=True, padx=EDGE, pady=EDGE)

ayar_govde.rowconfigure(0, weight=0)
ayar_govde.rowconfigure(1, weight=1)
ayar_govde.columnconfigure(0, weight=36, uniform="ayar")
ayar_govde.columnconfigure(1, weight=64, uniform="ayar")

ziller_alan = Kart(ayar_govde, dikey_esnek=True)
genel_ayar_alan = Kart(ayar_govde)
yazilar_alan = Kart(ayar_govde, dikey_esnek=True)

ziller_alan.grid(row=0, column=0, rowspan=2, sticky="nsew")
genel_ayar_alan.grid(row=0, column=1, sticky="new", padx=(GAP, 0))
yazilar_alan.grid(row=1, column=1, sticky="nsew", padx=(GAP, 0), pady=(GAP, 0))

# ----- Ziller -----
_etiketle(ziller_alan.govde, "Zil Programı").pack(fill="x", pady=(0, 16))

zil_frame_kaydetme = Settings(ziller_alan.govde)
zil_frame_kaydetme.pack(fill="both", expand=True)

# ----- Genel ayarlar -----
_etiketle(genel_ayar_alan.govde, "Genel Ayarlar").pack(fill="x", pady=(0, 18))


def _ayar_satiri(baslik_metni):
    """Ayar formunda başlıklı bir satır alanı oluşturur."""
    satir = tk.Frame(genel_ayar_alan.govde, background=SURFACE)
    satir.pack(fill="x", pady=(0, 16))
    tk.Label(
        satir,
        text=baslik_metni,
        background=SURFACE,
        foreground=TEXT_MUTED,
        font=yazi(62),
        anchor="w",
    ).pack(fill="x", pady=(0, 7))
    alan = tk.Frame(satir, background=SURFACE)
    alan.pack(fill="x")
    return alan


okul_adi_frame = _ayar_satiri("Okul Adı")
yemek_liste_frame = _ayar_satiri("Yemek Listesi")
nobet_liste_frame = _ayar_satiri("Nöbetçi Listesi")
okul_tarih_frame = _ayar_satiri("Okul Açılış Tarihi")
okul_tarih2_frame = _ayar_satiri("YKS Sınav Tarihi")
save_button_frame = tk.Frame(genel_ayar_alan.govde, background=SURFACE)
save_button_frame.pack(fill="x", pady=(8, 0))

# ----------Settings----------
yks_son_de = ttk.DateEntry(okul_tarih2_frame, bootstyle="secondary")
yks_son_de.pack(fill="x", expand=True)

yks_ilk_de = ttk.DateEntry(okul_tarih_frame, bootstyle="secondary")
yks_ilk_de.pack(fill="x", expand=True)


def _dateentry_get(entry):
    try:
        return entry.get_date().strftime("%d.%m.%Y")
    except (AttributeError, ValueError):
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

okul_adi_txt = _giris_kutusu(okul_adi_frame, textvariable=okul_adi_var)
okul_adi_var.set(settings["okul_adi"])
okul_adi_txt.pack(fill="x", expand=True, ipady=6)

yemek_liste_txt = _giris_kutusu(yemek_liste_frame, textvariable=yemek_liste_var)
yemek_save_button = _dugme(
    yemek_liste_frame, "Dosya Seç", lambda: file_open(text_var=yemek_liste_var)
)
yemek_save_button.pack(side=tk.RIGHT, padx=(10, 0), anchor="center")
yemek_liste_txt.pack(side=tk.LEFT, fill="x", expand=True, anchor="center", ipady=6)

nobetci_liste_txt = _giris_kutusu(nobet_liste_frame, textvariable=nobetci_liste_var)
nobetci_save_button = _dugme(
    nobet_liste_frame, "Dosya Seç", lambda: file_open(text_var=nobetci_liste_var)
)
nobetci_save_button.pack(side=tk.RIGHT, padx=(10, 0), anchor="center")
nobetci_liste_txt.pack(side=tk.LEFT, fill="x", expand=True, anchor="center", ipady=6)

save_button = _dugme(save_button_frame, "Kaydet", save_settings, vurgu=True)
save_button.pack(fill="x", ipady=4)

# ----- Kısayollar -----
_etiketle(yazilar_alan.govde, "Kısayollar").pack(fill="x", pady=(0, 16))
for _tus, _aciklama in (
    ("F11", "Tam ekran aç / kapat"),
    ("Esc", "Pano ve ayarlar arasında geçiş"),
):
    _satir = tk.Frame(yazilar_alan.govde, background=SURFACE)
    _satir.pack(fill="x", pady=(0, 10))
    tk.Label(
        _satir,
        text=f" {_tus} ",
        background=SURFACE_2,
        foreground=TEXT,
        font=yazi(62, "bold"),
        padx=8,
        pady=3,
    ).pack(side=tk.LEFT)
    tk.Label(
        _satir,
        text=_aciklama,
        background=SURFACE,
        foreground=TEXT_MUTED,
        font=yazi(62),
        anchor="w",
    ).pack(side=tk.LEFT, padx=(12, 0))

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

# ============================== Bileşenler ==============================

# ----- Saat -----
_etiketle(saat_alan.govde, "Saat").pack(fill="x", pady=(0, 10))

saat = kart_degeri(saat_alan.govde, "00:00:00", bolen=19)
saat.pack(fill="x")

tarih = kart_alt_degeri(saat_alan.govde, "1/1/2000", bolen=44)
tarih.pack(fill="x", pady=(6, 0))

# ----- Ders programı -----
_etiketle(derse_kalan_alan.govde, "Ders Programı").pack(fill="x", pady=(0, 10))

durum = kart_degeri(derse_kalan_alan.govde, "1.Ders", bolen=30)
durum.pack(fill="x")

kalan_sure = kart_alt_degeri(derse_kalan_alan.govde, "00:10:00", bolen=44)
kalan_sure.pack(fill="x", pady=(6, 0))

# ----- YKS sayacı -----
yks_ic = tk.Frame(yks_alan.govde, background=SURFACE)
yks_ic.pack(fill="x")

metre = ttk.Meter(
    yks_ic,
    bootstyle="success",
    metersize=130,
    padding=0,
    amountused=meter_used,
    amounttotal=meter_total,
    metertype="full",
    subtext="",
    interactive=False,
    textfont=yazi(34, "bold"),
    subtextfont=yazi(70, "bold"),
    meterthickness=8,
)
metre.pack(side=tk.LEFT)

try:  # ttkbootstrap sürümüne göre iç etiket adı değişebilir
    metre.text_center_label.configure(style="PanoSayac.TLabel")
except (AttributeError, tk.TclError):
    pass

yks_yazi = tk.Label(
    yks_ic,
    text="YKS'ye\nkalan gün",
    background=SURFACE,
    foreground=TEXT_MUTED,
    font=yazi(48),
    anchor="w",
    justify="left",
)
yks_yazi.pack(side=tk.LEFT, padx=(18, 0))

# ----- Özlü söz -----
sozlabel = tk.Label(
    bilgi_alan,
    text=sozler[0],
    background=INK,
    foreground=TEXT_FAINT,
    font=yazi(62),
    anchor="w",
    justify="left",
    wraplength=240,
)
sozlabel.pack(fill="x", padx=(CARD_PAD - 8, 0))

# ----- Başlık ve canlı rozeti -----
baslik = tk.Label(
    baslik_alan,
    text=settings["okul_adi"],
    background=INK,
    foreground=TEXT,
    font=yazi(21, "bold"),
    anchor="w",
)
baslik.pack(side=tk.LEFT)

canli_rozeti = Rozet(
    baslik_alan, "Canlı", renk=TEXT_MUTED, dolgu=SURFACE, kenar=LINE, nokta=ACCENT
)
canli_rozeti.pack(side=tk.RIGHT, anchor="center")

# ----- Duyuru -----
duyuru_ust = tk.Frame(duyuru_alan.govde, background=SURFACE)
duyuru_ust.pack(fill="x")

duyuru_rozeti = Rozet(duyuru_ust, aralikli("Duyuru"))
duyuru_rozeti.pack(anchor="center")

duyuru_title = tk.Label(
    duyuru_alan.govde,
    text="Kocaeli Fen Lisesi",
    background=SURFACE,
    foreground=TEXT,
    font=yazi(30, "bold"),
    anchor="center",
    justify="center",
)
duyuru_title.pack(fill="x", pady=(18, 22))

duyuru = tk.Canvas(
    duyuru_alan.govde, background=SURFACE, highlightthickness=0, borderwidth=0
)
duyuru.pack(expand=True, fill="both")

save_images()  # img_0.png (veya yer tutucu görsel) burada oluşturulur
img_item = duyuru.create_image(0, 0, anchor="center")
duyuru.bind("<Configure>", lambda e: duyuru_gorseli())

# ----- Hava durumu -----
_etiketle(havadurumu_alan.govde, "Hava Durumu").pack(fill="x", pady=(0, 10))

derecelabel = kart_degeri(havadurumu_alan.govde, "25°", bolen=22)
derecelabel.pack(fill="x")

durumlabel = kart_alt_degeri(havadurumu_alan.govde, "Güneşli", bolen=44)
durumlabel.pack(fill="x", pady=(6, 0))

# ----- Yemekler -----
_etiketle(yemek_alan.govde, "Yemekler").pack(fill="x", pady=(0, 14))

yemekliste = tk.Label(
    yemek_alan.govde,
    text=govde_metni(yemekyemek(settings["files"]["yemek_listesi"])),
    background=SURFACE,
    foreground=TEXT,
    font=yazi(46),
    anchor="nw",
    justify="left",
    wraplength=240,
)
yemekliste.pack(fill="both", expand=True)

# ----- Nöbetçi öğretmen -----
_etiketle(nobetci_alan.govde, "Nöbetçi Öğretmen").pack(fill="x", pady=(0, 14))

nobetciliste = tk.Label(
    nobetci_alan.govde,
    text=govde_metni(nobetci(settings["files"]["nobetci_listesi"])),
    background=SURFACE,
    foreground=TEXT,
    font=yazi(46),
    anchor="nw",
    justify="left",
    wraplength=240,
)
nobetciliste.pack(fill="both", expand=True)

# ----- Alt bant -----
credit = tk.Label(
    alt_ic,
    text="Yusuf Bayraktar && Yusuf Hasan Onkun",
    background=INK,
    foreground=TEXT_FAINT,
    font=yazi(76),
    anchor="e",
)
credit.pack(side=tk.RIGHT)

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
nobetciliste["text"] = govde_metni(nobetci(settings["files"]["nobetci_listesi"]))
yemekliste["text"] = govde_metni(yemekyemek(settings["files"]["yemek_listesi"]))


screen.mainloop()
