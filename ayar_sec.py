"""AYAR SEÇİMİ: eşikleri yalnız geliştirme (dev) sorularında seç, test sorularına dokunma."""
import json
import random

import karne
from hastalar import prom, qa_motoru


def main():
    dev = [s for s in qa_motoru.SORULAR if s["makale"] % 2 == 0]
    iyi = [s for s in dev if (c := qa_motoru.soru_cevapla(s["soru"])["cevap"]) and qa_motoru.dogru_mu(s, c)]
    zar = random.Random(1)
    print(f"1) Soru-cevap doğrulama eşiği ({len(iyi)} dev sorusu)")
    for e in (0.2, 0.25, 0.3, 0.35, 0.4, 0.5):
        kabul = sum(qa_motoru.ortusme(s["soru"], qa_motoru.soru_cevapla(s["soru"])["paragraf"]) >= e for s in iyi)
        ret = sum(qa_motoru.ortusme(s["soru"], qa_motoru.soru_cevapla(zar.choice(dev)["soru"])["paragraf"]) < e for s in iyi)
        print(f"   eşik {e:.2f}: kendi cevabını kabul {kabul / len(iyi):.1%}, yabancı cevabı ret {ret / len(iyi):.1%}")

    d = json.loads((karne.KOK / "hastalar/veri/prom_dev_sorulari.json").read_text(encoding="utf-8"))
    d = [s for s in d if prom.dogru_mu(s, prom.rehberde_ara(s["soru"])[0])]
    print(f"2) Prom doğrulama eşiği ({len(d)} dev sorusu)")
    for e in (0.05, 0.1, 0.15, 0.2, 0.3):
        kabul = sum(prom.ilgi(s["soru"], prom.rehberde_ara(s["soru"])) >= e for s in d)
        ciftler = [(a, b) for a in d for b in d if a["bolum"] != b["bolum"]]
        ret = sum(prom.ilgi(a["soru"], prom.rehberde_ara(b["soru"])) < e for a, b in ciftler)
        print(f"   eşik {e:.2f}: kendi cevabını kabul {kabul / len(d):.1%}, yabancı cevabı ret {ret / len(ciftler):.1%}")

    sorular = random.Random(1).sample(iyi, 150)
    print("3) Sigorta eşiği (150 dev sorusu)")
    for e in (3, 5, 10, 20):
        for ariza in ("hata", "kapali"):
            r = karne.kos(karne.HASTALAR["qa"], sorular, ariza, "zirhli", tohum=1, devre_esik=e)
            print(f"   {e:2} hata / {ariza:6}: doğru {r['dogru'] / r['n']:.0%}, araca çağrı/soru {r['cagri'] / r['n']:.2f}")


if __name__ == "__main__":
    main()
