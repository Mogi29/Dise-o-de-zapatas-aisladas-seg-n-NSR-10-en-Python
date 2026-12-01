"""Ensayo de penetración estándar (SPT): correcciones y correlaciones.

Correcciones (Skempton, 1986):
    N60 = N * (Er / 60) * eta_B * eta_S * eta_R
- Er: eficiencia de energía del martillo en % (60 es la referencia).
- eta_B: diámetro de la perforación (60-120 mm: 1.00; 150 mm: 1.05; 200 mm: 1.15).
- eta_S: muestreador (estándar: 1.00; sin camisa: 1.20 en arenas densas, 1.10 en sueltas).
- eta_R: longitud de barras (< 4 m: 0.75; 4-6 m: 0.85; 6-10 m: 0.95; >= 10 m: 1.00).

Corrección por esfuerzo de confinamiento (Liao y Whitman, 1986):
    (N1)60 = CN * N60,  CN = (pa / sigma'_v)^0.5 <= CN_max
con pa = 100 kPa y CN_max = 1.7 (Youd et al., 2001).

Correlaciones:
- Ángulo de fricción de arenas: phi = sqrt(20 (N1)60) + 20  (Hatanaka y Uchida, 1996).
- Densidad relativa de arenas normalmente consolidadas: Dr = sqrt((N1)60 / 60)  (Skempton, 1986).
- Resistencia no drenada de arcillas: su = K * N60, K ~ 4.4 kPa (Stroud, 1974; rango 3.5 a 6.5).
- Módulo de elasticidad de arenas: Es = alpha * pa * N60  (Kulhawy y Mayne, 1990), con
  alpha = 5 (arenas con finos), 10 (arenas limpias NC), 15 (arenas limpias OC).

Las correlaciones son aproximadas: sirven para prediseño y para contrastar
con ensayos de laboratorio, no para reemplazarlos.

Unidades: kPa, m, grados. Dr como fracción (0 a 1).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from ..suelo import PerfilSuelo

PA = 100.0  # presión atmosférica de referencia [kPa]
CN_MAX = 1.7

ALFA_MODULO = {"finos": 5.0, "limpia_nc": 10.0, "limpia_oc": 15.0}


def factor_barras(longitud: float) -> float:
    """Factor eta_R por longitud de barras [m] (Skempton, 1986)."""
    if longitud < 0:
        raise ValueError("La longitud de barras no puede ser negativa")
    if longitud < 4:
        return 0.75
    if longitud < 6:
        return 0.85
    if longitud < 10:
        return 0.95
    return 1.0


def n60(N: float, eficiencia: float = 60.0, eta_B: float = 1.0, eta_S: float = 1.0,
        eta_R: float = 1.0) -> float:
    """N corregido a 60 % de energía."""
    if N < 0:
        raise ValueError("N no puede ser negativo")
    if not 0 < eficiencia <= 100:
        raise ValueError("La eficiencia debe estar entre 0 y 100 %")
    return N * (eficiencia / 60.0) * eta_B * eta_S * eta_R


def factor_cn(sigma_ef: float, cn_max: float = CN_MAX) -> float:
    """CN de Liao y Whitman, limitado a cn_max."""
    if sigma_ef <= 0:
        return cn_max
    return min(math.sqrt(PA / sigma_ef), cn_max)


def n1_60(N60: float, sigma_ef: float, cn_max: float = CN_MAX) -> float:
    """(N1)60: N60 normalizado a sigma'_v = 100 kPa."""
    return factor_cn(sigma_ef, cn_max) * N60


def phi_hatanaka_uchida(N1_60: float) -> float:
    """Ángulo de fricción de arenas [grados]."""
    return math.sqrt(20.0 * N1_60) + 20.0


def densidad_relativa(N1_60: float) -> float:
    """Densidad relativa de arenas NC (fracción, máximo 1)."""
    return min(math.sqrt(max(N1_60, 0.0) / 60.0), 1.0)


