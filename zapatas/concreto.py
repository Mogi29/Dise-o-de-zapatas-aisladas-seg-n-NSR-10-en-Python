"""Chequeos de concreto reforzado para zapatas según NSR-10 Título C.

- Punzonamiento: C.11.11.2.1
- Cortante en una dirección: C.11.2.1.1
- Flexión: C.10.2, C.10.3, C.9.3.2 (phi = 0.90 si la sección es controlada por tracción)
- Refuerzo mínimo: C.7.12.2.1 / C.10.5.4
- Distribución en zapatas rectangulares: C.15.4.4.2

Unidades: longitudes en m, fuerzas en kN, momentos en kN·m, presiones en kPa,
resistencias de materiales en MPa, áreas de acero en mm2.
"""

from __future__ import annotations

import math

PHI_CORTANTE = 0.75
PHI_FLEXION = 0.90
MPA_A_KPA = 1000.0


def beta1(fc: float) -> float:
    """Factor beta1 del bloque de Whitney (C.10.2.7.3)."""
    if fc <= 28:
        return 0.85
    return max(0.65, 0.85 - 0.05 * (fc - 28) / 7)


def peralte_efectivo(h: float, recubrimiento: float = 0.075, db: float = 0.0159) -> float:
    """Peralte efectivo promedio de las dos capas de refuerzo inferior."""
    return h - recubrimiento - db


def punzonamiento(qu, B, L, c1, c2, d, fc, lam=1.0, alpha_s=40) -> dict:
    """Cortante en dos direcciones alrededor de la columna (sección a d/2)."""
    b1, b2 = c1 + d, c2 + d
    b0 = 2 * (b1 + b2)
    Vu = qu * (B * L - b1 * b2)
    beta = max(c1, c2) / min(c1, c2)
    k = lam * math.sqrt(fc) * MPA_A_KPA * b0 * d
    Vc = min(
        0.17 * (1 + 2 / beta) * k,
        0.083 * (alpha_s * d / b0 + 2) * k,
        0.33 * k,
    )
    phiVc = PHI_CORTANTE * Vc
    return {"Vu": Vu, "Vc": Vc, "phiVc": phiVc, "b0": b0,
            "relacion": Vu / phiVc, "cumple": Vu <= phiVc}


def cortante_una_direccion(qu, lado, ancho, c, d, fc, lam=1.0) -> dict:
    """Cortante como viga a una distancia d de la cara de la columna.

    lado: dimensión de la zapata en la dirección analizada.
    ancho: dimensión perpendicular (ancho de la sección crítica).
    c: dimensión de la columna en la dirección analizada.
    """
    x = max(0.0, (lado - c) / 2 - d)
    Vu = qu * ancho * x
    Vc = 0.17 * lam * math.sqrt(fc) * MPA_A_KPA * ancho * d
    phiVc = PHI_CORTANTE * Vc
    return {"Vu": Vu, "Vc": Vc, "phiVc": phiVc,
            "relacion": Vu / phiVc, "cumple": Vu <= phiVc}


def momento_cara(qu, lado, ancho, c) -> float:
    """Momento último en la cara de la columna (voladizo con carga uniforme)."""
    l = (lado - c) / 2
    return qu * ancho * l ** 2 / 2


def acero_flexion(Mu, b, d, h, fc, fy) -> dict:
    """Área de acero requerida para Mu en una sección rectangular b x h.

    Devuelve As requerido, As mínimo, As de diseño (mm2) y la deformación
    del acero (et) para verificar que la sección sea controlada por tracción.
    """
    Rn = Mu / (PHI_FLEXION * b * d ** 2) / MPA_A_KPA  # MPa
    disc = 1 - 2 * Rn / (0.85 * fc)
    if disc < 0:
        return {"cumple": False, "motivo": "La sección no resiste el momento: aumentar h"}
    rho = 0.85 * fc / fy * (1 - math.sqrt(disc))
    As_req = rho * b * d * 1e6
    rho_min = max(0.0014, 0.0018 * 420 / fy)
    As_min = rho_min * b * h * 1e6
    As = max(As_req, As_min)

    a = As * fy / (0.85 * fc * b * 1e3)  # mm
    c = a / beta1(fc)
    et = 0.003 * (d * 1e3 - c) / c
    ok = et >= 0.005
    return {"Mu": Mu, "As_req": As_req, "As_min": As_min, "As": As, "rho": rho,
            "et": et, "cumple": ok,
            "motivo": "" if ok else "Sección no controlada por tracción: aumentar h"}


def fraccion_banda_central(B: float, L: float) -> float:
    """Fracción del acero de la dirección corta que va en la banda central (C.15.4.4.2)."""
    beta = max(B, L) / min(B, L)
    return 2 / (beta + 1)
