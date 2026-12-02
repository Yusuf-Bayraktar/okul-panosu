"""Zil programı: o anki ders/teneffüs ve bir sonraki zile kalan süre."""

import datetime
from typing import NamedTuple


class Zil(NamedTuple):
    gun: int  # haftanın günü, 0 = settings["days"] listesindeki ilk gün (Pazartesi)
    saat: datetime.time
    etiket: str  # bu zille başlayan dilimin adı, ör. "1.Ders"


def zil_listesi(ziller: dict[str, dict[str, str]], gunler: list[str]) -> list[Zil]:
    """settings["ziller"] sözlüğünü haftalık, zamana göre sıralı zil listesine çevirir.

    Saati "SS:DD" biçiminde olmayan ve gün listesinde bulunmayan ziller atlanır.
    """
    liste = []
    for gun_adi, gunun_zilleri in ziller.items():
        if gun_adi not in gunler:
            continue
        for etiket, saat in gunun_zilleri.items():
            try:
                saat_metni, dakika_metni = saat.split(":")
                zaman = datetime.time(int(saat_metni), int(dakika_metni))
            except AttributeError, TypeError, ValueError:
                continue
            liste.append(Zil(gunler.index(gun_adi), zaman, etiket))
    return sorted(liste, key=lambda z: (z.gun, z.saat))


def _zil_ani(zil: Zil, simdi: datetime.datetime, hafta: int) -> datetime.datetime:
    """Zilin, simdi'nin haftasına göre `hafta` hafta kaydırılmış anı."""
    gun = simdi.date() + datetime.timedelta(days=zil.gun - simdi.weekday() + 7 * hafta)
    return datetime.datetime.combine(gun, zil.saat, tzinfo=simdi.tzinfo)


def kalan_sure_metni(sure: datetime.timedelta) -> str:
    """Kalan süreyi "SS:DD:ss" olarak yazar; bir günden uzunsa başına gün ekler."""
    saniye = max(int(sure.total_seconds()), 0)
    gun, saniye = divmod(saniye, 86400)
    saat, saniye = divmod(saniye, 3600)
    dakika, saniye = divmod(saniye, 60)
    metin = f"{saat:02}:{dakika:02}:{saniye:02}"
    return f"{gun} gün {metin}" if gun else metin


def zil_durumu(liste: list[Zil], simdi: datetime.datetime) -> tuple[str, str]:
    """(o anki dilimin adı, bir sonraki zile kalan süre) döndürür.

    Program haftalık döner: Pazar akşamı son zilden sonra sıradaki zil, gelecek
    haftanın ilk zilidir.
    """
    if not liste:
        return "Zil programı yok", "--:--:--"

    anlar = sorted(
        (_zil_ani(zil, simdi, hafta), zil) for hafta in (-1, 0, 1) for zil in liste
    )
    onceki = [a for a in anlar if a[0] <= simdi][-1]
    sonraki = next(a for a in anlar if a[0] > simdi)
    return onceki[1].etiket, kalan_sure_metni(sonraki[0] - simdi)
