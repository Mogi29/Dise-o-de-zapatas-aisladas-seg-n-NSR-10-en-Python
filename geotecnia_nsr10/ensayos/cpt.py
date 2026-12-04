"""Ensayo de penetración de cono (CPT / CPTu): clasificación y correlaciones.

Resistencia de punta corregida por la presión de poros detrás del cono:
    qt = qc + u2 (1 - a),   a: relación de áreas del cono (0.70 a 0.85)

Parámetros normalizados (Robertson, 2009):
    Fr  = fs / (qt - sigma_v0) * 100                 [%]
    Bq  = (u2 - u0) / (qt - sigma_v0)
    Qtn = (qt - sigma_v0) / pa * (pa / sigma'_v0)^n
    n   = 0.381 Ic + 0.05 sigma'_v0 / pa - 0.15 <= 1.0     (se itera con Ic)
    Ic  = sqrt((3.47 - log10 Qtn)^2 + (log10 Fr + 1.22)^2)

Tipo de comportamiento del suelo (SBTn) por el índice Ic (Robertson, 1990):
    zona 7 (Ic < 1.31) arena con grava a arena densa; 6 (1.31 a 2.05) arenas
    limpias a limosas; 5 (2.05 a 2.60) mezclas de arena; 4 (2.60 a 2.95)
    mezclas de limo; 3 (2.95 a 3.60) arcillas; 2 (Ic > 3.60) suelos orgánicos.
El límite Ic = 2.60 separa el comportamiento granular (drenado) del fino.

Correlaciones (aproximadas, para prediseño):
- Arcillas (Ic >= 2.60):
    su = (qt - sigma_v0) / Nkt,  Nkt ~ 14 (10 a 20; calibrar con ensayos locales)
    sigma'_p = k (qt - sigma_v0),  k ~ 0.33   ->  OCR = sigma'_p / sigma'_v0
- Arenas (Ic < 2.60):
    phi' = 17.6 + 11 log10(Qtn)       (Kulhawy y Mayne, 1990)
    Dr   = sqrt(Qtn / 350)            (arenas cuarzosas jóvenes, no cementadas)
    E'   = alfa_E (qt - sigma_v0),  alfa_E = 0.015 * 10^(0.55 Ic + 1.68)

Referencia: Robertson y Cabal, "Guide to Cone Penetration Testing".
Unidades: kPa, m, grados. Dr como fracción (0 a 1).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from ..suelo import PerfilSuelo
from .spt import PA

IC_FINOS = 2.60  # límite entre comportamiento granular y fino
ZONAS_SBT = [  # (Ic máximo, zona, descripción)
    (1.31, 7, "Arena con grava a arena densa"),
    (2.05, 6, "Arena limpia a arena limosa"),
    (2.60, 5, "Mezcla de arena: arena limosa a limo arenoso"),
    (2.95, 4, "Mezcla de limo: limo arcilloso a arcilla limosa"),
    (3.60, 3, "Arcilla: arcilla limosa a arcilla"),
    (math.inf, 2, "Suelo orgánico: turba"),
]


def qt_corregida(qc: float, u2: float = 0.0, a: float = 0.8) -> float:
    """Resistencia de punta corregida qt [kPa]."""
    if qc <= 0:
        raise ValueError("qc debe ser mayor que cero")
    if not 0 < a <= 1:
        raise ValueError("La relación de áreas a debe estar entre 0 y 1")
    return qc + u2 * (1 - a)


def indice_ic(Qtn: float, Fr: float) -> float:
    """Índice de comportamiento del suelo Ic."""
    if Qtn <= 0 or Fr <= 0:
        raise ValueError("Qtn y Fr deben ser mayores que cero")
    return math.sqrt((3.47 - math.log10(Qtn)) ** 2 + (math.log10(Fr) + 1.22) ** 2)


def normalizar(qt: float, fs: float, sigma_v: float, sigma_ef: float,
               tol: float = 1e-6, max_iter: int = 100) -> dict:
    """Qtn, Fr, Ic y el exponente n, iterando n con Ic (Robertson, 2009)."""
    neta = qt - sigma_v
    if neta <= 0:
        raise ValueError("qt debe ser mayor que el esfuerzo vertical total")
    if sigma_ef <= 0:
        raise ValueError("El esfuerzo efectivo debe ser mayor que cero")
    if fs <= 0:
        raise ValueError("fs debe ser mayor que cero")
    Fr = fs / neta * 100
    n = 1.0
    for _ in range(max_iter):
        Qtn = neta / PA * (PA / sigma_ef) ** n
        Ic = indice_ic(Qtn, Fr)
        n_nuevo = min(0.381 * Ic + 0.05 * sigma_ef / PA - 0.15, 1.0)
        if abs(n_nuevo - n) < tol:
            n = n_nuevo
            break
        n = n_nuevo
    Qtn = neta / PA * (PA / sigma_ef) ** n
    return {"Qtn": Qtn, "Fr": Fr, "Ic": indice_ic(Qtn, Fr), "n": n}


def zona_sbt(Ic: float) -> tuple[int, str]:
    """Zona SBTn (Robertson, 1990) y su descripción para un Ic."""
    for ic_max, zona, texto in ZONAS_SBT:
        if Ic < ic_max:
            return zona, texto
    return ZONAS_SBT[-1][1:]  # pragma: no cover


def su_cpt(qt: float, sigma_v: float, Nkt: float = 14.0) -> float:
    """Resistencia no drenada [kPa]."""
    if Nkt <= 0:
        raise ValueError("Nkt debe ser mayor que cero")
    return (qt - sigma_v) / Nkt


def phi_kulhawy_mayne(Qtn: float) -> float:
    """Ángulo de fricción de arenas [grados]."""
    return 17.6 + 11 * math.log10(Qtn)


def densidad_relativa_cpt(Qtn: float, Cdr: float = 350.0) -> float:
    """Densidad relativa de arenas (fracción, limitada a 1)."""
    return min(math.sqrt(Qtn / Cdr), 1.0)


def modulo_cpt(qt: float, sigma_v: float, Ic: float) -> float:
    """Módulo de Young drenado E' de arenas [kPa]."""
    return 0.015 * 10 ** (0.55 * Ic + 1.68) * (qt - sigma_v)


