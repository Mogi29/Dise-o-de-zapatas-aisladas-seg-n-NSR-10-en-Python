"""Asentamiento elástico de un pilote individual bajo la carga de servicio
(Vesić, 1977; Das, Ec. 11.72 a 11.77).

se = se1 + se2 + se3
- se1, acortamiento del fuste: (Qwp + xi Qws) L / (Ap Ep), con xi entre 0.5
  y 0.67 según cómo se reparta la fricción a lo largo del fuste.
- se2, por la carga en la punta: (qwp D / Es) (1 - mu_s^2) Iwp, con
  qwp = Qwp/Ap e Iwp = 0.85.
- se3, por la carga transmitida por el fuste:
  (Qws / (p L)) (D / Es) (1 - mu_s^2) Iws, con Iws = 2 + 0.35 raíz(L/D).

Qwp y Qws son las partes de la carga de servicio que toman la punta y el
fuste. Si no se conocen, se reparten en proporción a Qp y Qs últimas, que
carga más la punta de lo que pasa en la realidad (la fricción se moviliza
primero) y por eso da un se2 conservador.

Es y mu_s: módulo y relación de Poisson del suelo en la punta o debajo de
ella (para se2) y a lo largo del fuste (para se3).
Unidades: m, kN, kPa.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from .geometria import Pilote


@dataclass
class AsentamientoPilote:
    Qwp: float
    Qws: float
    se1: float
    se2: float
    se3: float
    xi: float
    Iwp: float
    Iws: float
    Es_punta: float
    Es_fuste: float
    mu_s: float

    @property
    def se(self) -> float:
        """Asentamiento total [m]."""
        return self.se1 + self.se2 + self.se3

    def resumen(self) -> str:
        return "\n".join([
            "ASENTAMIENTO ELÁSTICO (Vesić)",
            f"Carga en la punta Qwp = {self.Qwp:.1f} kN, por el fuste Qws = {self.Qws:.1f} kN",
            f"se1 (acortamiento del pilote, xi = {self.xi:g}) = {self.se1 * 1000:.2f} mm",
            f"se2 (carga en la punta, Iwp = {self.Iwp:g}, Es = {self.Es_punta:.0f} kPa) = "
            f"{self.se2 * 1000:.2f} mm",
            f"se3 (carga por el fuste, Iws = {self.Iws:.2f}, Es = {self.Es_fuste:.0f} kPa) = "
            f"{self.se3 * 1000:.2f} mm",
            f"se = {self.se * 1000:.2f} mm (mu_s = {self.mu_s:g})",
        ])


def repartir_carga(Q: float, Qp: float, Qs: float) -> tuple[float, float]:
    """Reparte la carga de servicio Q entre punta y fuste en proporción a
    las resistencias últimas. Devuelve (Qwp, Qws)."""
    if Qp + Qs <= 0:
        raise ValueError("La capacidad última del pilote debe ser mayor que cero.")
    return Q * Qp / (Qp + Qs), Q * Qs / (Qp + Qs)


def asentamiento_pilote(pilote: Pilote, Qwp: float, Qws: float, Es: float, mu_s: float = 0.3,
                        xi: float = 0.6, Iwp: float = 0.85,
                        Es_fuste: Optional[float] = None) -> AsentamientoPilote:
    """Asentamiento elástico de Vesić. Es: módulo del suelo en la punta
    [kPa]; Es_fuste: módulo a lo largo del fuste (si no se da, Es)."""
    if Qwp < 0 or Qws < 0:
        raise ValueError("Las cargas de servicio no pueden ser negativas.")
    if Es <= 0 or (Es_fuste is not None and Es_fuste <= 0):
        raise ValueError("El módulo del suelo debe ser mayor que cero.")
    if not 0 <= mu_s < 0.5:
        raise ValueError("La relación de Poisson debe estar entre 0 y 0.5.")
    if not 0 < xi <= 1:
        raise ValueError("xi debe estar entre 0 y 1 (Das: 0.5 a 0.67).")
    Es_f = Es_fuste if Es_fuste is not None else Es
    L, D = pilote.L, pilote.D
    se1 = (Qwp + xi * Qws) * L / (pilote.Ap * pilote.Ep)
    se2 = (Qwp / pilote.Ap) * D / Es * (1 - mu_s ** 2) * Iwp
    Iws = 2 + 0.35 * math.sqrt(L / D)
    se3 = Qws / (pilote.p * L) * D / Es_f * (1 - mu_s ** 2) * Iws
    return AsentamientoPilote(Qwp=Qwp, Qws=Qws, se1=se1, se2=se2, se3=se3, xi=xi, Iwp=Iwp, Iws=Iws,
                              Es_punta=Es, Es_fuste=Es_f, mu_s=mu_s)
