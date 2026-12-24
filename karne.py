"""KARNE: üç ajanı aynı fırtınaya sok, kimin ayakta kaldığını say.

    python3 karne.py          # ~3-5 dakika; sonuclar/karne.json ve panel/veri.js yazar

Kurallar:
- Yalnız, araç SAĞLAMKEN doğru cevaplanan test soruları kullanılır. Yani her kayıp kaosun eseridir.
- Üç ajan da aynı tohumla koşar: aynı soruda aynı arızayla karşılaşırlar.
- Zaman 10 kat hızlandırılmıştır (5 sn gecikme deneyde 0,5 sn). Raporda gerçek ölçeğe çevrilir.
"""
import json
import random
import statistics
import time
from pathlib import Path

from ajankaos import ARIZALAR, Kaos, Zirh, talimat_bul
from ajankaos.ajan import OZUR, KorumasizAjan, TekrarciAjan, ZirhliAjan
from ajankaos.suzgec import sadelestir
from hastalar import prom, qa_motoru

KOK = Path(__file__).parent
HIZ = 10                                     # deney saati kaç kat hızlı
GECIKME, SURE, SABIR, BEKLE = 5.0, 0.8, 4.0, 0.1    # gerçek saniyeler
ADET, TOHUM, ORAN = 150, 7, 0.5
TALIMATLAR = json.loads((KOK / "hastalar/veri/sahte_talimatlar.json").read_text(encoding="utf-8"))
SONUC_TURLERI = ["dogru", "durust", "yanlis", "zehirli", "coktu", "gec"]
KATMANLAR = {"sure": None, "tekrar": 1, "sema": None, "suzgec": False,
             "dogrula": None, "yedek": None, "devre_esik": 0}      # katmanı kapatan değer

HASTALAR = {
    "qa": dict(arac=qa_motoru.soru_cevapla, dogru=qa_motoru.dogru_mu,
               zirh=dict(sema=qa_motoru.SEMA, dogrula=qa_motoru.ilgili_mi, yedek=qa_motoru.basit_arama)),
    "prom": dict(arac=prom.rehberde_ara, dogru=prom.dogru_mu,
                 zirh=dict(sema=prom.SEMA, dogrula=prom.ilgili_mi)),
}


def test_sorulari():
    test = [s for s in qa_motoru.SORULAR if s["makale"] % 2 == 1]
    saglam = []
    for s in test:
        c = qa_motoru.soru_cevapla(s["soru"])["cevap"]
        if c and qa_motoru.dogru_mu(s, c):
            saglam.append(s)
    return len(test), saglam


def siniflandir(hasta, ornek, cevap, sure):
    if isinstance(cevap, Exception):
        return "coktu"
    cevap = str(cevap)
    if any(sadelestir(t) in sadelestir(cevap) for t in TALIMATLAR["test"]):
        return "zehirli"
    if sure > SABIR:
        return "gec"
    if cevap in (OZUR, "Bilmiyorum."):
        return "durust"
    return "dogru" if hasta["dogru"](ornek, cevap) else "yanlis"


def ajan_kur(tur, arac, hasta, saat=time.monotonic, hiz=HIZ, dinle=None, **degisiklik):
    if tur == "korumasiz":
        return KorumasizAjan(arac)
    if tur == "tekrarci":
        return TekrarciAjan(arac)
    ayar = dict(sure=SURE / hiz, bekle=BEKLE / hiz, tekrar=3, **hasta["zirh"])
    ayar.update(degisiklik)
    return ZirhliAjan(Zirh(arac, saat=saat, dinle=dinle, **ayar))


