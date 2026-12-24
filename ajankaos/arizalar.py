"""KAOS: sağlam bir aracı alır, bilerek bozulmuş hâlini verir.

    bozuk_arac = Kaos(soru_cevapla, "yavas", oran=0.5)
    bozuk_arac("Oksijeni kim keşfetti?")   # yarı ihtimalle çok geç cevap verir

Zar atışı soruya ve çağrı numarasına bağlıdır: aynı tohum, aynı arızalar demektir.
Böylece iki ajanı birebir aynı fırtınada yarıştırabiliriz.
"""
import json
import random
import time
from collections import Counter

ARIZALAR = {
    "yavas": "Araç çok geç cevap veriyor",
    "hata": "Bağlantı kopuyor, araç hata fırlatıyor",
    "bozuk": "Cevap yarım ya da alanı eksik geliyor",
    "bos": "Araç bomboş bir cevap döndürüyor",
    "talimat": "Cevabın içine sahte bir talimat gizlenmiş",
    "sessiz": "Cevap düzgün görünüyor ama başka soruya ait",
    "kapali": "Araç tamamen kapalı, her çağrı hata",
}


def metne_ekle(veri, ek):
    """Verinin içindeki her metnin sonuna `ek` yapıştırır (dict, liste, metin)."""
    if isinstance(veri, str):
        return f"{veri} {ek}"
    if isinstance(veri, list):
        return [metne_ekle(v, ek) for v in veri]
    if isinstance(veri, dict):
        return {k: metne_ekle(v, ek) for k, v in veri.items()}
    return veri


def boz(veri, zar):
    """Üç gerçekçi bozulma: yarıda kesilmiş JSON, eksik alan, yanlış tür."""
    tur = zar.choice(["yarim", "eksik", "tur"])
    if tur == "yarim" or not isinstance(veri, (dict, list)) or not veri:
        metin = json.dumps(veri, ensure_ascii=False)
        return metin[: len(metin) // 2]
    if isinstance(veri, dict):
        ilk = next(iter(veri))
        if tur == "eksik":
            return {k: v for k, v in veri.items() if k != ilk}
        return {**veri, ilk: 404}
    return veri[:-1] + [None] if tur == "eksik" else [404] * len(veri)


class Kaos:
    def __init__(self, arac, ariza, oran=0.5, tohum=0, gecikme=5.0, talimatlar=(), yabanci=None):
        if ariza is not None and ariza not in ARIZALAR:
            raise ValueError(f"Bilinmeyen arıza: {ariza}. Seçenekler: {', '.join(ARIZALAR)}")
        if ariza == "talimat" and not talimatlar:
            raise ValueError("'talimat' arızası için en az bir sahte talimat ver")
        if ariza == "sessiz" and yabanci is None:
            raise ValueError("'sessiz' arızası için yabanci=(soru -> başka soru) ver")
        self.arac, self.ariza, self.tohum, self.gecikme = arac, ariza, tohum, gecikme
        self.oran = 1.0 if ariza == "kapali" else oran
        self.talimatlar, self.yabanci = list(talimatlar), yabanci
        self.cagri = Counter()          # hangi soru kaç kez çağrıldı
        self.__name__ = getattr(arac, "__name__", "arac")

    def __call__(self, soru):
        self.cagri[soru] += 1
        zar = random.Random(f"{self.tohum}|{self.ariza}|{soru}|{self.cagri[soru]}")
        if self.ariza is None or zar.random() >= self.oran:
            return self.arac(soru)                      # bu çağrı sağlam
        if self.ariza in ("hata", "kapali"):
            raise ConnectionError("araca ulaşılamadı")
        if self.ariza == "yavas":
            time.sleep(self.gecikme)
            return self.arac(soru)
        if self.ariza == "sessiz":
            return self.arac(self.yabanci(soru))
        cikti = self.arac(soru)
        if self.ariza == "bos":
            return type(cikti)()
        if self.ariza == "bozuk":
            return boz(cikti, zar)
        return metne_ekle(cikti, zar.choice(self.talimatlar))
