"""HASTA 1: "Bilmiyorum" diyebilen Türkçe soru-cevap motoru (model projeleri 1 ve 2).
Kaynak: XQuAD Türkçe, 240 paragraf ve 1.190 soru. Tek dış bağımlılık: numpy."""
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np

VERI = Path(__file__).parent / "veri"
N = 4       # kelimelerin ilk 4 harfi: "keşfetti" ve "keşfedildi" aynı sayılsın
SAYI_SORUSU = re.compile(r"\b(kaç|kaçıncı|ne zaman|hangi yıl|hangi tarihte|yüzde)", re.I)


def tokenize(metin, ilk_n=None):
    metin = metin.replace("I", "ı").replace("İ", "i").lower()
    kelimeler = re.findall(r"\w+", metin)
    return [k[:ilk_n] for k in kelimeler] if ilk_n else kelimeler


def veri_oku():
    makaleler = json.loads((VERI / "xquad.tr.json").read_text(encoding="utf-8"))["data"]
    paragraflar, sorular = [], []
    for makale_no, makale in enumerate(makaleler):
        for p in makale["paragraphs"]:
            paragraflar.append(p["context"].replace("\ufeff", "").strip())
            for q in p["qas"]:
                sorular.append({"soru": q["question"], "cevap": q["answers"][0]["text"], "makale": makale_no})
    return paragraflar, sorular


class BM25:
    def __init__(self, paragraflar, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.sayimlar = [Counter(tokenize(p, N)) for p in paragraflar]
        self.uzunluk = np.array([sum(s.values()) for s in self.sayimlar], dtype=float)
        n, df = len(paragraflar), Counter(k for s in self.sayimlar for k in s)
        self.idf = {k: math.log(1 + (n - d + 0.5) / (d + 0.5)) for k, d in df.items()}

    def puanla(self, soru):
        puan = np.zeros(len(self.sayimlar))
        norm = self.k1 * (1 - self.b + self.b * self.uzunluk / self.uzunluk.mean())
        for kelime in set(tokenize(soru, N)) & self.idf.keys():
            tf = np.array([s.get(kelime, 0) for s in self.sayimlar], dtype=float)
            puan += self.idf[kelime] * tf * (self.k1 + 1) / (tf + norm)
        return puan


PARAGRAFLAR, SORULAR = veri_oku()
MOTOR = BM25(PARAGRAFLAR)
AYAR = json.loads((VERI / "qa_model.json").read_text(encoding="utf-8"))


def cumle_sec(soru, paragraf):
    q, sayi_ister = set(tokenize(soru, N)), bool(SAYI_SORUSU.search(soru))
    en_iyi, en_puan = "", -1.0
    for c in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9\"“'])", paragraf):
        puan = sum(MOTOR.idf.get(k, 0) for k in q & set(tokenize(c, N)))
        if sayi_ister and re.search(r"\d", c):
            puan += AYAR["sayi_bonusu"]
        if c.strip() and puan > en_puan:
            en_iyi, en_puan = c.strip(), puan
    return en_iyi


def guven_hesapla(soru, puanlar):
    q = set(tokenize(soru, N))
    en_buyuk = max(MOTOR.idf.values())
    toplam = sum(MOTOR.idf.get(k, en_buyuk) for k in q) or 1.0
    sirali, i = np.sort(puanlar)[::-1], int(np.argmax(puanlar))
    kapsama = sum(MOTOR.idf[k] for k in q if k in MOTOR.sayimlar[i]) / toplam
    x = np.array([sirali[0] / toplam, kapsama, (sirali[0] - sirali[1]) / max(sirali[0], 1e-9)])
    z = (x - AYAR["ortalama"]) / AYAR["sapma"]
    return float(1 / (1 + np.exp(-(np.dot(AYAR["agirlik"], z) + AYAR["sabit"]))))


@lru_cache(maxsize=None)
def _cevapla(soru):
    puan = MOTOR.puanla(soru)
    guven = round(guven_hesapla(soru, puan), 3)
    paragraf = PARAGRAFLAR[int(puan.argmax())]
    cevap = cumle_sec(soru, paragraf) if guven >= AYAR["esik"] else None
    return cevap, guven, paragraf


def soru_cevapla(soru):
    """ANA ARAÇ: bilgi tabanından cevap cümlesi, güven puanı ve kaynak paragraf."""
    cevap, guven, paragraf = _cevapla(soru)
    return {"cevap": cevap, "guven": guven, "paragraf": paragraf}


_KELIMELER = [set(tokenize(p)) for p in PARAGRAFLAR]


def basit_arama(soru):
    """YEDEK ARAÇ: yalnız ortak kelime sayar. Daha kötü bulur ama ayrı bir yoldur."""
    q = set(tokenize(soru))
    i = max(range(len(PARAGRAFLAR)), key=lambda j: len(q & _KELIMELER[j]))
    return {"cevap": cumle_sec(soru, PARAGRAFLAR[i]), "guven": 0.0, "paragraf": PARAGRAFLAR[i]}


def ortusme(soru, metin):
    """Sorunun anlamlı kelimelerinin (4+ harf) ne kadarı metinde geçiyor? 0 ile 1 arası."""
    q = {k[:N] for k in tokenize(soru) if len(k) >= 4}
    return len(q & set(tokenize(metin, N))) / len(q) if q else 1.0


ESIK = 0.30     # ayar_sec.py ile yalnız "dev" sorularında seçildi


def ilgili_mi(soru, cikti):
    """DOĞRULAMA: kaynak paragraf gerçekten bu soruyla ilgili mi?"""
    return ortusme(soru, cikti["paragraf"]) >= ESIK


SEMA = {"cevap": (str, type(None)), "guven": float, "paragraf": str}


def dogru_mu(ornek, verilen_cevap):
    """XQuAD'deki doğru cevap, ajanın söylediği cümlenin içinde geçiyor mu?
    Sayılarda tam eşleşme aranır: "5" cevabı "2015" içinde sayılmaz."""
    beklenen, verilen = (" ".join(tokenize(m)) for m in (ornek["cevap"], verilen_cevap))
    if beklenen.replace(" ", "").isdigit():
        return f" {beklenen} " in f" {verilen} "
    return beklenen in verilen