@dataclass
class SondeoCPT:
    """Registro de un CPT sobre un perfil de suelo.

    lecturas: lista de (z [m], qc [kPa], fs [kPa]) o (z, qc, fs, u2 [kPa]).
    a: relación de áreas del cono; Nkt y k_ocr: factores de las correlaciones
    de arcillas. El perfil da sigma_v0, u0 y sigma'_v0.
    """

    perfil: PerfilSuelo
    lecturas: list[tuple]
    a: float = 0.8
    Nkt: float = 14.0
    k_ocr: float = 0.33
    _filas: list[dict] = field(init=False, repr=False)

    def __post_init__(self):
        if not self.lecturas:
            raise ValueError("El sondeo debe tener al menos una lectura")
        self._filas = [self._fila(*lec) for lec in sorted(self.lecturas, key=lambda x: x[0])]

    def _fila(self, z: float, qc: float, fs: float, u2: float = 0.0) -> dict:
        if z <= 0:
            raise ValueError("La profundidad de cada lectura debe ser mayor que cero")
        sv, u0 = self.perfil.esfuerzo_total(z), self.perfil.presion_poros(z)
        sef = sv - u0
        qt = qt_corregida(qc, u2, self.a)
        norm = normalizar(qt, fs, sv, sef)
        zona, texto = zona_sbt(norm["Ic"])
        fila = {"z": z, "qc": qc, "fs": fs, "u2": u2, "qt": qt, "sigma_v": sv, "u0": u0, "sigma_ef": sef,
                "Bq": (u2 - u0) / (qt - sv) if u2 else None, **norm, "zona": zona, "suelo": texto,
                "phi": None, "Dr": None, "E": None, "su": None, "OCR": None}
        if norm["Ic"] < IC_FINOS:
            fila.update(phi=phi_kulhawy_mayne(norm["Qtn"]), Dr=densidad_relativa_cpt(norm["Qtn"]),
                        E=modulo_cpt(qt, sv, norm["Ic"]))
        else:
            fila.update(su=su_cpt(qt, sv, self.Nkt), OCR=max(self.k_ocr * (qt - sv) / sef, 1.0))
        return fila

    def tabla(self) -> list[dict]:
        return [dict(f) for f in self._filas]

    def promedio(self, campo: str, z1: float, z2: float) -> Optional[float]:
        """Promedio de un campo (por ejemplo 'qt' o 'su') entre z1 y z2."""
        valores = [f[campo] for f in self._filas
                   if z1 - 1e-9 <= f["z"] <= z2 + 1e-9 and f[campo] is not None]
        return sum(valores) / len(valores) if valores else None

    def resumen(self) -> str:
        enc = (f"{'z [m]':>6} {'qt':>8} {'fs':>6} {'sigma_ef':>8} {'Qtn':>7} {'Fr %':>5} {'Ic':>5} "
               f"{'zona':>4} {'phi':>5} {'Dr':>5} {'su':>6} {'OCR':>5}")
        lineas = [f"SONDEO CPT (a = {self.a:g}, Nkt = {self.Nkt:g})", enc]

        def num(v, ancho, dec):
            return f"{v:{ancho}.{dec}f}" if v is not None else " " * (ancho - 1) + "-"
        for f in self._filas:
            lineas.append(f"{f['z']:6.2f} {f['qt']:8.0f} {f['fs']:6.1f} {f['sigma_ef']:8.1f} {f['Qtn']:7.1f} "
                          f"{f['Fr']:5.2f} {f['Ic']:5.2f} {f['zona']:4d} {num(f['phi'], 5, 1)} "
                          f"{num(f['Dr'], 5, 2)} {num(f['su'], 6, 1)} {num(f['OCR'], 5, 2)}")
        return "\n".join(lineas)
