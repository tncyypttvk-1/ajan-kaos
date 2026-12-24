# Diğer projelere bağlama

`ajankaos/` klasörünü projenin içine kopyala. Kural hep aynı: **ajanın çağırdığı her aracı bir kez sar, ajana zırhlı hâlini ver.**

Her araç için dört soru sor:

1. En fazla kaç saniye beklemeye değer? → `sure`
2. Doğru cevap neye benzer? → `sema`, `dogrula`
3. Araç hiç çalışmazsa ne yapılır? → `yedek`
4. İki kez çalışırsa zarar verir mi? → evetse `yan_etkili=True`

## Prom: rehber araması (denendi, karnede)

```python
from ajankaos import Zirh
from hastalar import prom

rehberde_ara = Zirh(prom.rehberde_ara, sure=2, sema=list, dogrula=prom.ilgili_mi)
```

## MCP: Claude Desktop, Gemini CLI, kendi ajanın (testte deneniyor)

```json
{"mcpServers": {"ajan-kaos": {"command": "python3", "args": ["/TAM/YOL/ajan-kaos/mcp_sunucu.py"]}}}
```

Üç araç açılır: `soru_cevapla`, `prom_rehber`, `zirh_olcumleri`.

## Cami Radar: haber sayfası okuma (tarif, henüz denenmedi)

İnternetten okunan sayfa, sahte talimatın en kolay gireceği yerdir. Süzgeç burada en çok işe yarar.

```python
@zirh(sure=8, tekrar=3, sema={"baslik": str, "metin": str}, yedek=onbellekten_oku)
def sayfa_oku(adres): ...

@zirh(yan_etkili=True, sure=5)          # listeye ekleme: iki kez çalışmasın
def aday_ekle(cami): ...
```

## KAP asistanı: rakam çıkarma (tarif, henüz denenmedi)

```python
def tutarli(soru, c):                   # muhasebe kuralı en iyi doğrulamadır
    return abs(c["varlik"] - c["borc"] - c["ozkaynak"]) <= 1

@zirh(sure=20, tekrar=2, sema={"varlik": (int, float), "borc": (int, float), "ozkaynak": (int, float)}, dogrula=tutarli)
def bilanco_cikar(soru): ...
```

## İzleme: Grafana

`Zirh.olcumler()` Prometheus metin biçiminde sayaç döndürür. FastAPI'de `/metrics` ucundan ver:

```python
@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return rehberde_ara.olcumler()
```

`zaman_asimi`, `talimat_yakalandi` ve `yedek` sayaçlarına alarm kur: araç bozulduğunda kullanıcıdan önce sen öğrenirsin.
