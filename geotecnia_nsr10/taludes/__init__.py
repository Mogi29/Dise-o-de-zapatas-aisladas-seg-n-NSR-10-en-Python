"""Estabilidad de taludes: método de dovelas (Fellenius, Bishop
simplificado y Spencer) y búsqueda del círculo crítico."""

from .circular import Circulo, Talud, buscar_circulo_critico, dovelas, fs_bishop, fs_fellenius, fs_spencer, spencer

__all__ = ["Circulo", "Talud", "buscar_circulo_critico", "dovelas", "fs_bishop", "fs_fellenius", "fs_spencer", "spencer"]
