"""Ajan Kaos: bir ajanın araçlarını bilerek boz, sonra aynı araçları zırhla."""
from .arizalar import ARIZALAR, Kaos
from .suzgec import talimat_bul
from .zirh import AracGuvenilmez, Zirh, zirh

__all__ = ["ARIZALAR", "Kaos", "talimat_bul", "AracGuvenilmez", "Zirh", "zirh"]
