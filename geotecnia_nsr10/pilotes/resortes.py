"""Grupo de pilotes con dado rígido por el método de resortes (plano x-z).

Cada pilote es una viga sobre resortes de Winkler (lateral.py) más un
resorte axial kv [kN/m]. De la viga se obtiene la rigidez de la cabeza
2 x 2 para (desplazamiento y, giro phi), invirtiendo la flexibilidad que dan
cargas unitarias H = 1 y M = 1 con la cabeza libre. phi es el giro conjugado
del momento M de Das (phi = -dy/dz). Con la cabeza articulada al dado solo
queda la rigidez lateral 1 / y(H = 1).

El dado es rígido, con tres grados de libertad: u (horizontal, +x), w
(vertical, hacia abajo) y omega (giro que baja el lado +x). La cabeza del
pilote en x_i se mueve y = u, phi = omega (la rotación rígida inclina el eje
del pilote) y s = w + omega x_i. Ensamblando
    K = suma [k_lateral en (u, omega)] + suma [kv en (w + omega x_i)]
y resolviendo K d = (H, V, M) se obtienen la fuerza axial N_i = kv s_i, la
fuerza horizontal H_i y el momento M_i en la cabeza de cada pilote; con H_i
y M_i se recalcula la viga para el momento máximo a lo largo del pilote.

M es positivo si baja el lado +x (el sentido de Mx en las zapatas y en
cargas_en_pilotes). Sin carga horizontal, con kv iguales y cabezas
articuladas, N_i = V/n + M x_i / suma x² (dado rígido); con cabezas
empotradas los momentos en las cabezas toman parte de M
(suma N_i x_i + suma M_i = M). Unidades: m, kN, kN·m.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .geometria import Pilote
from .lateral import analisis_lateral


def rigidez_cabeza(pilote: Pilote, nh: Optional[float] = None, kh: Optional[float] = None,
                   k: Optional[Callable[[float], float]] = None, union: str = "empotrada") -> list[list[float]]:
    """Rigidez 2 x 2 de la cabeza para (y, phi) [kN/m, kN, kN·m/rad]."""
    if union not in ("empotrada", "articulada"):
        raise ValueError("La unión con el dado debe ser 'empotrada' o 'articulada'")
    rH = analisis_lateral(pilote, 1.0, 0.0, nh=nh, kh=kh, k=k)
    if union == "articulada":
        return [[1 / rH.y_cabeza, 0.0], [0.0, 0.0]]
    rM = analisis_lateral(pilote, 0.0, 1.0, nh=nh, kh=kh, k=k)
    c11, c12 = rH.y_cabeza, rM.y_cabeza
    c21, c22 = -rH.theta_cabeza, -rM.theta_cabeza
    det = c11 * c22 - c12 * c21
    return [[c22 / det, -c12 / det], [-c21 / det, c11 / det]]


def _resolver_3x3(A, b):
    """Eliminación de Gauss con pivoteo parcial."""
    A = [fila[:] + [bi] for fila, bi in zip(A, b)]
    for i in range(3):
        p = max(range(i, 3), key=lambda r: abs(A[r][i]))
        if abs(A[p][i]) < 1e-12:
            raise ValueError("El dado es inestable: revise que haya rigidez lateral y al menos dos pilotes "
                             "separados para resistir el momento.")
        A[i], A[p] = A[p], A[i]
        for r in range(i + 1, 3):
            f = A[r][i] / A[i][i]
            for c in range(i, 4):
                A[r][c] -= f * A[i][c]
    x = [0.0] * 3
    for i in (2, 1, 0):
        x[i] = (A[i][3] - sum(A[i][c] * x[c] for c in range(i + 1, 3))) / A[i][i]
    return x


@dataclass
class ResultadoResortes:
    u: float
    w: float
    omega: float
    pilotes: list[dict]  # x, N, H, M (cabeza), M_max y su profundidad
    union: str

    def resumen(self) -> str:
        l = ["GRUPO DE PILOTES: MÉTODO DE RESORTES (dado rígido, plano x-z)",
             f"Unión pilote-dado: {self.union}",
             f"Desplazamiento horizontal del dado u = {self.u * 1000:.2f} mm",
             f"Asentamiento del dado en el centro w = {self.w * 1000:.2f} mm",
             f"Giro del dado = {self.omega * 1000:.3f} mrad",
             f"{'x [m]':>7} {'N [kN]':>9} {'H [kN]':>8} {'M cab. [kN·m]':>14} {'M máx [kN·m]':>13} {'z [m]':>6}"]
        for p in self.pilotes:
            l.append(f"{p['x']:7.2f} {p['N']:9.1f} {p['H']:8.1f} {p['M']:14.1f} {p['M_max']:13.1f} "
                     f"{p['z_M_max']:6.2f}")
        return "\n".join(l)


def grupo_resortes(pilote: Pilote, xs: list[float], kv: float, V: float, H: float = 0.0, M: float = 0.0,
                   nh: Optional[float] = None, kh: Optional[float] = None,
                   k: Optional[Callable[[float], float]] = None, union: str = "empotrada") -> ResultadoResortes:
    """Dado rígido sobre pilotes iguales en las abscisas xs [m], medidas desde
    el punto donde actúan V, H y M. kv: rigidez axial de cada pilote [kN/m]
    (por ejemplo Q / asentamiento del pilote con esa Q)."""
    if len(xs) < 2:
        raise ValueError("El grupo necesita al menos dos pilotes")
    if kv <= 0:
        raise ValueError("La rigidez axial kv debe ser mayor que cero")
    Kl = rigidez_cabeza(pilote, nh, kh, k, union)
    K = [[0.0] * 3 for _ in range(3)]  # orden (u, w, omega)
    for x in xs:
        K[0][0] += Kl[0][0]
        K[0][2] += Kl[0][1]
        K[2][0] += Kl[1][0]
        K[2][2] += Kl[1][1] + kv * x * x
        K[1][1] += kv
        K[1][2] += kv * x
        K[2][1] += kv * x
    u, w, om = _resolver_3x3(K, [H, V, M])
    pilotes = []
    for x in xs:
        Hi = Kl[0][0] * u + Kl[0][1] * om
        Mi = Kl[1][0] * u + Kl[1][1] * om
        viga = analisis_lateral(pilote, Hi, Mi, nh=nh, kh=kh, k=k)
        Mmax, zM = max(zip(viga.momento, viga.z), key=lambda t: abs(t[0]))
        pilotes.append({"x": x, "N": kv * (w + om * x), "H": Hi, "M": Mi, "M_max": Mmax, "z_M_max": zM})
    return ResultadoResortes(u, w, om, pilotes, union)
