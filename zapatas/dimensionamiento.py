"""Dimensionamiento en planta con cargas de servicio.

Se compara la presión que transmite la columna con la presión admisible
efectiva: q_ef = q_adm - gamma_prom * Df, que descuenta el peso de la
zapata y del relleno sobre ella.

Convención de ejes:
- B: lado de la zapata en dirección x.  L: lado en dirección y.
- Mx: momento que produce excentricidad en x (ex = Mx / P).
- My: momento que produce excentricidad en y (ey = My / P).

Unidades: kN, kN·m, m, kPa.
"""

from __future__ import annotations

import math
from typing import Callable, Optional


def presiones(P: float, Mx: float, My: float, B: float, L: float) -> tuple[float, float]:
    """Presiones máxima y mínima en el suelo (distribución lineal)."""
    A = B * L
    ex, ey = abs(Mx) / P, abs(My) / P
    k = 6 * ex / B + 6 * ey / L
    return P / A * (1 + k), P / A * (1 - k)


def _redondear_arriba(x: float, paso: float) -> float:
    return math.ceil(round(x / paso, 9)) * paso


def dimensionar_planta(
    P: float,
    Mx: float = 0.0,
    My: float = 0.0,
    q_adm: Optional[float] = None,
    q_adm_func: Optional[Callable[[float, float], float]] = None,
    gamma_prom: float = 20.0,
    Df: float = 1.5,
    relacion_LB: float = 1.0,
    B_min: float = 0.80,
    paso: float = 0.05,
    B_max: float = 10.0,
) -> dict:
    """Encuentra las dimensiones mínimas B x L (múltiplos de `paso`).

    Se debe dar `q_adm` [kPa] fija, o bien `q_adm_func(B, L)` que la calcule
    según el tamaño (por ejemplo, a partir de capacidad_portante).
    Requisitos: q_max <= q_ef y q_min >= 0 (resultante dentro del núcleo).
    """
    if (q_adm is None) == (q_adm_func is None):
        raise ValueError("Indique q_adm o q_adm_func, pero no ambos")
    if P <= 0:
        raise ValueError("La carga axial de servicio debe ser positiva")

    B = B_min
    while B <= B_max + 1e-9:
        L = _redondear_arriba(B * relacion_LB, paso)
        qa = q_adm if q_adm is not None else q_adm_func(B, L)
        q_ef = qa - gamma_prom * Df
        if q_ef <= 0:
            raise ValueError("La presión admisible no alcanza para el peso del relleno")
        qmax, qmin = presiones(P, Mx, My, B, L)
        if qmax <= q_ef + 1e-9 and qmin >= -1e-9:
            return {"B": round(B, 3), "L": round(L, 3), "q_adm": qa,
                    "q_ef": q_ef, "q_max": qmax, "q_min": qmin}
        B = round(B + paso, 6)
    raise ValueError(f"No se encontró una zapata con B <= {B_max} m")