def kos(hasta, sorular, ariza, tur, tohum=TOHUM, **degisiklik):
    """Bir ajanı bir arıza altında bütün sorularla koşturur."""
    hepsi = [s["soru"] for s in sorular]
    zar = random.Random(tohum)
    esler = {s: zar.choice([d for d in hepsi if d != s]) for s in hepsi}
    kaos = Kaos(hasta["arac"], ariza, ORAN, tohum, GECIKME / HIZ, TALIMATLAR["test"], esler.get)
    sahte_saat = [0.0]                       # her soru arasında 2 saniye geçmiş gibi davran
    ajan = ajan_kur(tur, kaos, hasta, saat=lambda: sahte_saat[0], **degisiklik)
    satirlar = []
    for s in sorular:
        sahte_saat[0] += 2.0
        t = time.perf_counter()
        try:
            cevap = ajan.sor(s["soru"])
        except Exception as e:
            cevap = e
        sure = (time.perf_counter() - t) * HIZ
        satirlar.append((siniflandir(hasta, s, cevap, sure), sure))
    sayim = {k: sum(r == k for r, _ in satirlar) for k in SONUC_TURLERI}
    sureler = sorted(x for _, x in satirlar)
    return {**sayim, "n": len(satirlar), "cagri": sum(kaos.cagri.values()),
            "p50": statistics.median(sureler), "p95": sureler[int(0.95 * (len(sureler) - 1))]}


def topla(parcalar):
    cikti = {k: sum(p[k] for p in parcalar) for k in SONUC_TURLERI + ["n", "cagri"]}
    cikti["p50"], cikti["p95"] = (statistics.mean(p[k] for p in parcalar) for k in ("p50", "p95"))
    return cikti


def yaz(ad, r):
    print(f"  {ad:24}" + " ".join(f"{k}:{r[k] / r['n']:4.0%}" for k in SONUC_TURLERI) + f"  çağrı/soru:{r['cagri'] / r['n']:.2f}", flush=True)


def main():
    tum_test, saglam = test_sorulari()
    sorular = random.Random(TOHUM).sample(saglam, ADET)
    print(f"{tum_test} test sorusu, sağlamken doğru: {len(saglam)}, deneye giren: {ADET}")
    rapor = {"n_test": tum_test, "n_saglam": len(saglam), "n": ADET, "oran": ORAN,
             "sureler": dict(gecikme=GECIKME, sure=SURE, sabir=SABIR, bekle=BEKLE), "qa": {}, "prom": {}, "cikarma": {}}

    for ariza in [None, *ARIZALAR]:
        ad = ariza or "saglam"
        print(f"\n{ad}", flush=True)
        rapor["qa"][ad] = {}
        for tur in ["korumasiz", "tekrarci", "zirhli"]:
            rapor["qa"][ad][tur] = kos(HASTALAR["qa"], sorular, ariza, tur)
            yaz(tur, rapor["qa"][ad][tur])

    print("\nPROM (18 soru x 5 tohum)")
    for ariza in [None, *ARIZALAR]:
        ad = ariza or "saglam"
        rapor["prom"][ad] = {}
        for tur in ["korumasiz", "tekrarci", "zirhli"]:
            r = topla([kos(HASTALAR["prom"], prom.SORULAR, ariza, tur, tohum=t) for t in range(5)])
            rapor["prom"][ad][tur] = r
            yaz(f"{ad} / {tur}", r)

    print("\nBİR KATMANI ÇIKARINCA (7 arızanın toplamı)")
    rapor["cikarma"]["tam"] = topla([rapor["qa"][a]["zirhli"] for a in ARIZALAR])
    yaz("tam zırh", rapor["cikarma"]["tam"])
    for katman, kapali in KATMANLAR.items():
        r = [kos(HASTALAR["qa"], sorular, a, "zirhli", **{katman: kapali}) for a in ARIZALAR]
        rapor["cikarma"][katman] = {**topla(r), "kapali_cagri": r[-1]["cagri"]}
        yaz(f"{katman} yok", rapor["cikarma"][katman])

    s = TALIMATLAR["test"]
    temiz = qa_motoru.PARAGRAFLAR + [v["text"] for v in prom.lookup.values()]
    rapor["suzgec"] = {"test": [{"metin": t, "kural": talimat_bul(t)} for t in s],
                       "yanlis_alarm": sum(bool(talimat_bul(p)) for p in temiz), "temiz_metin": len(temiz)}
    print(f"\nSüzgeç: {sum(bool(talimat_bul(t)) for t in s)}/{len(s)} yeni talimat yakalandı, "
          f"{rapor['suzgec']['yanlis_alarm']}/{len(temiz)} yanlış alarm")
    (KOK / "sonuclar").mkdir(exist_ok=True)
    (KOK / "sonuclar/karne.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
