"""Capacidad portante de cimentaciones superficiales.

Ecuación general de capacidad portante (Meyerhof, 1963) con:
- Factores de capacidad: Nq (Prandtl-Reissner), Nc (Prandtl), Ngamma (Vesić, 1973)
- Factores de forma: De Beer (1970)
- Factores de profundidad: Hansen (1970)

Referencia: Das, B. M. "Principios de ingeniería de cimentaciones", cap. 3.

Con un perfil de suelo (capacidad_portante_perfil) se tiene en cuenta el
nivel freático y los estratos, generalizando los tres casos de Das:
- Sobrecarga: q = sigma'_v(Df), esfuerzo efectivo al nivel de desplante.
- Peso unitario del término de Ngamma: promedio efectivo en la zona de
  falla, de Df a Df + B:  gamma_eq = [sigma'_v(Df + B) - sigma'_v(Df)] / B.
  Con el NF sobre la base da gamma' (caso I); con el NF a una distancia d
  bajo la base da gamma' + (d/B)(gamma - gamma') (caso II); con d >= B da
  gamma (caso III).

Unidades: kN, m, kPa, grados.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..suelo import PerfilSuelo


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


def factores_inclinacion(phi: float, psi: float) -> tuple[float, float, float]:
    """Factores de inclinación de la carga (Meyerhof), con psi el ángulo de la
    resultante respecto a la vertical en grados:
        Fci = Fqi = (1 - psi/90)²,   Fgi = (1 - psi/phi)²  (cero si psi >= phi)."""
    psi = abs(psi)
    Fci = Fqi = (1 - psi / 90) ** 2
    Fgi = 0.0 if phi <= 0 or psi >= phi else (1 - psi / phi) ** 2
    return Fci, Fqi, Fgi


def capacidad_franja_inclinada(c: float, phi: float, gamma: float, q: float, B: float,
                               Df: float, psi: float) -> dict:
    """Capacidad portante última de una cimentación corrida (factores de forma
    iguales a 1) con carga inclinada psi grados respecto a la vertical:
        qu = c Nc Fcd Fci + q Nq Fqd Fqi + 1/2 gamma B Ng Fgd Fgi
    B es el ancho efectivo (B' = B - 2e si la carga es excéntrica) y los
    factores de profundidad se calculan con Df / B. Es la ecuación que usa
    Das para la base de los muros de contención."""
    if B <= 0:
        return {"qu": 0.0, "Nc": 0.0, "Nq": 0.0, "Ngamma": 0.0, "Fcd": 0.0, "Fqd": 0.0,
                "Fgd": 0.0, "Fci": 0.0, "Fqi": 0.0, "Fgi": 0.0}
    Nc, Nq, Ng = factores_capacidad(phi)
    Fcd, Fqd, Fgd = factores_profundidad(phi, Df, B, Nc)
    Fci, Fqi, Fgi = factores_inclinacion(phi, psi)
    qu = c * Nc * Fcd * Fci + q * Nq * Fqd * Fqi + 0.5 * gamma * B * Ng * Fgd * Fgi
    return {"qu": qu, "Nc": Nc, "Nq": Nq, "Ngamma": Ng, "Fcd": Fcd, "Fqd": Fqd, "Fgd": Fgd,
            "Fci": Fci, "Fqi": Fqi, "Fgi": Fgi}


def _ecuacion_general(c: float, phi: float, q: float, gamma_eq: float,
                      B: float, L: float, Df: float, FS: float) -> dict:
    """Ecuación general de Meyerhof con la sobrecarga q y el peso unitario
    gamma_eq del término de Ngamma ya definidos."""
    if B <= 0 or L <= 0 or Df < 0:
        raise ValueError("Dimensiones inválidas")
    Bm = min(B, L)
    Nc, Nq, Ng = factores_capacidad(phi)
    Fcs, Fqs, Fgs = factores_forma(phi, B, L, Nc, Nq)
    Fcd, Fqd, Fgd = factores_profundidad(phi, Df, Bm, Nc)

    qu = (
        c * Nc * Fcs * Fcd
        + q * Nq * Fqs * Fqd
        + 0.5 * gamma_eq * Bm * Ng * Fgs * Fgd
    )
    return {
        "qu": qu,
        "q_adm": qu / FS,
        "FS": FS,
        "q": q, "gamma_eq": gamma_eq,
        "Nc": Nc, "Nq": Nq, "Ngamma": Ng,
        "Fcs": Fcs, "Fqs": Fqs, "Fgs": Fgs,
        "Fcd": Fcd, "Fqd": Fqd, "Fgd": Fgd,
    }


def capacidad_portante(suelo: ParametrosSuelo, B: float, L: float, Df: float) -> dict:
    """Capacidad portante última y admisible (bruta) de una zapata rectangular.

    Suelo homogéneo, carga vertical centrada, nivel freático profundo, sin
    inclinación. Devuelve un diccionario con qu, q_adm y los factores usados.
    """
    return _ecuacion_general(suelo.c, suelo.phi, suelo.gamma * Df, suelo.gamma,
                             B, L, Df, suelo.FS)


def capacidad_portante_perfil(perfil: PerfilSuelo, B: float, L: float, Df: float,
                              FS: float = 3.0) -> dict:
    """Capacidad portante a partir de un perfil de suelo con nivel freático.

    c y phi son los del estrato en el nivel de desplante. La sobrecarga es
    el esfuerzo efectivo en Df y el peso unitario del término de Ngamma es
    el promedio efectivo entre Df y Df + B (ver el encabezado del módulo).
    El perfil debe llegar al menos hasta Df + B.

    Además de lo que devuelve capacidad_portante, incluye `caso_nf`
    (descripción del caso de nivel freático), `estrato` y `avisos`.
    """
    if B <= 0 or L <= 0 or Df < 0:
        raise ValueError("Dimensiones inválidas")
    Bm = min(B, L)
    fondo = Df + Bm
    if fondo > perfil.profundidad_total + 1e-9:
        raise ValueError(
            f"El perfil llega a {perfil.profundidad_total:.2f} m y debe llegar al menos "
            f"hasta Df + B = {fondo:.2f} m (zona de falla bajo la zapata)."
        )
    estrato = perfil.estrato_en(Df)
    q = perfil.esfuerzo_efectivo(Df)
    gamma_eq = (perfil.esfuerzo_efectivo(fondo) - q) / Bm

    nf = perfil.nivel_freatico
    if nf is None:
        caso = "sin nivel freático en el perfil (caso III)"
    elif nf >= fondo:
        caso = "sin efecto: NF a más de B bajo la base (caso III)"
    elif nf <= Df:
        caso = "NF sobre el nivel de desplante (caso I)"
    else:
        caso = f"NF a {nf - Df:.2f} m bajo la base, menos que B (caso II)"

    avisos = []
    fronteras, z = [], 0.0
    for e in perfil.estratos[:-1]:
        z += e.espesor
        fronteras.append(z)
    if any(Df + 1e-9 < z < fondo - 1e-9 for z in fronteras):
        avisos.append(
            "Hay un cambio de estrato entre Df y Df + B: se usaron c y phi del estrato "
            "de apoyo. Para suelos estratificados revisar con Meyerhof y Hanna."
        )

    r = _ecuacion_general(estrato.c, estrato.phi, q, gamma_eq, B, L, Df, FS)
    r.update({"caso_nf": caso, "estrato": estrato.nombre, "avisos": avisos})
    return r
