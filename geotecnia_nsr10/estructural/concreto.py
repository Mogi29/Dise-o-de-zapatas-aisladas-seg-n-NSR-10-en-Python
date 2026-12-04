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


POSICIONES_COLUMNA = {
    # posición: (alpha_s, número de lados del perímetro crítico)
    "interna": (40, 4),
    "borde": (30, 3),
    "esquinera": (20, 2),
}


def perimetro_critico(c1, c2, d, posicion="interna"):
    """Dimensiones (b1, b2) y perímetro b0 de la sección crítica a d/2.

    - interna: la columna está rodeada de concreto en los cuatro lados.
    - borde: la cara de dimensión c1 coincide con el borde de la zapata;
      el perímetro tiene 3 lados (b1 = c1 + d, b2 = c2 + d/2).
    - esquinera: dos caras coinciden con bordes; 2 lados (c1 + d/2, c2 + d/2).
    """
    if posicion == "interna":
        b1, b2 = c1 + d, c2 + d
        return b1, b2, 2 * (b1 + b2)
    if posicion == "borde":
        b1, b2 = c1 + d, c2 + d / 2
        return b1, b2, b1 + 2 * b2
    if posicion == "esquinera":
        b1, b2 = c1 + d / 2, c2 + d / 2
        return b1, b2, b1 + b2
    raise ValueError(f"Posición desconocida: {posicion}. Use {list(POSICIONES_COLUMNA)}")


def resistencia_dos_direcciones(b0, d, fc, beta, alpha_s, lam=1.0) -> float:
    """Vc del cortante en dos direcciones (C.11.11.2.1) [kN]: la menor de
    0.17 (1 + 2/beta), 0.083 (alpha_s d/b0 + 2) y 0.33, por lam raíz(f'c) b0 d.
    beta: lado largo sobre lado corto del área cargada; alpha_s: 40, 30 o 20."""
    k = lam * math.sqrt(fc) * MPA_A_KPA * b0 * d
    return min(
        0.17 * (1 + 2 / beta) * k,
        0.083 * (alpha_s * d / b0 + 2) * k,
        0.33 * k,
    )


def resistencia_una_direccion(bw, d, fc, lam=1.0) -> float:
    """Vc del cortante como viga (C.11.2.1.1) [kN]: 0.17 lam raíz(f'c) bw d."""
    return 0.17 * lam * math.sqrt(fc) * MPA_A_KPA * bw * d


def punzonamiento(qu, B, L, c1, c2, d, fc, lam=1.0, posicion="interna") -> dict:
    """Cortante en dos direcciones alrededor de la columna (sección a d/2).

    Para columnas de borde o esquineras no incluye la transferencia de
    momento por excentricidad del cortante (C.11.11.7).
    """
    alpha_s = POSICIONES_COLUMNA[posicion][0] if posicion in POSICIONES_COLUMNA else None
    b1, b2, b0 = perimetro_critico(c1, c2, d, posicion)
    Vu = qu * (B * L - b1 * b2)
    beta = max(c1, c2) / min(c1, c2)
    Vc = resistencia_dos_direcciones(b0, d, fc, beta, alpha_s, lam)
    phiVc = PHI_CORTANTE * Vc
    return {"Vu": Vu, "Vc": Vc, "phiVc": phiVc, "b0": b0, "alpha_s": alpha_s,
            "posicion": posicion, "relacion": Vu / phiVc, "cumple": Vu <= phiVc}


def esfuerzo_punzonamiento(Vu, Mux, Muy, c1, c2, d) -> dict:
    """Esfuerzo cortante máximo [kPa] en la sección crítica de una columna
    interior con transferencia de momento por excentricidad del cortante
    (C.11.11.7.2), sumando los dos momentos en la esquina más esforzada:

        vu = Vu / (b0 d) + gamma_vx |Mux| (b1/2) / Jcx + gamma_vy |Muy| (b2/2) / Jcy

    gamma_v = 1 - gamma_f (Ec. C.11-37), gamma_f = 1 / (1 + 2/3 sqrt(b1/b2))
    (Ec. C.13-1), con b1 el lado de la sección crítica en la dirección del
    momento. Jc = d b1^3/6 + b1 d^3/6 + d b2 b1^2/2 es la propiedad de la
    sección crítica análoga al momento polar de inercia.
    Mux produce excentricidad en x (actúa sobre el lado c1).
    """
    b1, b2 = c1 + d, c2 + d
    b0 = 2 * (b1 + b2)

    def gamma_v(l1, l2):
        return 1 - 1 / (1 + 2 / 3 * math.sqrt(l1 / l2))

    def jc(l1, l2):
        return d * l1 ** 3 / 6 + l1 * d ** 3 / 6 + d * l2 * l1 ** 2 / 2
    gvx, gvy = gamma_v(b1, b2), gamma_v(b2, b1)
    Jcx, Jcy = jc(b1, b2), jc(b2, b1)
    vu = Vu / (b0 * d) + gvx * abs(Mux) * b1 / 2 / Jcx + gvy * abs(Muy) * b2 / 2 / Jcy
    return {"vu": vu, "gamma_vx": gvx, "gamma_vy": gvy, "Jcx": Jcx, "Jcy": Jcy}


def cortante_una_direccion(qu, lado, ancho, c, d, fc, lam=1.0) -> dict:
    """Cortante como viga a una distancia d de la cara de la columna.

    lado: dimensión de la zapata en la dirección analizada.
    ancho: dimensión perpendicular (ancho de la sección crítica).
    c: dimensión de la columna en la dirección analizada.
    """
    x = max(0.0, (lado - c) / 2 - d)
    Vu = qu * ancho * x
    Vc = resistencia_una_direccion(ancho, d, fc, lam)
    phiVc = PHI_CORTANTE * Vc
    return {"Vu": Vu, "Vc": Vc, "phiVc": phiVc,
            "relacion": Vu / phiVc, "cumple": Vu <= phiVc}


def momento_cara(qu, lado, ancho, c) -> float:
    """Momento último en la cara de la columna (voladizo con carga uniforme)."""
    l = (lado - c) / 2
    return qu * ancho * l ** 2 / 2


def cuantia_minima(fy: float) -> float:
    """Cuantía mínima de retracción y temperatura sobre el área bruta (C.7.12.2.1):
    0.0020 con barras Grado 280 o 350, 0.0018 con Grado 420 y 0.0018 x 420 / fy
    (no menos de 0.0014) con fy mayor que 420 MPa."""
    if fy > 420:
        return max(0.0014, 0.0018 * 420 / fy)
    return 0.0018 if fy > 350 else 0.0020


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
    rho_min = cuantia_minima(fy)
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
