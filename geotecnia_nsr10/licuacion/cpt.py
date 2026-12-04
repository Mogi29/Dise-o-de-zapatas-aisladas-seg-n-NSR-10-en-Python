"""Potencial de licuación con el CPT: método de Robertson y Wride (1998), en
la versión del NCEER (Youd et al., 2001), con la normalización de Robertson
(2009) de geotecnia_nsr10.ensayos.cpt.

    Qtn,cs = Kc Qtn
    Kc = 1.0                                                         Ic <= 1.64
    Kc = -0.403 Ic^4 + 5.581 Ic^3 - 21.63 Ic^2 + 33.75 Ic - 17.88    Ic > 1.64
    CRR7.5 = 0.833 (Qtn,cs / 1000) + 0.05       Qtn,cs < 50
    CRR7.5 = 93 (Qtn,cs / 1000)^3 + 0.08        50 <= Qtn,cs < 160
    FS = CRR7.5 MSF Ksigma / CSR

CSR, MSF y Ksigma son los mismos del método con el SPT (licuacion.spt).
No se evalúan las lecturas sobre el nivel freático, las de comportamiento
fino (Ic > 2.6: la NSR-10 pide revisarlas con IP, wn y LL) ni las de arena
densa (Qtn,cs >= 160).
"""

from __future__ import annotations

from ..ensayos import SondeoCPT
from .spt import (NF_SIN_AMENAZA, ResultadoLicuacion, csr, factor_k_sigma, factor_magnitud, factor_rd)

IC_FINOS = 2.6
QTN_CS_DENSO = 160.0


def factor_kc(Ic: float) -> float:
    """Factor de corrección por finos Kc de Robertson y Wride (1998)."""
    if Ic <= 1.64:
        return 1.0
    return -0.403 * Ic ** 4 + 5.581 * Ic ** 3 - 21.63 * Ic ** 2 + 33.75 * Ic - 17.88


def crr_75_cpt(Qtn_cs: float) -> float:
    """Resistencia cíclica para Mw = 7.5 con la resistencia de punta equivalente de arena limpia."""
    if Qtn_cs < 0:
        raise ValueError("Qtn,cs no puede ser negativa")
    if Qtn_cs < 50:
        return 0.833 * Qtn_cs / 1000 + 0.05
    return 93 * (Qtn_cs / 1000) ** 3 + 0.08


class ResultadoLicuacionCPT(ResultadoLicuacion):
    """Resultado de la evaluación con el CPT (mismas propiedades que con el SPT)."""

    def resumen(self) -> str:
        lineas = [f"POTENCIAL DE LICUACIÓN CON EL CPT (Robertson y Wride, 1998): amax = {self.amax:g} g, "
                  f"Mw = {self.Mw:g}, MSF = {self.MSF:.3f}, FS mínimo = {self.FS_min:g}",
                  f"{'z [m]':>6} {'sigma':>7} {'sigma_ef':>8} {'Qtn':>7} {'Ic':>5} {'Kc':>5} {'Qtn,cs':>7} "
                  f"{'rd':>5} {'CSR':>6} {'CRR7.5':>7} {'Ks':>5} {'FS':>6}  Estado"]
        for f in self.filas:
            def num(clave, formato):
                return format(f[clave], formato) if f[clave] is not None else "-".rjust(len(format(0, formato)))
            lineas.append(f"{f['z']:6.2f} {f['sigma']:7.1f} {f['sigma_ef']:8.1f} {f['Qtn']:7.1f} {f['Ic']:5.2f} "
                          f"{num('Kc', '5.2f')} {num('Qtn_cs', '7.1f')} {num('rd', '5.3f')} {num('CSR', '6.3f')} "
                          f"{num('CRR75', '7.3f')} {num('Ksigma', '5.3f')} {num('FS', '6.2f')}  {f['estado']}")
        lineas.append("NO HAY LICUACIÓN" if self.cumple else
                      f"LICÚA EN {len(self.licuables)} LECTURA(S): z = "
                      + ", ".join(f"{f['z']:g}" for f in self.licuables) + " m")
        lineas += [f"Aviso: {a}" for a in self.avisos]
        return "\n".join(lineas)


def evaluar_licuacion_cpt(sondeo: SondeoCPT, amax: float, Mw: float = 7.5, f_k_sigma: float = 0.7,
                          FS_min: float = 1.0) -> ResultadoLicuacionCPT:
    """Factor de seguridad contra la licuación en cada lectura del CPT.

    amax: aceleración máxima en la superficie como fracción de g (NSR-10 H.7.4.5).
    """
    if not 0 < amax <= 2:
        raise ValueError("amax debe estar entre 0 y 2 g")
    if FS_min <= 0:
        raise ValueError("El FS mínimo debe ser mayor que cero")
    nf = sondeo.perfil.nivel_freatico
    MSF = factor_magnitud(Mw)
    filas = []
    for t in sondeo.tabla():
        z = t["z"]
        fila = {"z": z, "qt": t["qt"], "sigma": t["sigma_v"], "sigma_ef": t["sigma_ef"], "Qtn": t["Qtn"],
                "Fr": t["Fr"], "Ic": t["Ic"], "Kc": None, "Qtn_cs": None, "rd": None, "CSR": None,
                "CRR75": None, "Ksigma": None, "FS": None}
        if nf is None or z <= nf:
            fila["estado"] = "sobre el nivel freático"
        elif t["Ic"] > IC_FINOS:
            fila["estado"] = "comportamiento fino (Ic > 2.6): revisar con IP, wn y LL"
        else:
            fila["Kc"] = factor_kc(t["Ic"])
            fila["Qtn_cs"] = fila["Kc"] * t["Qtn"]
            if fila["Qtn_cs"] >= QTN_CS_DENSO:
                fila["estado"] = "denso, Qtn,cs >= 160: no se licúa"
            else:
                fila["rd"] = factor_rd(z)
                fila["CSR"] = csr(amax, t["sigma_v"], t["sigma_ef"], z)
                fila["CRR75"] = crr_75_cpt(fila["Qtn_cs"])
                fila["Ksigma"] = factor_k_sigma(t["sigma_ef"], f_k_sigma)
                fila["FS"] = fila["CRR75"] * MSF * fila["Ksigma"] / fila["CSR"]
                fila["estado"] = "licúa" if fila["FS"] < FS_min else "no licúa"
        filas.append(fila)

    avisos = []
    if nf is None or nf >= NF_SIN_AMENAZA:
        avisos.append("El nivel freático está a 15 m o más bajo la superficie: según la NSR-10 (H.10.2.2.2 d) "
                      "se puede suponer que no hay amenaza de licuación, si no sube con las lluvias.")
    if any(2.4 < f["Ic"] <= IC_FINOS and f["FS"] is not None for f in filas):
        avisos.append("Hay lecturas con Ic entre 2.4 y 2.6: Robertson y Wride recomiendan confirmar con muestras "
                      "si el suelo es licuable (Kc es muy sensible en ese rango).")
    if any(f["z"] > 20 and f["FS"] is not None for f in filas):
        avisos.append("El método simplificado tiene poca base de datos por debajo de unos 15 a 20 m de "
                      "profundidad: tomar con cautela los resultados profundos.")
    return ResultadoLicuacionCPT(amax=amax, Mw=Mw, MSF=MSF, FS_min=FS_min, filas=filas, avisos=avisos)
