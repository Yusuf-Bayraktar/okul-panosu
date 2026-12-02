"""Tkinter/ttkbootstrap ekranları: pano ve ayarlar.

Bütün arayüz durumu `Pano` sınıfında tutulur. Veri okuma, zil hesabı ve ağ
işleri arayüzden bağımsız modüllerdedir (veri, zil, kaynaklar).
"""

import datetime
import os
import random
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font, messagebox

import ttkbootstrap as ttk
from PIL import Image, ImageOps, ImageTk

from pano import veri, zil
from pano.ayarlar import SAAT_DILIMI, Ayarlar, simdi
from pano.kaynaklar import DuyuruKaynagi, HavaDurumu, yer_tutucu_duyuru

ZAMAN_ARALIGI_MS = 1000  # saat ve zil
DEGISIM_ARALIGI_MS = 25000  # hava, duyuru, özlü söz, listeler


class VerticalScrolledFrame(tk.Frame):
    def __init__(self, parent, *args, arkaplan: str, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.canvas = tk.Canvas(
            self, borderwidth=0, highlightthickness=0, background=arkaplan
        )
        self.scrollbar = tk.Scrollbar(
            self, orient="vertical", command=self.canvas.yview, background=arkaplan
        )
        self.interior = tk.Frame(self.canvas, background=arkaplan)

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


class ZilAyarlari(tk.Frame):
    """Ayarlar ekranının sol tarafı: günlere göre zil saatlerini düzenleme."""

    def __init__(self, parent, pano: Pano):
        super().__init__(parent, background=pano.BG)
        self.pano = pano
        self.ayarlar = pano.ayarlar
        self.ziller: list = []
        self.hafta_gunu = 0
        self.ciz()

    @property
    def gun_adi(self) -> str:
        return self.ayarlar["days"][self.hafta_gunu]

    def _satir_ekle(self, etiket: str, saat: str):
        BG, FG = self.pano.BG, self.pano.FG
        F = tk.Frame(self.frame_zil.interior, background=BG)
        E1 = tk.Entry(F, background=FG)
        E1.insert(0, etiket)
        E2 = tk.Entry(F, background=FG)
        E2.insert(0, saat)

        def sil(a=(F, E1, E2)):
            self.ziller.remove(a)
            a[0].destroy()

        B = tk.Button(F, text="X", width=2, height=1, command=sil)
        self.ziller.append((F, E1, E2))

        E1.pack(side=tk.LEFT, anchor="center")
        E2.pack(side=tk.LEFT, anchor="center")
        B.pack(side=tk.LEFT, anchor="center")
        F.pack(pady=2)

    def ekle(self):
        if self.ziller:
            self._satir_ekle(self.ziller[-1][1].get() + "2", self.ziller[-1][2].get())
        else:
            self._satir_ekle("zil", "12:00")

    def kaydet(self):
        kayit = {widgets[1].get(): widgets[2].get() for widgets in self.ziller}
        self.ayarlar["ziller"][self.gun_adi] = kayit
        self.ayarlar.kaydet()
        messagebox.showinfo(
            "Ziller Kaydedildi", "Uygulanması için programı yeniden başlatınız."
        )

    def sol(self):
        if self.hafta_gunu > 0:
            self.hafta_gunu -= 1
            self.ciz()

    def sag(self):
        if self.hafta_gunu < len(self.ayarlar["days"]) - 1:
            self.hafta_gunu += 1
            self.ciz()

    def ciz(self):
        for widget in self.winfo_children():
            widget.destroy()
        BG = self.pano.BG

        labels = tk.Frame(self, width=self.winfo_width(), background=BG)
        labels.pack(pady=5)

        tk.Button(labels, text="<", width=2, height=1, command=self.sol).pack(
            side=tk.LEFT, padx=20
        )
        tk.Button(labels, text=">", width=2, height=1, command=self.sag).pack(
            side=tk.RIGHT, padx=20
        )
        tk.Label(
            labels, text=self.gun_adi, font=("Calibri", 20, "bold"), width=14
        ).pack(pady=10)

        self.frame_zil = VerticalScrolledFrame(self, arkaplan=BG, background=BG)
        self.frame_zil.pack(fill=tk.Y, expand=True)

        self.ziller = []
        for etiket, saat in self.ayarlar["ziller"].get(self.gun_adi, {}).items():
            self._satir_ekle(etiket, saat)

        buttons = tk.Frame(self, width=self.frame_zil.winfo_width(), background=BG)
        buttons.pack(pady=5)
        tk.Button(buttons, text="Yeni Zil Ekle", command=self.ekle).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=2
        )
        tk.Button(buttons, text="Kaydet", command=self.kaydet).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=2
        )


