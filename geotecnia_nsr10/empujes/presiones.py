"""Diagrama de presión lateral activa o pasiva de Rankine sobre un perfil
de suelo con varios estratos, nivel freático y sobrecarga uniforme.

En cada profundidad z (muro vertical, relleno horizontal):
    sigma'_h = K (sigma'_v + qs) - 2 c sqrt(K)   (activo; se toma >= 0, sin tracción)
    sigma'_h = K (sigma'_v + qs) + 2 c sqrt(K)   (pasivo)
    presión total = sigma'_h + u
con K = Ka o Kp de cada estrato (Rankine).

El empuje y su punto de aplicación se obtienen integrando el diagrama
numéricamente (punto medio en tramos que respetan las fronteras de estratos
y el nivel freático). Unidades: m, kPa, kN/m.
"""

from __future__ import annotations

import math

from ..suelo import PerfilSuelo
from .coeficientes import ka_rankine, kp_rankine


def presion_lateral(perfil: PerfilSuelo, z: float, tipo: str = "activo",
                    sobrecarga: float = 0.0) -> dict:
    """Presión lateral efectiva, de poros y total [kPa] a la profundidad z."""
    if tipo not in ("activo", "pasivo"):
        raise ValueError("tipo debe ser 'activo' o 'pasivo'")
    e = perfil.estrato_en(z)
    K = ka_rankine(e.phi) if tipo == "activo" else kp_rankine(e.phi)
    sv = perfil.esfuerzo_efectivo(z) + sobrecarga
    signo = -1 if tipo == "activo" else 1
    sh = K * sv + signo * 2 * e.c * math.sqrt(K)
    sh = max(sh, 0.0)
    u = perfil.presion_poros(z)
    return {"z": z, "K": K, "sigma_h_ef": sh, "u": u, "total": sh + u}


def empuje_rankine(perfil: PerfilSuelo, H: float, tipo: str = "activo",
                   sobrecarga: float = 0.0, tramos: int = 200) -> dict:
    """Empuje lateral por metro de muro de altura H [kN/m] y su brazo desde la base [m].

    Devuelve P (total), P_suelo (efectivo), P_agua y y (altura de la
    resultante sobre la base).
    """
    if H <= 0 or H > perfil.profundidad_total + 1e-9:
        raise ValueError("H debe estar entre 0 y la profundidad del perfil")
    cortes = {0.0, H}
    z = 0.0
    for e in perfil.estratos:
        z += e.espesor
        if z < H:
            cortes.add(z)
    if perfil.nivel_freatico is not None and 0 < perfil.nivel_freatico < H:
        cortes.add(perfil.nivel_freatico)
    cortes = sorted(cortes)

    P_suelo = P_agua = momento = 0.0
    for z1, z2 in zip(cortes[:-1], cortes[1:]):
        dz = (z2 - z1) / tramos
        for i in range(tramos):
            zm = z1 + (i + 0.5) * dz
            p = presion_lateral(perfil, zm, tipo, sobrecarga)
            P_suelo += p["sigma_h_ef"] * dz
            P_agua += p["u"] * dz
            momento += p["total"] * dz * (H - zm)
    P = P_suelo + P_agua
    return {"P": P, "P_suelo": P_suelo, "P_agua": P_agua, "y": momento / P if P > 0 else 0.0}
