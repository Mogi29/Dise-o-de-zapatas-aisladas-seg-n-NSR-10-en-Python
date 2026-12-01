"""Incremento de esfuerzo vertical bajo un área rectangular cargada.

- Boussinesq integrado sobre un rectángulo (Newmark, 1935): esfuerzo bajo
  la esquina de un rectángulo m*z x n*z con carga uniforme q:

      I = 1/(4 pi) * [ 2mn sqrt(V)/(V + m²n²) * (V + 1)/V
                       + atan2(2mn sqrt(V), V - m²n²) ],   V = m² + n² + 1

  Para cualquier punto se suman cuatro rectángulos con signo
  (superposición). Referencia: Das, capítulo de esfuerzos en una masa de suelo.
- Método aproximado 2:1: el esfuerzo se reparte en un área (B + z)(L + z).

Coordenadas x, y medidas desde el centro del rectángulo; z bajo el nivel
de la carga. Unidades: m, kPa.
"""

from __future__ import annotations

import math


def factor_esquina(a: float, b: float, z: float) -> float:
    """Factor de influencia bajo la esquina de un rectángulo a x b a la
    profundidad z (a y b pueden ser negativos: el signo se conserva)."""
    if a == 0 or b == 0:
        return 0.0
    signo = math.copysign(1.0, a) * math.copysign(1.0, b)
    a, b = abs(a), abs(b)
    if z <= 0:
        return 0.25 * signo  # en la superficie, bajo la esquina
    m, n = a / z, b / z
    V = m * m + n * n + 1
    mn2 = (m * n) ** 2
    t1 = 2 * m * n * math.sqrt(V) / (V + mn2) * (V + 1) / V
    t2 = math.atan2(2 * m * n * math.sqrt(V), V - mn2)
    return signo * (t1 + t2) / (4 * math.pi)


def incremento_boussinesq(q: float, B: float, L: float, z: float,
                          x: float = 0.0, y: float = 0.0) -> float:
    """Incremento de esfuerzo vertical [kPa] a la profundidad z bajo el
    punto (x, y), para una carga q uniforme en un rectángulo B x L centrado."""
    if B <= 0 or L <= 0:
        raise ValueError("Dimensiones inválidas")
    if z < 0:
        raise ValueError("z debe ser positiva")
    if z == 0:
        dentro = abs(x) < B / 2 and abs(y) < L / 2
        return q if dentro else 0.0
    I = 0.0
    for a in (B / 2 - x, B / 2 + x):
        for b in (L / 2 - y, L / 2 + y):
            I += factor_esquina(a, b, z)
    return q * I


def incremento_2a1(q: float, B: float, L: float, z: float) -> float:
    """Incremento promedio de esfuerzo por el método 2:1 [kPa]."""
    if z < 0:
        raise ValueError("z debe ser positiva")
    return q * B * L / ((B + z) * (L + z))