def _tarih(metin: str) -> datetime.datetime:
    return datetime.datetime.strptime(metin, TARIH_BICIMI).replace(tzinfo=SAAT_DILIMI)


class Pano:
    def __init__(self, ayarlar: Ayarlar):
        self.ayarlar = ayarlar
        self.sozler = ayarlar["sozler"] or [""]
        self.zil_listesi = zil.zil_listesi(ayarlar["ziller"], ayarlar["days"])
        self.hava = HavaDurumu()
        self.duyuru_kaynagi = DuyuruKaynagi(
            yerel_klasor=ayarlar.yol(ayarlar["files"].get("duyuru_klasor") or "duyurular"),
            resim_klasoru=ayarlar.dosya_yolu("resim_klasor"),
        )

        # Kart ölçüleri resize() içinde, ekran boyutuna göre belirlenir
        self.kart_olcusu: dict = {"genislik": None, "yukseklik": None, "en_buyuk": 9}
        self.son_gun: datetime.date | None = None  # nöbet listesinin okunduğu gün
        self.son_ogun: tuple | None = None  # yemek kartının gösterdiği (gün, öğün)
        self.duyuru_sira = -1  # degisim() her çağrıda bir artırır; ilk gösterilen 0
        self.duyuru_gorseli = None  # PhotoImage silinmesin diye referans tutulur

        self.ilk = _tarih(ayarlar["dates"]["okul_acilis"])
        self.yks = _tarih(ayarlar["dates"]["yks"])
        self.meter_total = max((self.yks - self.ilk).days, 1)

        self.screen = ttk.Window(
            themename=ayarlar["bg_theme"],
            title=ayarlar["title"],
            size=(800, 500),
            minsize=(800, 500),
        )
        self.screen.attributes("-fullscreen", True)

        renkler = self.screen.style.colors
        self.BG = renkler.bg  # type: ignore
        self.FG = renkler.fg  # type: ignore
        self.BORDER = renkler.border  # type: ignore

        self._ana_menu_kur()
        self._ayarlar_menu_kur()
        self.menuler = [self.ana_menu, self.ayarlar_menu]

        self.screen.bind("<Configure>", self.resize)
        self.screen.bind("<F11>", self.tam_ekran)
        self.screen.bind("<Escape>", self.menu_degistir)

    # ---------- Kurulum ----------

    def _alan(self, parent, width: int, height: int) -> tk.Frame:
        return tk.Frame(
            parent,
            width=width,
            height=height,
            highlightbackground=self.BORDER,
            highlightthickness=2,
            background=self.BG,
        )

    def _ana_menu_kur(self):
        self.ana_menu = tk.Frame(self.screen, background=self.BG)
        self.ana_menu.pack(expand=True, fill="both")
        a = self.ana_menu

        saat_alan = self._alan(a, 200, 150)
        derse_kalan_alan = self._alan(a, 200, 150)
        yks_alan = self._alan(a, 200, 150)
        bilgi_alan = self._alan(a, 200, 150)
        baslik_alan = self._alan(a, 400, 150)
        duyuru_alan = self._alan(a, 400, 450)
        havadurumu_alan = self._alan(a, 200, 150)
        yemek_alan = self._alan(a, 200, 225)
        nobetci_alan = self._alan(a, 200, 225)

        saat_alan.grid(row=0, column=0, sticky="nwes", rowspan=2)
        derse_kalan_alan.grid(row=2, column=0, sticky="nwes", rowspan=2)
        yks_alan.grid(row=4, column=0, sticky="nwes", rowspan=2)
        bilgi_alan.grid(row=6, column=0, sticky="nwes", rowspan=2)
        baslik_alan.grid(row=0, column=1, sticky="nwes", rowspan=2)
        duyuru_alan.grid(row=2, column=1, sticky="nwes", rowspan=6)
        havadurumu_alan.grid(row=0, column=2, sticky="nwes", rowspan=2)
        yemek_alan.grid(row=2, column=2, sticky="nwes", rowspan=3)
        nobetci_alan.grid(row=5, column=2, sticky="nwes", rowspan=3)

        self.metre = ttk.Meter(
            yks_alan,
            metersize=130,
            padding=10,
            amountused=min(max((self.yks - simdi()).days, 0), self.meter_total),
            amounttotal=self.meter_total,
            metertype="full",
            subtext="YKS'ye kalan gün",
            interactive=False,
            textfont=("Helvetica", 20, "bold"),
            subtextfont=("Helvetica", 10, "bold"),
            meterthickness=10,
        )
        self.metre.pack(expand=True)

        def etiket(parent, text: str) -> ttk.Label:
            label = ttk.Label(parent, text=text, anchor="center")
            label.pack(expand=True)
            return label

        self.baslik = etiket(baslik_alan, self.ayarlar["okul_adi"])
        self.saat = etiket(saat_alan, "00:00:00")
        self.tarih = etiket(saat_alan, "1/1/2000")
        self.durum = etiket(derse_kalan_alan, "1.Ders")
        self.kalan_sure = etiket(derse_kalan_alan, "00:10:00")
        self.derecelabel = etiket(havadurumu_alan, "—")
        self.durumlabel = etiket(havadurumu_alan, "")

        self.sozlabel = ttk.Label(
            bilgi_alan, text=self.sozler[0], anchor="center", wraplength=200
        )
        self.sozlabel.pack(expand=True)

        def kart(parent) -> tk.Label:
            label = tk.Label(
                parent, text="", justify="left", background=self.BG, foreground=self.FG
            )
            label.pack(fill=tk.BOTH, expand=True)
            return label

        self.yemekliste = kart(yemek_alan)
        self.nobetciliste = kart(nobetci_alan)

        self.duyuru_title = ttk.Label(
            duyuru_alan, text=self.ayarlar["okul_adi"], anchor="center"
        )
        self.duyuru_title.pack(fill="x", pady=(5, 0))
        self.duyuru = tk.Canvas(duyuru_alan, background=self.BG, highlightthickness=0)
        self.duyuru.pack(expand=True, fill="both", pady=(5, 5))
        self.img_item = self.duyuru.create_image(0, 0, anchor="center")
        # Duyuru alanının boyutu değişince görseli yeniden sığdır
        self.duyuru.bind("<Configure>", lambda e: self.duyuru_goster())

        self.credit = ttk.Label(
            duyuru_alan, text="Yusuf Bayraktar && Yusuf Hasan Onkun", anchor="center"
        )
        self.credit.pack(fill="x")

    def _ayarlar_menu_kur(self):
        self.ayarlar_menu = tk.Frame(self.screen, background=self.BG)
        self.ayarlar_menu.pack(expand=True, fill="both")

        ziller_alan = self._alan(self.ayarlar_menu, 300, 600)
        self.genel_ayar_alan = self._alan(self.ayarlar_menu, 500, 300)
        yazilar_alan = self._alan(self.ayarlar_menu, 500, 300)
        ziller_alan.grid(row=0, column=0, sticky="nwes", rowspan=2)
        self.genel_ayar_alan.grid(row=0, column=1, sticky="nwes")
        yazilar_alan.grid(row=1, column=1, sticky="nwes")

        ZilAyarlari(ziller_alan, self).pack(fill="both", expand=True)

        def satir(row: int) -> tk.Frame:
            frame = tk.Frame(
                self.genel_ayar_alan,
                highlightbackground=self.BORDER,
                highlightthickness=0,
                background=self.BG,
            )
            frame.grid(row=row, column=1, sticky="nwes")
            return frame

        yemek_liste_frame = satir(1)
        nobet_liste_frame = satir(2)
        okul_adi_frame = satir(3)
        okul_tarih_frame = satir(4)
        okul_tarih2_frame = satir(5)
        save_button_frame = satir(7)

        ttk.Label(okul_tarih2_frame, text="YKS Sınav Tarihi:").pack(
            side=tk.LEFT, padx=5, anchor="center"
        )
        self.yks_son_de = _tarih_kutusu(okul_tarih2_frame, self.ayarlar["dates"]["yks"])
        self.yks_son_de.pack(side=tk.RIGHT, padx=5, fill="x", expand=True, anchor="center")

        ttk.Label(okul_tarih_frame, text="Okul Açılış Tarihi:").pack(
            side=tk.LEFT, padx=5, anchor="center"
        )
        self.yks_ilk_de = _tarih_kutusu(okul_tarih_frame, self.ayarlar["dates"]["okul_acilis"])
        self.yks_ilk_de.pack(side=tk.RIGHT, padx=5, fill="x", expand=True, anchor="center")

        self.okul_adi_var = tk.StringVar(value=self.ayarlar["okul_adi"])
        self.nobetci_liste_var = tk.StringVar(value=self.ayarlar["files"]["nobetci_listesi"])
        self.yemek_liste_var = tk.StringVar(value=self.ayarlar["files"]["yemek_listesi"])

        ttk.Label(okul_adi_frame, text="Okul Adı:").pack(
            side=tk.LEFT, padx=5, anchor="center"
        )
        ttk.Entry(okul_adi_frame, textvariable=self.okul_adi_var).pack(
            side=tk.RIGHT, padx=5, fill="x", expand=True, anchor="center"
        )

        for frame, var in (
            (yemek_liste_frame, self.yemek_liste_var),
            (nobet_liste_frame, self.nobetci_liste_var),
        ):
            ttk.Button(
                frame,
                text="Dosya Seç",
                command=lambda v=var: self.dosya_sec(text_var=v),
            ).pack(side=tk.RIGHT, padx=5, anchor="center")
            ttk.Entry(frame, textvariable=var).pack(
                side=tk.LEFT, padx=5, fill="x", expand=True, anchor="center"
            )

        ttk.Button(
            save_button_frame, text="Kaydet", bootstyle="success", command=self.ayarlari_kaydet
        ).pack(anchor="center")

    # ---------- Ayarlar ve dosyalar ----------

    def dosya_sec(self, title: str = "Select a File", text_var: tk.StringVar | None = None):
        yol = filedialog.askopenfilename(
            initialdir=self.ayarlar.kok,
            title=title,
            filetypes=(("Excel File", "*.xlsx"), ("All Files", "*.*")),
        )
        yol = self.ayarlar.goreli(yol) if yol else yol
        if text_var is not None and yol:
            text_var.set(yol)
        return yol

    def ayarlari_kaydet(self):
        a = self.ayarlar
        a["okul_adi"] = self.okul_adi_var.get()
        a["files"]["nobetci_listesi"] = a.goreli(self.nobetci_liste_var.get().strip())
        a["files"]["yemek_listesi"] = a.goreli(self.yemek_liste_var.get().strip())
        a["dates"]["okul_acilis"] = _dateentry_oku(self.yks_ilk_de)
        a["dates"]["yks"] = _dateentry_oku(self.yks_son_de)
        a.kaydet()
        messagebox.showinfo(
            "Ayarlar Kaydedildi", "Uygulanması için programı yeniden başlatınız."
        )

    def _liste_metni(self, anahtar: str, var: tk.StringVar, baslik: str, okuyucu) -> str:
        """Listeyi okur; dosya yoksa kullanıcıdan seçmesini ister."""
        yol = self.ayarlar["files"][anahtar]
        bos = "Yemek listesi seçilmedi." if anahtar == "yemek_listesi" else "Nöbetçi listesi seçilmedi."
        if not yol:
            return bos
        if not os.path.isfile(self.ayarlar.yol(yol)):
            yol = self.dosya_sec(baslik, var)
            if not yol or not os.path.isfile(self.ayarlar.yol(yol)):
                return bos
        return okuyucu(self.ayarlar.yol(yol))

    def yemek_metni(self) -> str:
        return self._liste_metni(
            "yemek_listesi",
            self.yemek_liste_var,
            "Yemek Dosyası Bulunamadı",
            lambda yol: veri.yemek_metni(yol, simdi()),
        )

    def nobet_metni(self) -> str:
        return self._liste_metni(
            "nobetci_listesi",
            self.nobetci_liste_var,
            "Nöbetçi Dosyası Bulunamadı",
            lambda yol: veri.nobet_metni(yol, simdi().date()),
        )

    # ---------- Ekran ----------

    def menu_degistir(self, menu=None):
        if isinstance(menu, tk.Event):
            menu = None
        if isinstance(menu, (tk.Frame, ttk.Frame)):
            for m in self.menuler:
                m.pack_forget()
            menu.pack(expand=True, fill="both")
            return
        for i, m in enumerate(self.menuler):
            if m.winfo_manager():
                m.pack_forget()
                self.menuler[(i + 1) % len(self.menuler)].pack(expand=True, fill="both")
                break

    def tam_ekran(self, _e=None):
        self.screen.attributes("-fullscreen", not self.screen.attributes("-fullscreen"))

    def karta_sigdir(self, label: tk.Label):
        """Yazı boyutunu, metin kartın yüksekliğine sığana kadar küçültür.

        Metin uzadığında satır kartı aşıp tüm ızgarayı büyütmesin diye
        kullanılır. Kart ölçüsü henüz bilinmiyorsa bir şey yapmaz.
        """
        olcu = self.kart_olcusu
        if olcu["yukseklik"] is None:
            return
        label["wraplength"] = olcu["genislik"]
        aile = font.nametofont("TkDefaultFont").actual("family")
        boyut = olcu["en_buyuk"]
        while True:
            label["font"] = (aile, boyut, "bold")
            if boyut <= 9 or label.winfo_reqheight() <= olcu["yukseklik"]:
                break
            boyut -= 1

    def resize(self, e: tk.Event):
        if not isinstance(e.widget, ttk.Window):
            return
        for row in range(8):
            self.ana_menu.rowconfigure(row, minsize=e.height / 8)
            self.ayarlar_menu.rowconfigure(row, minsize=e.height / 2)
            self.genel_ayar_alan.rowconfigure(row, minsize=50)

        self.ana_menu.columnconfigure(0, minsize=e.width * 0.25)
        self.ana_menu.columnconfigure(1, minsize=e.width * 0.50)
        self.ana_menu.columnconfigure(2, minsize=e.width * 0.25)
        self.ayarlar_menu.columnconfigure(0, minsize=e.width * 0.35)
        self.ayarlar_menu.columnconfigure(1, minsize=e.width * 0.65)
        self.genel_ayar_alan.columnconfigure(0, minsize=e.width * 0.10)
        self.genel_ayar_alan.columnconfigure(1, minsize=e.width * 0.45)
        self.genel_ayar_alan.columnconfigure(2, minsize=e.width * 0.10)

        meter_size = max(min(e.width, e.height), 50)
        self.metre.configure(
            metersize=max(int(meter_size * (1 / 4) - 20), 50),
            textfont=("Helvetica", max(int(meter_size * (1 / 35)), 8), "bold"),
            subtextfont=("Helvetica", max(int(meter_size * (1 / 65)), 7), "bold"),
            meterthickness=max(int(meter_size * (1 / 65)), 3),
        )

        kisa = min(e.width, e.height)

        def yazi(bolen: int, en_az: int) -> font.Font:
            return font.Font(size=max(kisa // bolen, en_az), weight="bold")

        for label in (self.saat, self.tarih, self.durum, self.kalan_sure):
            label["font"] = yazi(25, 8)
        self.sozlabel["font"] = yazi(50, 8)
        self.baslik["font"] = yazi(20, 10)
        self.duyuru_title["font"] = yazi(50, 8)
        self.credit["font"] = yazi(65, 8)
        self.derecelabel["font"] = yazi(20, 10)
        self.durumlabel["font"] = yazi(30, 9)

        # Yemek ve nöbetçi kartları 8 satırın 3'ünü, genişliğin 1/4'ünü kaplar
        self.kart_olcusu["genislik"] = max(e.width // 4 - 20, 50)
        self.kart_olcusu["yukseklik"] = max(e.height * 3 // 8 - 20, 50)
        self.kart_olcusu["en_buyuk"] = max(kisa // 30, 9)
        self.karta_sigdir(self.yemekliste)
        self.karta_sigdir(self.nobetciliste)

        self.sozlabel["wraplength"] = max(e.width // 4 - 10, 50)
        self.duyuru_goster()

    def duyuru_goster(self):
        """Sıradaki duyurunun başlığını ve görselini, oranını bozmadan alana sığdırır."""
        duyurular = self.duyuru_kaynagi.duyurular
        if not duyurular:
            return
        baslik, yol = duyurular[max(self.duyuru_sira, 0) % len(duyurular)]

        kutu = (
            max(self.screen.winfo_width() // 2, 1),
            max(self.screen.winfo_height() // 8 * 5, 1),
        )
        if self.duyuru.winfo_width() > 1 and self.duyuru.winfo_height() > 1:
            kutu = (self.duyuru.winfo_width(), self.duyuru.winfo_height())

        try:
            with Image.open(yol) as resim:
                gorsel = ImageOps.contain(resim.convert("RGB"), kutu)
        except OSError:
            baslik, yol = yer_tutucu_duyuru(self.duyuru_kaynagi.resim_klasoru)
            with Image.open(yol) as resim:
                gorsel = ImageOps.contain(resim.convert("RGB"), kutu)

        self.duyuru_title["text"] = baslik
        self.duyuru_gorseli = ImageTk.PhotoImage(gorsel)
        self.duyuru.itemconfigure(self.img_item, image=self.duyuru_gorseli)
        self.duyuru.coords(self.img_item, kutu[0] // 2, kutu[1] // 2)

    # ---------- Döngüler ----------

    def zaman(self):
        an = simdi()
        self.metre.configure(
            amountused=min(max((self.yks - an).days, 0), self.meter_total),
            amounttotal=self.meter_total,
        )
        self.saat.configure(text=an.strftime("%H:%M:%S"))
        self.tarih.configure(text=an.strftime("%d/%m/%Y"))
        durum, kalan = zil.zil_durumu(self.zil_listesi, an)
        self.durum["text"] = durum
        self.kalan_sure["text"] = kalan
        self.screen.after(ZAMAN_ARALIGI_MS, self.zaman)

    def degisim(self):
        self.derecelabel["text"], self.durumlabel["text"] = self.hava.al(simdi())

        # Pano gün boyunca açık kalabildiği için listeleri gün ve öğün değiştikçe yeniden oku
        an = simdi()
        ogun_anahtari = (an.date(), veri.simdiki_ogun(an.time())[0])
        if ogun_anahtari != self.son_ogun:
            self.son_ogun = ogun_anahtari
            self.yemekliste["text"] = self.yemek_metni()
            self.karta_sigdir(self.yemekliste)
        if an.date() != self.son_gun:
            self.son_gun = an.date()
            self.nobetciliste["text"] = self.nobet_metni()
            self.karta_sigdir(self.nobetciliste)

        self.sozlabel["text"] = random.choice(self.sozler)

        self.duyuru_sira += 1
        self.duyuru_kaynagi.yenile(an)
        self.duyuru_goster()

        self.screen.after(DEGISIM_ARALIGI_MS, self.degisim)

    def baslat(self):
        # Açılışta site beklenir ki ilk ekran boş kalmasın; sonra 30 dakikada bir arka planda
        self.duyuru_kaynagi.yenile(simdi(), bekle=True)
        self.menu_degistir(self.ana_menu)
        self.zaman()
        self.degisim()
        self.screen.mainloop()


TARIH_BICIMI = "%d.%m.%Y"


def _tarih_kutusu(parent, deger: str) -> ttk.DateEntry:
    """settings'teki "GG.AA.YYYY" tarihini gösteren tarih kutusu.

    Biçim açıkça verilmezse kutu sistemin yerel biçimini (%x) bekler, bizim
    tarihimizi okuyamaz ve kaydederken bugünün tarihine döner.
    """
    try:
        baslangic = _tarih(deger).date()
    except TypeError, ValueError:
        baslangic = simdi().date()
    return ttk.DateEntry(parent, date_format=TARIH_BICIMI, start_date=baslangic)


def _dateentry_oku(entry: ttk.DateEntry) -> str:
    tarih = entry.get_date()
    return tarih.strftime(TARIH_BICIMI) if tarih else simdi().strftime(TARIH_BICIMI)


def calistir(kok: str | Path | None = None):
    """Panoyu açar. kok: settings.json, veri/, duyurular/ klasörlerinin bulunduğu klasör."""
    Pano(Ayarlar(kok or Path.cwd())).baslat()
