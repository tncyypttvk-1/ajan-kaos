"""CANLI DENE: bir arıza seç, zırhsız ve zırhlı ajanı yan yana gör.

    python3 dene.py --ariza yavas "Kim ilk modern jeolog olarak görülmektedir?"
"""
import argparse
import time

import karne
from ajankaos import ARIZALAR, Kaos


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("soru", nargs="?", default="Kim ilk modern jeolog olarak görülmektedir?")
    p.add_argument("--ariza", choices=list(ARIZALAR), default="yavas")
    p.add_argument("--oran", type=float, default=0.5, help="arızanın her çağrıyı vurma ihtimali")
    p.add_argument("--tohum", type=int, default=2)
    a = p.parse_args()
    hasta = karne.HASTALAR["qa"]
    print(f"Soru : {a.soru}\nArıza: {ARIZALAR[a.ariza]} (ihtimal %{a.oran * 100:.0f})")
    for tur, ad in [("korumasiz", "KORUMASIZ AJAN"), ("zirhli", "ZIRHLI AJAN")]:
        print(f"\n{ad}")
        t = time.perf_counter()
        kaos = Kaos(hasta["arac"], a.ariza, a.oran, a.tohum, karne.GECIKME, karne.TALIMATLAR["test"],
                    lambda s: "Tesla hayatının çoğunda nerede yaşamıştır?")
        ajan = karne.ajan_kur(tur, kaos, hasta, hiz=1,
                              dinle=lambda o, x: print(f"  {time.perf_counter() - t:4.1f} sn  {o:18} {x}"))
        try:
            print("  Cevap:", ajan.sor(a.soru))
        except Exception as e:
            print(f"  ÇÖKTÜ: {type(e).__name__}: {e}")
        print(f"  Süre : {time.perf_counter() - t:.1f} sn")


if __name__ == "__main__":
    main()
