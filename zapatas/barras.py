"""Barras de refuerzo (designación en octavos de pulgada, NSR-10 C.3.5.3)
y selección de barra y separación."""

from __future__ import annotations

import math

# designación: (diámetro [m], área [mm2])
BARRAS = {
    "#4": (0.0127, 129),
    "#5": (0.0159, 199),
    "#6": (0.0191, 284),
    "#7": (0.0222, 387),
    "#8": (0.0254, 510),
}


# masa nominal por metro [kg/m] (NTC 2289)
PESO_LINEAL = {"#4": 0.994, "#5": 1.552, "#6": 2.235, "#7": 3.042, "#8": 3.973}


def separacion_maxima(h: float) -> float:
    """Separación máxima del refuerzo de flexión en losas y zapatas (C.10.5.4)."""
    return min(3 * h, 0.45)


def seleccionar_barras(As: float, ancho: float, h: float,
                       recubrimiento: float = 0.075, s_min: float = 0.10) -> dict:
    """Escoge la barra más pequeña que cumple con As, s_max y una separación
    práctica mínima s_min. As en mm2, longitudes en m."""
    s_max = separacion_maxima(h)
    for nombre, (db, Ab) in BARRAS.items():
        luz = ancho - 2 * recubrimiento - db
        n = max(math.ceil(As / Ab), math.ceil(round(luz / s_max, 9)) + 1, 2)
        s = luz / (n - 1)
        if s >= s_min:
            return {"barra": nombre, "db": db, "n": n, "s": s,
                    "As_prov": n * Ab, "s_max": s_max}
    raise ValueError("Ninguna barra cumple: revise el refuerzo o aumente h")
