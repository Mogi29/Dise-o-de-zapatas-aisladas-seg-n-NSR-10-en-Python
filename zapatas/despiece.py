"""Anclaje del refuerzo, despiece (cartilla de hierros) y cantidades de obra.

- Longitud de desarrollo de barras rectas a tracción: C.12.2.2 (expresión
  simplificada, recubrimiento y separación libre >= db; psi_t = psi_e = 1).
- Longitud de desarrollo con gancho estándar: C.12.5.2.
- Gancho estándar de 90°: extensión de 12 db (C.7.1.2).

La longitud disponible para anclar se mide desde la cara de la columna
(sección de momento máximo, C.15.6.3) hasta el extremo de la barra.
Unidades: m, MPa, kg.
"""

from __future__ import annotations

import math

from .barras import BARRAS, PESO_LINEAL


def longitud_desarrollo_recta(db: float, fc: float, fy: float, lam: float = 1.0) -> float:
    k = 2.1 if db <= 0.0191 + 1e-6 else 1.7  # #6 y menores / #7 y mayores
    return max(fy / (k * lam * math.sqrt(fc)) * db, 0.30)


def longitud_desarrollo_gancho(db: float, fc: float, fy: float, lam: float = 1.0) -> float:
    return max(0.24 * fy / (lam * math.sqrt(fc)) * db, 8 * db, 0.15)


def anclaje(barra: str, disponible: float, fc: float, fy: float, lam: float = 1.0) -> dict:
    """Decide si la barra se ancla recta, con gancho a 90° o si no cabe."""
    db = BARRAS[barra][0]
    ld = longitud_desarrollo_recta(db, fc, fy, lam)
    ldh = longitud_desarrollo_gancho(db, fc, fy, lam)
    if ld <= disponible:
        tipo = "recta"
    elif ldh <= disponible:
        tipo = "gancho 90°"
    else:
        tipo = "insuficiente"
    return {"barra": barra, "ld": ld, "ldh": ldh, "disponible": disponible,
            "tipo": tipo, "cumple": tipo != "insuficiente"}


def fila_despiece(marca: str, n: int, barra: str, lado: float, c: float,
                  recubrimiento: float, fc: float, fy: float, lam: float = 1.0) -> dict:
    """Una fila de la cartilla de hierros para barras que cubren `lado`."""
    db = BARRAS[barra][0]
    disponible = (lado - c) / 2 - recubrimiento
    anc = anclaje(barra, disponible, fc, fy, lam)
    recto = lado - 2 * recubrimiento
    gancho = 12 * db if anc["tipo"] == "gancho 90°" else 0.0
    longitud = recto + 2 * gancho
    peso = n * longitud * PESO_LINEAL[barra]
    return {"marca": marca, "cantidad": n, "barra": barra, "longitud": longitud,
            "tramo_recto": recto, "gancho": gancho, "forma": anc["tipo"],
            "peso": peso, "anclaje": anc}


def cantidades(filas: list, B: float, L: float, h: float) -> dict:
    """Totales de acero y concreto de la zapata."""
    acero = sum(f["peso"] for f in filas)
    concreto = B * L * h
    return {"acero_kg": acero, "concreto_m3": concreto, "cuantia_kg_m3": acero / concreto}