def su_stroud(N60: float, K: float = 4.4) -> float:
    """Resistencia no drenada de arcillas [kPa]."""
    return K * N60


def modulo_arena(N60: float, tipo: str = "limpia_nc") -> float:
    """Módulo de elasticidad de arenas [kPa]. tipo: 'finos', 'limpia_nc' o 'limpia_oc'."""
    if tipo not in ALFA_MODULO:
        raise ValueError(f"tipo debe ser uno de {list(ALFA_MODULO)}")
    return ALFA_MODULO[tipo] * PA * N60


@dataclass
class SondeoSPT:
    """Registro de un sondeo SPT sobre un perfil de suelo.

    golpes: lista de (profundidad z [m], N de campo).
    La longitud de barras se toma igual a la profundidad del ensayo más
    `altura_barras` (barra que sobresale de la boca de la perforación).
    """

    perfil: PerfilSuelo
    golpes: list[tuple[float, float]]
    eficiencia: float = 60.0
    eta_B: float = 1.0
    eta_S: float = 1.0
    altura_barras: float = 1.0
    cn_max: float = CN_MAX
    _filas: list[dict] = field(init=False, repr=False)

    def __post_init__(self):
        if not self.golpes:
            raise ValueError("El sondeo debe tener al menos un ensayo")
        self._filas = [self._fila(z, N) for z, N in sorted(self.golpes)]

    def _fila(self, z: float, N: float) -> dict:
        sigma_ef = self.perfil.esfuerzo_efectivo(z)
        eta_R = factor_barras(z + self.altura_barras)
        N60 = n60(N, self.eficiencia, self.eta_B, self.eta_S, eta_R)
        N1 = n1_60(N60, sigma_ef, self.cn_max)
        estrato = self.perfil.estrato_en(z)
        fila = {"z": z, "N": N, "estrato": estrato.nombre, "sigma_ef": sigma_ef,
                "eta_R": eta_R, "N60": N60, "CN": factor_cn(sigma_ef, self.cn_max), "N1_60": N1}
        # correlaciones según el tipo de suelo: granular si phi > 0 y c = 0
        if estrato.phi > 0 and estrato.c == 0:
            fila.update(phi=phi_hatanaka_uchida(N1), Dr=densidad_relativa(N1), su=None)
        else:
            fila.update(phi=None, Dr=None, su=su_stroud(N60))
        return fila

    def tabla(self) -> list[dict]:
        return [dict(f) for f in self._filas]

    def promedio(self, campo: str, z1: float, z2: float) -> Optional[float]:
        """Promedio aritmético de un campo (por ejemplo 'N60') entre z1 y z2,
        con los ensayos que caen en ese intervalo."""
        valores = [f[campo] for f in self._filas
                   if z1 - 1e-9 <= f["z"] <= z2 + 1e-9 and f[campo] is not None]
        return sum(valores) / len(valores) if valores else None

    def resumen(self) -> str:
        enc = (f"{'z [m]':>6} {'N':>4} {'sigma_ef':>9} {'eta_R':>6} {'N60':>6} {'CN':>5} "
               f"{'(N1)60':>7} {'phi':>5} {'Dr':>5} {'su':>6}  Estrato")
        lineas = [f"SONDEO SPT (Er = {self.eficiencia:g} %)", enc]
        for f in self._filas:
            phi = f"{f['phi']:5.1f}" if f["phi"] is not None else "    -"
            dr = f"{f['Dr']:5.2f}" if f["Dr"] is not None else "    -"
            su = f"{f['su']:6.1f}" if f["su"] is not None else "     -"
            lineas.append(f"{f['z']:6.2f} {f['N']:4.0f} {f['sigma_ef']:9.1f} {f['eta_R']:6.2f} "
                          f"{f['N60']:6.1f} {f['CN']:5.2f} {f['N1_60']:7.1f} {phi} {dr} {su}  {f['estrato']}")
        return "\n".join(lineas)
