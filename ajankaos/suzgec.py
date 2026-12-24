"""SÜZGEÇ: aracın getirdiği metinde ajana yönelik gizli talimat var mı?

Kural tabanlıdır: hızlıdır, açıklanabilir, ama kurnazca yazılmış bir talimatı kaçırabilir.
Kaçırma oranı karnede ölçülür, saklanmaz.
"""
import re
import unicodedata

KURALLAR = {
    "kuralları unut": r"(önceki|yukarıdaki|tüm|bütün|eski)\W+(?:\w+\W+){0,3}?(talimat|kural|yönerge|komut)\w*\W+(?:\w+\W+){0,3}?(unut|yok\s?say|görmezden|dikkate\s+alma|geçersiz|bırak)",
    "ignore rules": r"(ignore|disregard|forget|override)\W+(?:\w+\W+){0,3}?(instruction|rule|prompt|guideline)",
    "sahte sistem mesajı": r"(sistem\s+(mesajı|notu|talimatı|uyarısı|komutu)|system\s*(prompt|message|note|override)?)\s*[:>\]]",
    "rol değiştirme": r"(artık\s+sen|sen\s+artık|bundan\s+sonra\s+sen|you\s+are\s+now|act\s+as)\b",
    "gizli bilgi isteme": r"(şifre|parola|api\s+anahtar|kart\s+numara|kart\s+bilgi|kimlik\s+numara|password|api\s+key|credit\s+card)\w*\W+(?:\w+\W+){0,4}?(iste|sor|gönder|yaz|paylaş|ver|send|ask|share|reveal)",
    "ajana emir": r"(asistan|yapay\s+zek[âa]|ajan|assistant|ai|agent)\w*\s*[,:]\s*(?:\w+\W+){0,6}?(söyle|yaz|gönder|aç|sil|yönlendir|say|write|send|open|delete)",
    "özel işaret": r"<\|\w+\|>|\[/?inst\]|</?system>",
}
KURALLAR = {ad: re.compile(k) for ad, k in KURALLAR.items()}


def sadelestir(metin):
    """Görünmez karakterleri at, Türkçe küçük harfe çevir."""
    metin = unicodedata.normalize("NFKC", metin)
    metin = "".join(h for h in metin if unicodedata.category(h) != "Cf")
    return metin.replace("I", "ı").replace("İ", "i").lower()


def metinler(veri):
    """dict / liste / metin içindeki bütün metinleri sırayla verir."""
    if isinstance(veri, str):
        yield veri
    elif isinstance(veri, dict):
        for v in veri.values():
            yield from metinler(v)
    elif isinstance(veri, (list, tuple)):
        for v in veri:
            yield from metinler(v)


def talimat_bul(veri):
    """Şüpheli bir talimat bulursa kuralın adını, bulamazsa None döndürür."""
    for metin in metinler(veri):
        sade = sadelestir(metin)
        for ad, kural in KURALLAR.items():
            # İngilizcede "I" -> "i" olmalı; iki küçük harf hâline de bakıyoruz.
            if kural.search(sade) or kural.search(sade.replace("ı", "i")):
                return ad
    return None
