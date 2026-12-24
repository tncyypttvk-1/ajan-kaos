"""Zırhlı araçları MCP ile her ajana açar (Claude Desktop, Gemini CLI, kendi ajanın).

    pip install fastmcp
    python3 mcp_sunucu.py            # stdio üzerinden çalışır
"""
from fastmcp import FastMCP

from ajankaos import AracGuvenilmez, Zirh
from ajankaos.ajan import OZUR
from hastalar import prom, qa_motoru

mcp = FastMCP("ajan-kaos")
_qa = Zirh(qa_motoru.soru_cevapla, sema=qa_motoru.SEMA, dogrula=qa_motoru.ilgili_mi, yedek=qa_motoru.basit_arama)
_prom = Zirh(prom.rehberde_ara, sema=prom.SEMA, dogrula=prom.ilgili_mi)


@mcp.tool
def soru_cevapla(soru: str) -> dict:
    """Türkçe bilgi tabanından kaynaklı cevap verir; güvenilir cevap yoksa bunu açıkça söyler."""
    try:
        return _qa(soru)
    except AracGuvenilmez:
        return {"cevap": None, "mesaj": OZUR}


@mcp.tool
def prom_rehber(soru: str) -> str:
    """Prometheus University öğrenci rehberinde ilgili bölümü bulur (kurgusal üniversite)."""
    try:
        return _prom(soru)[0]
    except AracGuvenilmez:
        return OZUR


@mcp.tool
def zirh_olcumleri() -> str:
    """Zırhın kaç arıza yakaladığını Prometheus metin biçiminde döndürür (Grafana ile çizilebilir)."""
    return _qa.olcumler() + _prom.olcumler()


if __name__ == "__main__":
    mcp.run()
