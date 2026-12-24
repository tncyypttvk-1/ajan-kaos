"""AJAN: soruyu alır, aracı çağırır, cevap verir. Aynı ajanın üç dayanıklılık seviyesi.

Beyin bilerek kurallıdır (dil modeli yok): ölçtüğümüz şey beyin değil, beyinle araç
arasındaki katman. Dil modeli taktığında da aynı katman kalır: `beyin` parametresini değiştir.
"""
from .zirh import AracGuvenilmez

OZUR = "Şu an güvenilir bir cevap veremiyorum, lütfen birazdan tekrar sor."


def kuralli_beyin(soru, arac_ciktisi):
    """Araç çıktısını kullanıcıya söylenecek cümleye çevirir."""
    if isinstance(arac_ciktisi, list):
        return arac_ciktisi[0]
    return arac_ciktisi["cevap"] or "Bilmiyorum."


class KorumasizAjan:
    """Öğreticilerde görülen hâl: aracı çağır, geleni kullan."""

    def __init__(self, arac, beyin=kuralli_beyin):
        self.arac, self.beyin = arac, beyin

    def sor(self, soru):
        return self.beyin(soru, self.arac(soru))


class TekrarciAjan(KorumasizAjan):
    """En yaygın hızlı çözüm: hata olursa 3 kez dene, olmadı özür dile."""

    def sor(self, soru):
        for _ in range(3):
            try:
                return self.beyin(soru, self.arac(soru))
            except Exception:
                continue
        return OZUR


class ZirhliAjan(KorumasizAjan):
    """Aracı zırhlı: şüpheli veri ajana hiç ulaşmaz."""

    def sor(self, soru):
        try:
            return self.beyin(soru, self.arac(soru))
        except AracGuvenilmez:
            return OZUR
