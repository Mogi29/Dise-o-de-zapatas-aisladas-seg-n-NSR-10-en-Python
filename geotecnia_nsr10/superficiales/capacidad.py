"""Capacidad portante de cimentaciones superficiales.

Ecuación general de capacidad portante (Meyerhof, 1963) con:
- Factores de capacidad: Nq (Prandtl-Reissner), Nc (Prandtl), Ngamma (Vesić, 1973)
- Factores de forma: De Beer (1970)
- Factores de profundidad: Hansen (1970)

Referencia: Das, B. M. "Principios de ingeniería de cimentaciones", cap. 3.

Unidades: kN, m, kPa, grados.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class ParametrosSuelo:
    """Parámetros del suelo de fundación."""

    c: float  # cohesión [kPa]
    phi: float  # ángulo de fricción interna [grados]
    gamma: float  # peso unitario del suelo [kN/m3]
    FS: float = 3.0  # factor de seguridad sobre la capacidad última


def factores_capacidad(phi: float) -> tuple[float, float, float]:
    """Devuelve (Nc, Nq, Ngamma) para un ángulo de fricción phi en grados."""
    if phi < 0 or phi >= 50:
        raise ValueError("phi debe estar entre 0 y 50 grados")
    if phi == 0:
        return 5.14, 1.0, 0.0
    t = math.tan(math.radians(phi))
    Nq = math.exp(math.pi * t) * math.tan(math.radians(45 + phi / 2)) ** 2
    Nc = (Nq - 1) / t
    Ng = 2 * (Nq + 1) * t
    return Nc, Nq, Ng


def factores_forma(phi: float, B: float, L: float, Nc: float, Nq: float):
    """Factores de forma de De Beer. B es el lado menor."""
    B, L = min(B, L), max(B, L)
    t = math.tan(math.radians(phi))
    Fcs = 1 + (B / L) * (Nq / Nc)
    Fqs = 1 + (B / L) * t
    Fgs = 1 - 0.4 * (B / L)
    return Fcs, Fqs, Fgs


def factores_profundidad(phi: float, Df: float, B: float, Nc: float):
    """Factores de profundidad de Hansen. B es el lado menor."""
    k = Df / B if Df / B <= 1 else math.atan(Df / B)
    if phi == 0:
        return 1 + 0.4 * k, 1.0, 1.0
    p = math.radians(phi)
    Fqd = 1 + 2 * math.tan(p) * (1 - math.sin(p)) ** 2 * k
    Fcd = Fqd - (1 - Fqd) / (Nc * math.tan(p))
    return Fcd, Fqd, 1.0


def capacidad_portante(suelo: ParametrosSuelo, B: float, L: float, Df: float) -> dict:
    """Capacidad portante última y admisible (bruta) de una zapata rectangular.

    Carga vertical centrada, nivel freático profundo, sin inclinación.
    Devuelve un diccionario con qu, q_adm y los factores usados.
    """
    if B <= 0 or L <= 0 or Df < 0:
        raise ValueError("Dimensiones inválidas")
    Bm = min(B, L)
    Nc, Nq, Ng = factores_capacidad(suelo.phi)
    Fcs, Fqs, Fgs = factores_forma(suelo.phi, B, L, Nc, Nq)
    Fcd, Fqd, Fgd = factores_profundidad(suelo.phi, Df, Bm, Nc)
    q = suelo.gamma * Df  # sobrecarga al nivel de desplante

    qu = (
        suelo.c * Nc * Fcs * Fcd
        + q * Nq * Fqs * Fqd
        + 0.5 * suelo.gamma * Bm * Ng * Fgs * Fgd
    )
    return {
        "qu": qu,
        "q_adm": qu / suelo.FS,
        "Nc": Nc, "Nq": Nq, "Ngamma": Ng,
        "Fcs": Fcs, "Fqs": Fqs, "Fgs": Fgs,
        "Fcd": Fcd, "Fqd": Fqd, "Fgd": Fgd,
    }
