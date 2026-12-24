"""HASTA 2: Prom'un rehber araması (github.com/tncyypttvk-1/prom-student-assistant).
prom_retrieval.py o depodan aynen alındı, yalnız veri yolu değişti."""
import csv
from pathlib import Path

from .prom_retrieval import chroma_ara, lexical_scores, lookup

SEMA = list
_yol = Path(__file__).parent / "veri" / "prom_sorulari.csv"
_basliklar = {row["text"].split("\n")[0].split(". ", 1)[1]: no
              for (no, dil), row in lookup.items() if dil == "tr"}
# Rehberden cevaplanan sorular ve doğru bölüm numaraları (tablo ve hesap soruları hariç).
SORULAR = [{"soru": s["soru"], "bolum": _basliklar[s["kaynak"]]}
           for s in csv.DictReader(_yol.open(encoding="utf-8")) if s["kaynak"] in _basliklar]


def rehberde_ara(soru):
    """ANA ARAÇ: rehberde soruya en yakın bölümün metni."""
    return chroma_ara(soru, k=1)


def ilgi(soru, cikti):
    """Gelen bölüm, Prom'un eşanlamlı sözlüğüne göre soruyla ne kadar ilgili? 0 ile 1 arası."""
    puanlar = lexical_scores(soru)
    return max((puanlar[k] for k, v in lookup.items() if cikti[0].startswith(v["text"])), default=0.0)


ESIK = 0.10


def ilgili_mi(soru, cikti):
    """DOĞRULAMA: eşik ayar_sec.py ile, ayrı yazılmış dev sorularında seçildi."""
    return ilgi(soru, cikti) >= ESIK


def dogru_mu(ornek, verilen_cevap):
    return verilen_cevap.startswith(f"{ornek['bolum']}. ")
