"""Asentamiento por consolidación primaria y su evolución en el tiempo.

Consolidación primaria de una capa de espesor H (Terzaghi), con
sigma'_p = OCR * sigma'_0:
- Normalmente consolidada:        S = Cc H/(1+e0) log10(sigma'_f / sigma'_0)
- Sobreconsolidada, sigma'_f <= sigma'_p:
                                  S = Cr H/(1+e0) log10(sigma'_f / sigma'_0)
- Sobreconsolidada, sigma'_f > sigma'_p:
      S = Cr H/(1+e0) log10(sigma'_p / sigma'_0) + Cc H/(1+e0) log10(sigma'_f / sigma'_p)
con sigma'_f = sigma'_0 + delta_sigma.

Bajo una zapata, cada estrato compresible (con Cc) por debajo de la base se
divide en subcapas; en el centro de cada una se calcula sigma'_0 con el
perfil y delta_sigma con Boussinesq bajo el centro de la zapata.

Zona de influencia: si se da `limite_influencia` = f (por ejemplo 0.10 o
0.20), solo cuentan las subcapas por encima de la primera profundidad donde
delta_sigma < f sigma'_0; más abajo el incremento se considera despreciable
frente al esfuerzo inicial. Sin límite se integra todo el perfil.

Tiempo (Terzaghi, drenaje vertical): t = Tv * Hdr² / cv, con
    Tv = (pi/4) U²                         para U <= 0.6
    Tv = 1.781 - 0.933 log10(100 (1 - U))  para U > 0.6
y U(Tv) con la solución en serie exacta.

Referencia: Das, capítulo de consolidación. Unidades: m, kPa, años.
"""

from __future__ import annotations

import math
from typing import Optional

from ..suelo import PerfilSuelo
from .esfuerzos import incremento_boussinesq


def asentamiento_capa(H: float, Cc: float, e0: float, sigma0: float, dsigma: float,
                      Cr: Optional[float] = None, sigma_p: Optional[float] = None) -> float:
    """Asentamiento por consolidación primaria [m] de una capa."""
    if H <= 0 or sigma0 <= 0 or e0 <= 0:
        raise ValueError("H, sigma'_0 y e0 deben ser mayores que cero")
    if dsigma <= 0:
        return 0.0
    sf = sigma0 + dsigma
    k = H / (1 + e0)
    if sigma_p is None or sigma_p <= sigma0 * (1 + 1e-9):
        return Cc * k * math.log10(sf / sigma0)
    if Cr is None:
        raise ValueError("Un suelo sobreconsolidado necesita Cr")
    if sf <= sigma_p:
        return Cr * k * math.log10(sf / sigma0)
    return Cr * k * math.log10(sigma_p / sigma0) + Cc * k * math.log10(sf / sigma_p)


def asentamiento_consolidacion(perfil: PerfilSuelo, B: float, L: float, Df: float, q: float,
                               espesor_subcapa: float = 0.5,
                               limite_influencia: Optional[float] = None) -> dict:
    """Consolidación primaria [m] bajo el centro de una zapata con presión bruta q.

    Usa la presión neta dq = q - sigma_v(Df). Devuelve Sc, dq y las filas
    por subcapa (z, H, sigma0, dsigma, sigma_p, S, influye) y z_influencia,
    la profundidad donde termina la zona de influencia (None si no se limita
    o si no se alcanza dentro del perfil).
    """
    if limite_influencia is not None and not 0 < limite_influencia < 1:
        raise ValueError("El límite de la zona de influencia debe estar entre 0 y 1")
    dq = q - perfil.esfuerzo_total(Df)
    filas, total, z_inf = [], 0.0, None
    techo = 0.0
    for e in perfil.estratos:
        fondo = techo + e.espesor
        if e.Cc is not None and fondo > Df:
            z1 = max(techo, Df)
            n = max(1, math.ceil((fondo - z1) / espesor_subcapa - 1e-9))
            H = (fondo - z1) / n
            for i in range(n):
                zm = z1 + (i + 0.5) * H
                s0 = perfil.esfuerzo_efectivo(zm)
                ds = incremento_boussinesq(dq, B, L, zm - Df) if dq > 0 else 0.0
                sp = e.ocr * s0
                if z_inf is None and limite_influencia is not None and ds < limite_influencia * s0:
                    z_inf = zm - H / 2
                influye = z_inf is None
                S = asentamiento_capa(H, e.Cc, e.e0, s0, ds, e.Cr, sp if e.ocr > 1 else None) if influye else 0.0
                total += S
                filas.append({"z": zm, "H": H, "estrato": e.nombre, "sigma0": s0,
                              "dsigma": ds, "sigma_p": sp, "S": S, "influye": influye})
        techo = fondo
    return {"Sc": total, "dq": dq, "filas": filas, "z_influencia": z_inf}


def factor_tiempo(U: float) -> float:
    """Factor tiempo Tv para un grado de consolidación promedio U (0 a 1)."""
    if not 0 <= U < 1:
        raise ValueError("U debe estar entre 0 y 1 (sin incluir 1)")
    if U <= 0.6:
        return math.pi / 4 * U * U
    return 1.781 - 0.933 * math.log10(100 * (1 - U))


def grado_consolidacion(Tv: float, terminos: int = 100) -> float:
    """Grado de consolidación promedio U para un factor tiempo Tv (serie exacta)."""
    if Tv <= 0:
        return 0.0
    suma = 0.0
    for m in range(terminos):
        M = math.pi * (2 * m + 1) / 2
        suma += 2 / M ** 2 * math.exp(-M * M * Tv)
    return 1 - suma


def tiempo_consolidacion(U: float, Hdr: float, cv: float) -> float:
    """Tiempo [años] para alcanzar el grado de consolidación U.

    Hdr: longitud de drenaje (mitad del espesor si drena por ambas caras).
    cv: coeficiente de consolidación [m2/año].
    """
    if Hdr <= 0 or cv <= 0:
        raise ValueError("Hdr y cv deben ser mayores que cero")
    return factor_tiempo(U) * Hdr ** 2 / cv


def asentamiento_en_el_tiempo(perfil: PerfilSuelo, consolidacion: dict, Df: float, t: float,
                              drenaje_doble: bool = True) -> dict:
    """Asentamiento por consolidación [m] a los t años.

    Cada estrato compresible consolida por separado con su cv y su parte
    bajo la base: Hdr = H/2 con drenaje por ambas caras o H con una sola.
    `consolidacion` es el resultado de asentamiento_consolidacion.
    Devuelve S(t) y, por estrato, su Sc, Hdr, Tv y U.
    """
    if t < 0:
        raise ValueError("El tiempo no puede ser negativo")
    estratos, total = [], 0.0
    techo = 0.0
    for e in perfil.estratos:
        fondo = techo + e.espesor
        if e.Cc is not None and fondo > Df:
            if e.cv is None or e.cv <= 0:
                raise ValueError(f"El estrato compresible '{e.nombre}' necesita cv")
            Sc = sum(x["S"] for x in consolidacion["filas"] if techo < x["z"] < fondo)
            Hdr = (fondo - max(techo, Df)) / (2 if drenaje_doble else 1)
            Tv = e.cv * t / Hdr ** 2
            U = grado_consolidacion(Tv)
            total += U * Sc
            estratos.append({"estrato": e.nombre, "Sc": Sc, "Hdr": Hdr, "cv": e.cv, "Tv": Tv, "U": U})
        techo = fondo
    return {"S": total, "estratos": estratos}
