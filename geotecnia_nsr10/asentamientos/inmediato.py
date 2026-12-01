"""Asentamiento inmediato en suelos granulares: método de Schmertmann (1978).

    Se = C1 * C2 * dq * suma( Iz / E * dz )

- dq = q - sigma_v(Df): presión neta en la base de la zapata.
- C1 = 1 - 0.5 * sigma'_v(Df) / dq >= 0.5 (corrección por empotramiento).
- C2 = 1 + 0.2 * log10(t / 0.1), t en años (fluencia; C2 = 1 para t = 0.1).
- Factor de influencia de la deformación Iz (diagrama bilineal):
    zapata cuadrada (L/B = 1):  Iz0 = 0.1, pico en z = B/2, nulo en z = 2B
    corrida (L/B >= 10):        Iz0 = 0.2, pico en z = B,   nulo en z = 4B
  con interpolación lineal en L/B entre 1 y 10, y
    Izp = 0.5 + 0.1 * sqrt(dq / sigma'_vp),
  donde sigma'_vp es el esfuerzo efectivo a la profundidad del pico.

El módulo E se toma de cada estrato (Estrato.E). Se integra con el punto
medio en tramos que respetan el pico del diagrama y las fronteras de
estratos, por lo que el resultado es exacto para E constante por estrato.

Referencia: Das, "Principios de ingeniería de cimentaciones", capítulo
de asentamientos. Unidades: m, kPa, años.
"""

from __future__ import annotations

import math

from ..suelo import PerfilSuelo


def parametros_diagrama(B: float, L: float) -> tuple[float, float, float]:
    """(Iz0, z_pico/B, z_max/B) según la relación L/B."""
    r = max(L, B) / min(L, B)
    f = min((r - 1) / 9, 1.0)  # 0 para cuadrada, 1 para L/B >= 10
    return 0.1 + 0.1 * f, 0.5 + 0.5 * f, 2.0 + 2.0 * f


def factor_iz(z: float, Iz0: float, Izp: float, zp: float, zmax: float) -> float:
    """Iz a la profundidad z bajo la base."""
    if z <= 0:
        return Iz0
    if z <= zp:
        return Iz0 + (Izp - Iz0) * z / zp
    if z < zmax:
        return Izp * (zmax - z) / (zmax - zp)
    return 0.0


def asentamiento_schmertmann(perfil: PerfilSuelo, B: float, L: float, Df: float, q: float,
                             t_anios: float = 0.1, tramos: int = 20) -> dict:
    """Asentamiento inmediato [m] de una zapata con presión bruta q [kPa].

    Devuelve un diccionario con Se, dq, C1, C2, Izp, la profundidad de
    influencia y las filas de la integración.
    """
    if B <= 0 or L <= 0 or Df < 0:
        raise ValueError("Dimensiones inválidas")
    Bm = min(B, L)
    Iz0, kp, kmax = parametros_diagrama(B, L)
    zp, zmax = kp * Bm, kmax * Bm
    if Df + zmax > perfil.profundidad_total + 1e-9:
        raise ValueError(f"El perfil debe llegar al menos hasta Df + {kmax:g}B = {Df + zmax:.2f} m")

    dq = q - perfil.esfuerzo_total(Df)
    if dq <= 0:
        return {"Se": 0.0, "dq": dq, "C1": None, "C2": None, "Izp": None,
                "z_influencia": zmax, "filas": []}
    s0 = perfil.esfuerzo_efectivo(Df)
    C1 = max(1 - 0.5 * s0 / dq, 0.5)
    C2 = 1 + 0.2 * math.log10(t_anios / 0.1) if t_anios > 0.1 else 1.0
    Izp = 0.5 + 0.1 * math.sqrt(dq / perfil.esfuerzo_efectivo(Df + zp))

    # fronteras de integración relativas a la base: pico, fondo y estratos
    cortes = {0.0, zp, zmax}
    z_estrato = 0.0
    for e in perfil.estratos:
        z_estrato += e.espesor
        if Df < z_estrato < Df + zmax:
            cortes.add(z_estrato - Df)
    cortes = sorted(cortes)

    suma, filas = 0.0, []
    for z1, z2 in zip(cortes[:-1], cortes[1:]):
        dz = (z2 - z1) / tramos
        for i in range(tramos):
            zm = z1 + (i + 0.5) * dz
            estrato = perfil.estrato_en(Df + zm)
            if estrato.E is None:
                raise ValueError(f"El estrato '{estrato.nombre}' no tiene módulo E")
            Iz = factor_iz(zm, Iz0, Izp, zp, zmax)
            suma += Iz / estrato.E * dz
            filas.append({"z": Df + zm, "Iz": Iz, "E": estrato.E, "dz": dz})

    return {"Se": C1 * C2 * dq * suma, "dq": dq, "C1": C1, "C2": C2, "Izp": Izp,
            "z_influencia": Df + zmax, "filas": filas}
