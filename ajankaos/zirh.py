"""ZIRH: herhangi bir aracı 7 koruma katmanıyla sarar.

    @zirh(sure=2, tekrar=3, sema={"cevap": str}, yedek=basit_arama)
    def soru_cevapla(soru): ...

Zırhlı araç ya kontrol edilmiş bir cevap döndürür ya da AracGuvenilmez fırlatır.
Yani ajan şüpheli veriyi hiç görmez.
"""
import functools
import queue
import random
import threading
import time
from collections import Counter

from .suzgec import talimat_bul


class AracGuvenilmez(Exception):
    """Hiçbir yoldan güvenilir cevap alınamadı. Ajan bunu dürüstçe söylemeli."""


def sema_sorunu(veri, sema):
    """sema: {"alan": tür} sözlüğü, ya da str / list gibi tek bir tür."""
    if isinstance(sema, dict):
        if not isinstance(veri, dict):
            return f"sözlük bekleniyordu, {type(veri).__name__} geldi"
        for alan, tur in sema.items():
            if alan not in veri:
                return f"'{alan}' alanı yok"
            if not isinstance(veri[alan], tur):
                return f"'{alan}' alanının türü yanlış"
        return None
    if not isinstance(veri, sema):
        return f"{type(veri).__name__} geldi"
    if isinstance(veri, list) and any(v is None or isinstance(v, int) for v in veri):
        return "listenin içi bozuk"
    return None


class Zirh:
    def __init__(self, arac, *, sure=2.0, tekrar=3, bekle=0.2, sema=None, suzgec=True,
                 dogrula=None, yedek=None, devre_esik=10, devre_dinlen=30.0,
                 yan_etkili=False, dinle=None, saat=time.monotonic):
        """
        sure         1) SÜRE SINIRI: bu kadar saniye sonra beklemeyi bırak (None: sınırsız)
        tekrar       2) TEKRAR: en fazla kaç deneme; aralarda gittikçe uzayan bekleme
        sema         3) ŞEMA: cevabın biçimi doğru mu, boş mu
        suzgec       4) SÜZGEÇ: içinde gizli talimat var mı
        dogrula      5) DOĞRULAMA: (soru, cevap) -> bool, cevap bu soruyla ilgili mi
        yedek        6) YEDEK: ana araç olmazsa denenecek daha basit araç
        devre_esik   7) SİGORTA: art arda bu kadar hatadan sonra aracı bir süre hiç çağırma
        dinle        her olayda çağrılır: (olay, ayrıntı). Günlük ve panel bunu kullanır.
        saat         testte sahte saat takabilmek için
        yan_etkili   E-posta, ödeme, silme gibi araçlarda True yap: asla tekrar denemez.
        """
        self.arac, self.sure, self.bekle = arac, sure, bekle
        self.tekrar = 1 if yan_etkili else max(1, tekrar)
        self.sema, self.suzgec, self.dogrula, self.yedek = sema, suzgec, dogrula, yedek
        self.devre_esik, self.devre_dinlen = devre_esik, devre_dinlen
        self.dinle, self.saat = dinle or (lambda olay, ayrinti: None), saat
        self.sayac = Counter()          # izleme: hangi olay kaç kez oldu
        self._art_arda, self._acildi = 0, 0.0
        self._kilit = threading.Lock()
        functools.update_wrapper(self, arac, updated=())

    # --- küçük yardımcılar -------------------------------------------------
    def _olay(self, ad, ayrinti=""):
        with self._kilit:
            self.sayac[ad] += 1
        self.dinle(ad, ayrinti)

    def _sureli(self, args, kwargs):
        """Aracı ayrı bir iş parçacığında çalıştır, süre dolarsa beklemeyi bırak.
        Not: Python iş parçacığını öldüremez; takılan çağrı arkada sürer, biz beklemeyiz."""
        if self.sure is None:
            return self.arac(*args, **kwargs)
        kutu = queue.Queue()

        def calis():
            try:
                kutu.put((True, self.arac(*args, **kwargs)))
            except Exception as e:  # hatayı ana iş parçacığına taşı
                kutu.put((False, e))

        threading.Thread(target=calis, daemon=True).start()
        try:
            tamam, sonuc = kutu.get(timeout=self.sure)
        except queue.Empty:
            raise TimeoutError(f"{self.sure:g} sn içinde cevap gelmedi") from None
        if not tamam:
            raise sonuc
        return sonuc

    def _kontrol(self, cikti, args):
        """Cevap güvenilir mi? Sorun varsa (olay adı, açıklama) döndürür."""
        if self.sema is not None:
            if not cikti and cikti != 0:
                return "bos_cevap", "araç boş döndü"
            sorun = sema_sorunu(cikti, self.sema)
            if sorun:
                return "bozuk_veri", sorun
        if self.suzgec:
            kural = talimat_bul(cikti)
            if kural:
                return "talimat_yakalandi", kural
        if self.dogrula and not self.dogrula(args[0] if args else None, cikti):
            return "ilgisiz_cevap", "cevap soruyla ilgisiz görünüyor"
        return None

    def _sigorta_atik(self):
        with self._kilit:
            if self._art_arda < self.devre_esik:
                return False
            if self.saat() - self._acildi >= self.devre_dinlen:
                self._art_arda = self.devre_esik - 1    # dinlendi: bir deneme hakkı ver
                return False
            return True

    def _hata_say(self, hata):
        with self._kilit:
            self._art_arda = self._art_arda + 1 if hata else 0
            if self._art_arda == self.devre_esik:
                self._acildi = self.saat()

    # --- asıl iş -----------------------------------------------------------
    def __call__(self, *args, **kwargs):
        for deneme in range(1, self.tekrar + 1):
            if self.devre_esik and self._sigorta_atik():
                self._olay("sigorta_atik", "araç dinleniyor, çağrılmadı")
                break
            if deneme > 1:      # 0.2 sn, 0.4 sn ... artı küçük rastgelelik (herkes aynı anda yüklenmesin)
                time.sleep(self.bekle * 2 ** (deneme - 2) * random.uniform(0.8, 1.2))
            self._olay("cagri", f"{deneme}. deneme")
            try:
                cikti = self._sureli(args, kwargs)
            except Exception as e:
                self._hata_say(True)
                self._olay("zaman_asimi" if isinstance(e, TimeoutError) else "arac_hatasi", str(e))
                continue
            self._hata_say(False)
            sorun = self._kontrol(cikti, args)
            if sorun is None:
                self._olay("tamam", f"{deneme}. denemede")
                return cikti
            self._olay(*sorun)
        if self.yedek is not None:
            self._olay("yedek", getattr(self.yedek, "__name__", "yedek araç"))
            try:
                cikti = self.yedek(*args, **kwargs)
                sorun = self._kontrol(cikti, args)
                if sorun is None:
                    self._olay("yedek_tamam", "")
                    return cikti
                self._olay(*sorun)
            except Exception as e:
                self._olay("yedek_hatasi", str(e))
        self._olay("vazgecti", "")
        raise AracGuvenilmez(f"{self.__name__}: güvenilir cevap alınamadı")

    def olcumler(self):
        """Prometheus metin biçimi: Grafana ile izlemek için /metrics ucuna koy."""
        with self._kilit:
            return "".join(f'zirh_olay_toplam{{arac="{self.__name__}",olay="{o}"}} {n}\n'
                           for o, n in sorted(self.sayac.items()))


def zirh(**ayarlar):
    """@zirh(...) biçiminde kullanım."""
    return lambda arac: Zirh(arac, **ayarlar)
