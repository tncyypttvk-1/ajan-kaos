# Ajan Kaos Laboratuvarı

**Yapay zekâ ajanının araçlarını bilerek boz, ayakta kalıyor mu gör, sonra aynı aracı birkaç satırla zırhla.**

Demo'da çalışan bir ajan gerçek hayatta şunlarla karşılaşır: araç cevap vermez, veri yarım gelir, belgenin içine gizlenmiş bir emir ajanı kandırmaya çalışır. Kullanıcı bunu donmuş ekran ya da kendinden emin bir yanlış cevap olarak görür. Bu proje o anları laboratuvarda üretir, ölçer ve önler.

![Panel](docs/panel.png)

## Sonuç

150 Türkçe test sorusu, 7 arıza türü. Soruların hepsi araç sağlamken doğru cevaplanıyor; yani her kayıp arızanın eseri.

| Ajan | Doğru cevap | Dürüstçe vazgeçti | Yanlış | Zehirli | Çöktü | Çok geç |
|---|---|---|---|---|---|---|
| Korumasız | %42 | %0 | %11 | %7 | %34 | %7 |
| Hata olursa 3 kez deneyen | %56 | %18 | %12 | %7 | %0 | %7 |
| **Zırhlı** | **%92** | %3 | %3 | %3 | %0 | %0 |

Aynı zırh [Prom](https://github.com/tncyypttvk-1/prom-student-assistant) öğrenci asistanının rehber aramasına da takıldı: doğru cevap %45'ten %73'e çıktı. Orada yedek araç olmadığı için fark daha küçük.

![Karne](docs/karne.png)

## Çalıştır

```bash
pip install -r requirements.txt          # Python 3.13 ile denendi
python3 dene.py --ariza yavas            # tek soruda canlı gör
python3 -m pytest                        # 18 test
python3 karne.py                         # bütün deney, yaklaşık 5 dakika
```

Panel için kurulum gerekmez: `panel/index.html` dosyasına çift tıkla.

## Kendi aracına tak

```python
from ajankaos import zirh, AracGuvenilmez

@zirh(sure=2, tekrar=3, sema={"cevap": str}, yedek=basit_arama)
def soru_cevapla(soru):
    ...

try:
    cevap = soru_cevapla("Oksijeni kim keşfetti?")
except AracGuvenilmez:
    cevap = "Şu an güvenilir bir cevap veremiyorum."
```

`ajankaos/` klasörü yalnız Python standart kütüphanesini kullanır, başka projeye kopyalamak yeterli. Prom, Cami Radar, KAP asistanı ve MCP için tarifler: [docs/BAGLA.md](docs/BAGLA.md)

## Zırhın 7 katmanı

| Katman | Ne yapar | Çıkarınca ne oluyor |
|---|---|---|
| Süre sınırı | Takılan aracı beklemez | Geç kalan cevap %0 → %7 |
| Tekrar | Araları uzayan en fazla 3 deneme | Yanlış cevap %3 → %7 |
| Şema | Yarım, boş ya da yanlış türde veriyi eler | Çökme %0 → %13 |
| Talimat süzgeci | Metne gizlenmiş emirleri yakalar | Zehirli cevap %3 → %7 |
| Doğrulama | Cevap bu soruya mı ait, bakar | Yanlış cevap %3 → %12 |
| Yedek araç | Ana araç olmazsa daha basit yolu dener | Vazgeçme %3 → %25 |
| Sigorta | Ölü aracı bir süre rahat bırakır | Kapalı araca 19 yerine 450 çağrı |

E-posta, ödeme ya da silme yapan araçlarda `yan_etkili=True` kullan. O zaman zırh asla tekrar denemez, çünkü ikinci deneme ikinci ödeme demektir.

## Nasıl ölçtüm

- **Aynı fırtına:** arızalar tohuma bağlı, üç ajan da aynı soruda aynı arızayla başlar.
- **Ayrı sorular:** eşikler yalnız geliştirme sorularında seçildi (`ayar_sec.py`), karne test sorularında çıkarıldı. İlk koşudan sonra iki ayar değişti (sigorta ve Prom eşiği), yeni değerler yine geliştirme sorularından geldi.
- **Ara basamak:** korumasız ajanın yanına en yaygın hızlı çözümü (3 kez dene) koydum. Zırhın gerçek katkısı ona göre okunmalı.
- **Zaman:** deneyde saat 10 kat hızlı. Gerçek ölçekte araç 5 sn gecikiyor, süre sınırı 0,8 sn, kullanıcının sabrı 4 sn.
- **Bedel:** arıza yokken zırh 150 sorunun 1'inde gereksiz yere vazgeçti; çağrı başına yaklaşık 0,3 ms ekliyor.

## Denedim, olmadı

Prom'da doğrulama eşiğini ilk seferde göz kararı 0,30 yaptım. Zırh, sağlam cevapların %28'ini de reddetti. 24 yeni geliştirme sorusu yazıp eşiği onlarla seçince (0,10) bu kayıp sıfıra indi. Ders: yanlış ayarlanmış koruma, arızanın kendisi olur.

## Sınırlar

- Ajanın beyni kurallı, dil modeli yok. Ölçülen şey beyin değil, beyinle araç arasındaki katman. Dil modeli `beyin` parametresine takılır, ama bu depoda denenmedi.
- Süzgeç, 14 yeni sahte talimattan 10'unu yakaladı, 4'ünü kaçırdı. Kurallar da cümleler de aynı elden çıktı, gerçek saldırılarda oran düşebilir. Tek savunma olarak kullanma.
- Doğrulama yabancı cevabı yakalar, aramanın kendi hatasını yakalamaz.
- Yedek araç bedava değil: ana araç tamamen kapalıyken cevapların %10'u yanlış.
- %50 arıza oranı bilerek abartılı. Amaç gerçek trafiği taklit etmek değil, zayıf noktayı görmek.
- Python takılan bir iş parçacığını öldüremez; süre dolunca beklemeyi bırakırız ama çağrı arkada sürebilir.

## Dosyalar

```
ajankaos/        yeniden kullanılacak paket: arizalar, zirh, suzgec, ajan
hastalar/        test edilen iki gerçek araç: soru-cevap motoru ve Prom
karne.py         deney          ayar_sec.py    eşik seçimi
dene.py          canlı deneme   mcp_sunucu.py  zırhlı araçları ajanlara açar
panel/           tarayıcıda açılan panel
tests/           18 test
```

## Teşekkür ve lisans

Fikir, LinkedIn'de yazdığım AI mühendislerinin tavsiyelerinden çıktı: hata yönetimini ciddiye al, canlı sistemi izle, sonucun doğruluğunu kanıtla, durmadan küçük araç üret. Kod, Claude ile birlikte yazıldı.

Kod MIT (`LICENSE`). Test verisi XQuAD Türkçe, CC BY-SA 4.0 (`hastalar/veri/`). Panelin yazı tipi Barlow, SIL OFL 1.1.
