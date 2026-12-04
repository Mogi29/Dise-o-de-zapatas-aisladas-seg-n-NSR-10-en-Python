"""Potencial de licuación con el SPT: procedimiento simplificado de Seed e
Idriss en la versión del NCEER (Youd et al., 2001).

La NSR-10 (H.7.4.5) pide evaluar el potencial de licuación con métodos
determinísticos o probabilísticos reconocidos internacionalmente, con la
aceleración máxima del terreno amax, la magnitud Mw y la resistencia a la
penetración. Este es el método determinístico más usado.

Solicitación (relación de esfuerzo cíclico):
    CSR = 0.65 (amax / g) (sigma_v / sigma'_v) rd
    rd (Liao y Whitman, 1986):  1 - 0.00765 z            z <= 9.15 m
                                1.174 - 0.0267 z         9.15 < z <= 23 m
                                0.744 - 0.008 z          23 < z <= 30 m
                                0.5                      z > 30 m
Resistencia (relación de resistencia cíclica):
    (N1)60cs = alfa + beta (N1)60, por el contenido de finos FC [%]:
        FC <= 5:       alfa = 0,                      beta = 1
        5 < FC < 35:   alfa = exp(1.76 - 190 / FC²),  beta = 0.99 + FC^1.5 / 1000
        FC >= 35:      alfa = 5,                      beta = 1.2
    CRR7.5 = 1 / (34 - N) + N / 135 + 50 / (10 N + 45)² - 1 / 200,  N = (N1)60cs < 30
    (con (N1)60cs >= 30 la arena es demasiado densa para licuarse)
    MSF = 10^2.24 / Mw^2.56  (Idriss, el límite inferior recomendado)
    Ksigma = (sigma'_v / pa)^(f - 1) <= 1, solo si sigma'_v > pa
    (Hynes y Olsen; f = 0.7 a 0.8 con Dr de 40 a 60 %, 0.6 a 0.7 con Dr de 60 a 80 %)
Factor de seguridad:
    FS = CRR7.5 MSF Ksigma / CSR

Tamizado inicial de la NSR-10 (H.10.2.2.2): se puede suponer que no hay
amenaza de licuación si (N1)60 >= 30 bajo el nivel freático o si el nivel
freático está a 15 m o más bajo la superficie (o a 10 m bajo el cimiento
más profundo). Los suelos cohesivos (phi = 0 y c > 0) no se evalúan con
este método: la NSR-10 pide revisarlos con el IP, wn y LL (H.7.4.5).

Referencia: Youd, T. L. et al. (2001), "Liquefaction resistance of soils:
summary report from the 1996 NCEER and 1998 NCEER/NSF workshops", Journal
of Geotechnical and Geoenvironmental Engineering, 127(10).

Limitaciones: terreno plano (sin factor Kalpha por talud), sin
asentamiento ni corrimiento lateral después de la licuación.
Unidades: m, kPa; amax como fracción de g; FC en %.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional, Sequence, Union

from ..ensayos.spt import PA, SondeoSPT

N_DENSO = 30.0  # (N1)60cs a partir del cual la arena no se licúa (Youd et al., 2001)
NF_SIN_AMENAZA = 15.0  # NSR-10 H.10.2.2.2 (d) [m]


def factor_rd(z: float) -> float:
    """Factor de reducción del esfuerzo cortante con la profundidad (Liao y Whitman)."""
    if z < 0:
        raise ValueError("La profundidad no puede ser negativa")
    if z <= 9.15:
        return 1 - 0.00765 * z
    if z <= 23:
        return 1.174 - 0.0267 * z
    if z <= 30:
        return 0.744 - 0.008 * z
    return 0.5


def csr(amax: float, sigma: float, sigma_ef: float, z: float) -> float:
    """Relación de esfuerzo cíclico CSR inducida por el sismo."""
    return 0.65 * amax * sigma / sigma_ef * factor_rd(z)


def correccion_finos(N1_60: float, FC: float) -> float:
    """(N1)60cs: (N1)60 equivalente de arena limpia según el contenido de finos FC [%]."""
    if not 0 <= FC <= 100:
        raise ValueError("El contenido de finos FC debe estar entre 0 y 100 %")
    if FC <= 5:
        alfa, beta = 0.0, 1.0
    elif FC < 35:
        alfa, beta = math.exp(1.76 - 190 / FC ** 2), 0.99 + FC ** 1.5 / 1000
    else:
        alfa, beta = 5.0, 1.2
    return alfa + beta * N1_60


def crr_75(N1_60cs: float) -> Optional[float]:
    """Resistencia cíclica para Mw = 7.5. None si (N1)60cs >= 30 (no se licúa)."""
    if N1_60cs >= N_DENSO:
        return None
    N = max(N1_60cs, 0.0)
    return 1 / (34 - N) + N / 135 + 50 / (10 * N + 45) ** 2 - 1 / 200


def factor_magnitud(Mw: float) -> float:
    """Factor de escala por magnitud MSF (Idriss)."""
    if not 5 <= Mw <= 9:
        raise ValueError("La magnitud Mw debe estar entre 5 y 9")
    return 10 ** 2.24 / Mw ** 2.56


def factor_k_sigma(sigma_ef: float, f: float = 0.7) -> float:
    """Corrección por sobrecarga Ksigma (Hynes y Olsen), no mayor que 1."""
    if not 0.6 <= f <= 0.8:
        raise ValueError("El exponente f debe estar entre 0.6 y 0.8")
    if sigma_ef <= PA:
        return 1.0
    return (sigma_ef / PA) ** (f - 1)


@dataclass
class ResultadoLicuacion:
    amax: float
    Mw: float
    MSF: float
    FS_min: float
    filas: list[dict]
    avisos: list[str] = field(default_factory=list)

    @property
    def licuables(self) -> list[dict]:
        """Ensayos con FS menor que FS_min."""
        return [f for f in self.filas if f["FS"] is not None and f["FS"] < self.FS_min]

    @property
    def cumple(self) -> bool:
        return not self.licuables

    def resumen(self) -> str:
        lineas = [f"POTENCIAL DE LICUACIÓN (Youd et al., 2001): amax = {self.amax:g} g, Mw = {self.Mw:g}, "
                  f"MSF = {self.MSF:.3f}, FS mínimo = {self.FS_min:g}",
                  f"{'z [m]':>6} {'sigma':>7} {'sigma_ef':>8} {'rd':>5} {'CSR':>6} {'(N1)60':>7} {'FC':>4} "
                  f"{'(N1)60cs':>8} {'CRR7.5':>7} {'Ks':>5} {'FS':>6}  Estado"]
        for f in self.filas:
            def num(clave, formato):
                return format(f[clave], formato) if f[clave] is not None else "-".rjust(len(format(0, formato)))
            lineas.append(f"{f['z']:6.2f} {f['sigma']:7.1f} {f['sigma_ef']:8.1f} {num('rd', '5.3f')} "
                          f"{num('CSR', '6.3f')} {f['N1_60']:7.1f} {f['FC']:4.0f} {num('N1_60cs', '8.1f')} "
                          f"{num('CRR75', '7.3f')} {num('Ksigma', '5.3f')} {num('FS', '6.2f')}  {f['estado']}")
        lineas.append("NO HAY LICUACIÓN" if self.cumple else
                      f"LICÚA EN {len(self.licuables)} ENSAYO(S): z = "
                      + ", ".join(f"{f['z']:g}" for f in self.licuables) + " m")
        lineas += [f"Aviso: {a}" for a in self.avisos]
        return "\n".join(lineas)


def evaluar_licuacion(sondeo: SondeoSPT, amax: float, Mw: float = 7.5,
                      finos: Union[float, Sequence[float]] = 0.0, f_k_sigma: float = 0.7,
                      FS_min: float = 1.0) -> ResultadoLicuacion:
    """Factor de seguridad contra la licuación en cada ensayo del sondeo.

    amax: aceleración máxima en la superficie, como fracción de g (por
        ejemplo de la microzonificación o de un estudio de respuesta de
        sitio, NSR-10 H.7.4.5).
    finos: contenido de finos FC [%], uno para todo el sondeo o uno por
        ensayo en el orden de profundidad de sondeo.tabla().
    FS_min: FS por debajo del cual se considera que el ensayo se licúa.
    """
    if not 0 < amax <= 2:
        raise ValueError("amax debe estar entre 0 y 2 g")
    if FS_min <= 0:
        raise ValueError("El FS mínimo debe ser mayor que cero")
    tabla = sondeo.tabla()
    lista_finos = [finos] * len(tabla) if isinstance(finos, (int, float)) else list(finos)
    if len(lista_finos) != len(tabla):
        raise ValueError("Debe dar un contenido de finos por ensayo")
    perfil = sondeo.perfil
    nf = perfil.nivel_freatico
    MSF = factor_magnitud(Mw)

    filas = []
    for t, FC in zip(tabla, lista_finos):
        z = t["z"]
        fila = {"z": z, "N": t["N"], "sigma": perfil.esfuerzo_total(z), "sigma_ef": t["sigma_ef"],
                "N1_60": t["N1_60"], "FC": FC, "rd": None, "CSR": None, "N1_60cs": None, "CRR75": None,
                "Ksigma": None, "FS": None}
        estrato = perfil.estrato_en(z)
        N1cs = correccion_finos(t["N1_60"], FC)
        if nf is None or z <= nf:
            fila["estado"] = "sobre el nivel freático"
        elif estrato.phi == 0 and estrato.c > 0:
            fila["estado"] = "suelo cohesivo: revisar con IP, wn y LL"
        elif N1cs >= N_DENSO:
            fila.update(N1_60cs=N1cs, estado="denso, (N1)60cs >= 30: no se licúa")
        else:
            fila["rd"] = factor_rd(z)
            fila["CSR"] = csr(amax, fila["sigma"], t["sigma_ef"], z)
            fila["N1_60cs"] = N1cs
            fila["CRR75"] = crr_75(N1cs)
            fila["Ksigma"] = factor_k_sigma(t["sigma_ef"], f_k_sigma)
            fila["FS"] = fila["CRR75"] * MSF * fila["Ksigma"] / fila["CSR"]
            fila["estado"] = "licúa" if fila["FS"] < FS_min else "no licúa"
        filas.append(fila)

    avisos = []
    if nf is None or nf >= NF_SIN_AMENAZA:
        avisos.append("El nivel freático está a 15 m o más bajo la superficie: según la NSR-10 (H.10.2.2.2 d) "
                      "se puede suponer que no hay amenaza de licuación, si no sube con las lluvias.")
    if any(f["z"] > 20 and f["FS"] is not None for f in filas):
        avisos.append("El método simplificado tiene poca base de datos por debajo de unos 15 a 20 m de "
                      "profundidad: tomar con cautela los resultados profundos.")
    return ResultadoLicuacion(amax=amax, Mw=Mw, MSF=MSF, FS_min=FS_min, filas=filas, avisos=avisos)
