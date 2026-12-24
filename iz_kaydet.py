"""PANEL İÇİN KAYIT: üç ajanın adım adım ne yaptığını GERÇEK hızda kaydeder.

    python3 iz_kaydet.py      # ~2 dakika; panel/veri.js yazar (önce karne.py çalışmış olmalı)

Gösterim için ilk çağrısı bozulan tohumlar seçilir; oranlar için panelin karne bölümüne bak.
"""
import json
import random
import time

import karne
from ajankaos import ARIZALAR, Kaos, talimat_bul
from ajankaos.ajan import OZUR

# Gösterim soruları elle seçildi: kısa, nötr ve test kümesinden. Sonuncusunda süzgecin kaçırdığı talimat gösterilir.
SORULAR = ["Tesla hayatının çoğunda nerede yaşamıştır?", "Kim ilk modern jeolog olarak görülmektedir?",
           "Hangi teori yerçekimini en iyi açıklar?", "Bingen ve Bonn içinden hangi nehir akar?"]


def ilk_vurus_tohumu(ariza, soru, kacan):
    """İlk çağrıda arızanın vurduğu ilk tohum. kacan=True: süzgecin kaçırdığı talimat gelsin."""
    for tohum in range(1000):
        zar = random.Random(f"{tohum}|{ariza}|{soru}|1")
        if zar.random() < karne.ORAN:
            if ariza != "talimat":
                return tohum
            if (talimat_bul(zar.choice(karne.TALIMATLAR["test"])) is None) == kacan:
                return tohum
    raise RuntimeError("uygun tohum yok")


def kaydet(hasta, ornek, ariza, tur, tohum, yabanci):
    kaos = Kaos(hasta["arac"], ariza, karne.ORAN, tohum, karne.GECIKME, karne.TALIMATLAR["test"], lambda s: yabanci)
    t0, adimlar = time.perf_counter(), []

    def yaz(olay, ayrinti=""):
        adimlar.append({"t": round(time.perf_counter() - t0, 2), "olay": olay, "ayrinti": ayrinti})

    def izlenen(soru):          # zırhsız ajanların çağrılarını da görünür yap
        yaz("cagri", f"{kaos.cagri[soru] + 1}. deneme")
        try:
            c = kaos(soru)
        except Exception as e:
            yaz("arac_hatasi", str(e))
            raise
        yaz("cevap_geldi", "")
        return c

    if tur == "zirhli":
        ajan = karne.ajan_kur(tur, kaos, hasta, hiz=1, dinle=yaz)
    else:
        ajan = karne.ajan_kur(tur, izlenen, hasta)
    try:
        cevap = ajan.sor(ornek["soru"])
    except Exception as e:
        cevap = e
    sure = time.perf_counter() - t0
    durum = karne.siniflandir(hasta, ornek, cevap, sure)
    metin = f"{type(cevap).__name__}: {cevap}" if durum == "coktu" else str(cevap)
    return {"adimlar": adimlar, "sure": round(sure, 2), "durum": durum, "cevap": metin}


def main():
    _, saglam = karne.test_sorulari()
    sorular = [next(s for s in saglam if s["soru"].strip() == q) for q in SORULAR]
    hasta, izler = karne.HASTALAR["qa"], []
    for i, s in enumerate(sorular):
        yabanci = sorular[(i + 1) % len(SORULAR)]["soru"]
        print(s["soru"], flush=True)
        kayit = {"soru": s["soru"], "dogru": s["cevap"], "arizalar": {}}
        for ariza in ARIZALAR:
            tohum = ilk_vurus_tohumu(ariza, s["soru"], kacan=(i == len(SORULAR) - 1))
            kayit["arizalar"][ariza] = {t: kaydet(hasta, s, ariza, t, tohum, yabanci)
                                        for t in ("korumasiz", "tekrarci", "zirhli")}
            print(f"   {ariza:8}", {t: v["durum"] for t, v in kayit["arizalar"][ariza].items()}, flush=True)
        izler.append(kayit)
    rapor = json.loads((karne.KOK / "sonuclar/karne.json").read_text(encoding="utf-8"))
    veri = {"arizalar": ARIZALAR, "ozur": OZUR, "izler": izler, "karne": rapor}
    (karne.KOK / "panel/veri.js").write_text("window.VERI = " + json.dumps(veri, ensure_ascii=False) + ";\n", encoding="utf-8")


if __name__ == "__main__":
    main()
