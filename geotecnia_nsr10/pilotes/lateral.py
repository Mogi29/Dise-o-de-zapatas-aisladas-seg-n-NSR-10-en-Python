"""Pilote con carga lateral: viga sobre resortes de Winkler.

El suelo se reemplaza por resortes independientes: la reacción por unidad
de longitud del pilote es p = k(z) y (Das, Ec. 11.80 a 11.84). Dos modelos
para k [kN/m2]:
- "nh": k = nh z, que crece con la profundidad (suelos granulares y
  arcillas normalmente consolidadas; Das, Ec. 11.81 y Tabla 11.15).
- "kh": k = kh D constante con la profundidad (arcillas preconsolidadas),
  con kh el módulo de reacción horizontal [kN/m3] y D el ancho del pilote.

La ecuación EI y'''' + k y = 0 se resuelve con elementos finitos de viga
(polinomios cúbicos de Hermite) y la rigidez de los resortes integrada con
4 puntos de Gauss, lo que es exacto para k lineal en cada elemento. Así se
cubren pilotes cortos y largos, cabeza libre o empotrada (giro impedido,
como en un dado rígido) y estratos de distinta rigidez si se pasa k como
función.

Comprobaciones analíticas para pilotes largos:
- k = nh z: Matlock y Reese (Das, Ec. 11.85 a 11.91 y Tabla 11.14), con la
  longitud característica T = (EI/nh)^(1/5); pilote largo si L >= 5 T y
  rígido si L <= 2 T.
- k constante: viga semi-infinita sobre fundación elástica (Hetényi), con
  beta = (k / 4 EI)^(1/4).

Convención de signos (la de Das): H positiva empuja la cabeza en +y; M
positivo actúa en el mismo sentido que H (aumenta el desplazamiento de la
cabeza); el momento en el pilote es M = EI d2y/dz2 y el cortante V = dM/dz.
Unidades: m, kN, kPa. z desde la superficie del perfil hacia abajo.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Optional

from .geometria import Pilote

# Tabla 11.14 de Das (pilote largo, k = nh z): coeficientes en la cabeza (Z = 0)
AX0, ATH0, BX0, BTH0 = 2.435, -1.623, 1.623, -1.750
AM_MAX = 0.772  # máximo de Am, hacia Z = 1.4

# Tabla 11.15 de Das: nh [kN/m3]
NH_DAS = {
    "Arena seca o húmeda, suelta": (1800, 2200),
    "Arena seca o húmeda, media": (5500, 7000),
    "Arena seca o húmeda, densa": (15000, 18000),
    "Arena sumergida, suelta": (1000, 1400),
    "Arena sumergida, media": (3500, 4500),
    "Arena sumergida, densa": (9000, 12000),
}

CABEZAS = {"libre": "Libre (gira)", "empotrada": "Empotrada (no gira)"}

_GAUSS = [(-0.8611363115940526, 0.3478548451374538), (-0.3399810435848563, 0.6521451548625461),
          (0.3399810435848563, 0.6521451548625461), (0.8611363115940526, 0.3478548451374538)]


def _forma(xi: float, h: float) -> list[float]:
    """Funciones de forma de Hermite para (y1, theta1, y2, theta2)."""
    return [1 - 3 * xi ** 2 + 2 * xi ** 3, h * (xi - 2 * xi ** 2 + xi ** 3),
            3 * xi ** 2 - 2 * xi ** 3, h * (xi ** 3 - xi ** 2)]


def _matriz_elemento(EI: float, h: float, k: Callable[[float], float], z1: float) -> list[list[float]]:
    a = EI / h ** 3
    K = [[12 * a, 6 * h * a, -12 * a, 6 * h * a],
         [6 * h * a, 4 * h * h * a, -6 * h * a, 2 * h * h * a],
         [-12 * a, -6 * h * a, 12 * a, -6 * h * a],
         [6 * h * a, 2 * h * h * a, -6 * h * a, 4 * h * h * a]]
    for xg, wg in _GAUSS:
        xi = (xg + 1) / 2
        N = _forma(xi, h)
        kw = k(z1 + xi * h) * wg / 2 * h
        for i in range(4):
            for j in range(4):
                K[i][j] += kw * N[i] * N[j]
    return K


def _resolver_banda(A: list[list[float]], b: list[float], hb: int) -> list[float]:
    """Resuelve A x = b con A simétrica definida positiva guardada como banda
    superior: A[i][d] = A(i, i + d), d = 0..hb (Cholesky)."""
    n = len(b)
    R = [fila[:] for fila in A]
    for i in range(n):
        s = R[i][0] - sum(R[k][i - k] ** 2 for k in range(max(0, i - hb), i))
        if s <= 0:
            raise ValueError("El sistema no es estable: revise la rigidez del suelo (k debe ser mayor "
                             "que cero en algún tramo del pilote).")
        R[i][0] = math.sqrt(s)
        for j in range(i + 1, min(n, i + hb + 1)):
            s = R[i][j - i] - sum(R[k][i - k] * R[k][j - k] for k in range(max(0, j - hb), i))
            R[i][j - i] = s / R[i][0]
    y = [0.0] * n
    for i in range(n):
        y[i] = (b[i] - sum(R[k][i - k] * y[k] for k in range(max(0, i - hb), i))) / R[i][0]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (y[i] - sum(R[i][j - i] * x[j] for j in range(i + 1, min(n, i + hb + 1)))) / R[i][0]
    return x


@dataclass
class ResultadoLateral:
    pilote: Pilote
    H: float
    M: float
    cabeza: str
    modelo: str  # "nh", "kh" o "funcion"
    nh: Optional[float]
    kh: Optional[float]
    z: list[float]
    y: list[float]  # desplazamiento [m]
    theta: list[float]  # giro dy/dz [rad]
    momento: list[float]  # [kN·m]
    cortante: list[float]  # [kN]
    reaccion: list[float]  # p = k y [kN/m]

    @property
    def y_cabeza(self) -> float:
        return self.y[0]

    @property
    def theta_cabeza(self) -> float:
        return self.theta[0]

    @property
    def M_cabeza(self) -> float:
        return self.momento[0]

    def _maximo(self, valores) -> tuple[float, float]:
        i = max(range(len(valores)), key=lambda j: abs(valores[j]))
        return valores[i], self.z[i]

    @property
    def M_max(self) -> tuple[float, float]:
        """(momento de mayor valor absoluto, profundidad)."""
        return self._maximo(self.momento)

    @property
    def V_max(self) -> tuple[float, float]:
        return self._maximo(self.cortante)

    @property
    def T(self) -> Optional[float]:
        """Longitud característica de Matlock y Reese, (EI/nh)^(1/5) [m]."""
        return (self.pilote.EI / self.nh) ** 0.2 if self.modelo == "nh" else None

    @property
    def beta(self) -> Optional[float]:
        """beta = (kh D / 4 EI)^(1/4) [1/m] para k constante."""
        if self.modelo != "kh":
            return None
        return (self.kh * self.pilote.D / (4 * self.pilote.EI)) ** 0.25

    @property
    def clasificacion(self) -> str:
        L = self.pilote.L
        if self.modelo == "nh":
            r = L / self.T
            if r >= 5:
                return f"largo (L/T = {r:.1f} >= 5)"
            if r <= 2:
                return f"rígido (L/T = {r:.1f} <= 2)"
            return f"intermedio (L/T = {r:.1f})"
        if self.modelo == "kh":
            r = self.beta * L
            if r >= math.pi:
                return f"largo (beta L = {r:.2f} >= pi)"
            if r <= math.pi / 4:
                return f"rígido (beta L = {r:.2f} <= pi/4)"
            return f"intermedio (beta L = {r:.2f})"
        return "no clasificado (k definido por el usuario)"

    def solucion_analitica(self) -> Optional[dict]:
        """Solución de pilote largo para comparar: Matlock y Reese (k = nh z)
        o viga semi-infinita (k constante). None si no aplica."""
        EI, H, M = self.pilote.EI, self.H, self.M
        if self.modelo == "nh" and self.pilote.z_cabeza == 0 and self.pilote.L >= 5 * self.T:
            T = self.T
            if self.cabeza == "libre":
                return {"metodo": "Matlock y Reese (Tabla 11.14 de Das)",
                        "y_cabeza": (AX0 * H * T ** 3 + BX0 * M * T ** 2) / EI,
                        "theta_cabeza": (ATH0 * H * T ** 2 + BTH0 * M * T) / EI,
                        "M_max": AM_MAX * H * T if M == 0 else None}
            Mg = -ATH0 / BTH0 * H * T  # momento en la cabeza que anula su giro
            return {"metodo": "Matlock y Reese con giro nulo en la cabeza",
                    "y_cabeza": (AX0 * H * T ** 3 + BX0 * Mg * T ** 2) / EI,
                    "theta_cabeza": 0.0, "M_cabeza": Mg}
        if self.modelo == "kh" and self.beta * self.pilote.L >= math.pi:
            k, b = self.kh * self.pilote.D, self.beta
            if self.cabeza == "libre":
                return {"metodo": "la viga semi-infinita sobre fundación elástica",
                        "y_cabeza": 2 * H * b / k + 2 * M * b ** 2 / k,
                        "theta_cabeza": -(2 * H * b ** 2 / k + 4 * M * b ** 3 / k),
                        "M_max": 0.3224 * H / b if M == 0 else None}
            return {"metodo": "la viga semi-infinita con giro nulo en el extremo",
                    "y_cabeza": H * b / k, "theta_cabeza": 0.0, "M_cabeza": -H / (2 * b)}
        return None

    def tabla(self, paso: Optional[float] = None) -> list[dict]:
        """Filas z, y [mm], giro [mrad], M, V, p cada `paso` metros (por
        defecto unas 20 filas)."""
        if paso is None:
            paso = max(self.pilote.L / 20, self.z[1] - self.z[0])
        filas, siguiente = [], self.z[0]
        for i, z in enumerate(self.z):
            if z >= siguiente - 1e-9 or i == len(self.z) - 1:
                filas.append({"z [m]": z, "y [mm]": self.y[i] * 1000, "giro [mrad]": self.theta[i] * 1000,
                              "M [kN·m]": self.momento[i], "V [kN]": self.cortante[i],
                              "p [kN/m]": self.reaccion[i]})
                siguiente += paso
        return filas

    def resumen(self) -> str:
        Mmax, zM = self.M_max
        Vmax, zV = self.V_max
        lineas = ["CARGA LATERAL (viga sobre resortes de Winkler)",
                  f"H = {self.H:.1f} kN, M = {self.M:.1f} kN·m, cabeza {CABEZAS[self.cabeza].lower()}"]
        if self.modelo == "nh":
            lineas.append(f"k = nh z con nh = {self.nh:.0f} kN/m3; T = (EI/nh)^(1/5) = {self.T:.3f} m; "
                          f"pilote {self.clasificacion}")
        elif self.modelo == "kh":
            lineas.append(f"k = kh D con kh = {self.kh:.0f} kN/m3; beta = {self.beta:.3f} 1/m; "
                          f"pilote {self.clasificacion}")
        lineas += [f"Desplazamiento de la cabeza: {self.y_cabeza * 1000:.2f} mm",
                   f"Giro de la cabeza: {self.theta_cabeza * 1000:.3f} mrad",
                   f"Momento máximo: {Mmax:.1f} kN·m a z = {zM:.2f} m",
                   f"Cortante máximo: {Vmax:.1f} kN a z = {zV:.2f} m"]
        ana = self.solucion_analitica()
        if ana:
            lineas.append(f"Comprobación con {ana['metodo']}: y cabeza = {ana['y_cabeza'] * 1000:.2f} mm")
        return "\n".join(lineas)


def analisis_lateral(pilote: Pilote, H: float, M: float = 0.0, nh: Optional[float] = None,
                     kh: Optional[float] = None, k: Optional[Callable[[float], float]] = None,
                     cabeza: str = "libre", n_elementos: Optional[int] = None) -> ResultadoLateral:
    """Desplazamientos y esfuerzos de un pilote con carga lateral H [kN] y
    momento M [kN·m] en la cabeza.

    Rigidez del suelo (dar una sola): nh [kN/m3] para k = nh z, kh [kN/m3]
    para k = kh D, o k(z) [kN/m2] como función de la profundidad.
    cabeza: "libre" o "empotrada" (giro impedido; M no se usa).
    """
    if sum(x is not None for x in (nh, kh, k)) != 1:
        raise ValueError("Dé una sola rigidez del suelo: nh, kh o una función k(z).")
    if cabeza not in CABEZAS:
        raise ValueError(f"Cabeza desconocida: {cabeza}. Use libre o empotrada.")
    if nh is not None:
        if nh <= 0:
            raise ValueError("nh debe ser mayor que cero.")
        modelo, k_z = "nh", (lambda z: nh * z)
    elif kh is not None:
        if kh <= 0:
            raise ValueError("kh debe ser mayor que cero.")
        modelo, k_z = "kh", (lambda z: kh * pilote.D)
    else:
        modelo, k_z = "funcion", k
    if cabeza == "empotrada":
        M = 0.0

    L, EI, z0 = pilote.L, pilote.EI, pilote.z_cabeza
    ne = n_elementos or min(2000, max(50, math.ceil(L / 0.05)))
    h = L / ne
    n = 2 * (ne + 1)
    A = [[0.0] * 4 for _ in range(n)]
    elementos = []
    for e in range(ne):
        Ke = _matriz_elemento(EI, h, k_z, z0 + e * h)
        elementos.append(Ke)
        g = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        for a in range(4):
            for b in range(a, 4):
                A[g[a]][g[b] - g[a]] += Ke[a][b]
    F = [0.0] * n
    F[0] = H
    F[1] = -M  # el giro positivo es dy/dz; M de Das hace girar en sentido contrario
    if cabeza == "empotrada":
        A[0][1] = 0.0
        A[1] = [1.0, 0.0, 0.0, 0.0]
        F[1] = 0.0
    u = _resolver_banda(A, F, 3)

    z = [z0 + i * h for i in range(ne + 1)]
    y = u[0::2]
    theta = u[1::2]
    momento = [0.0] * (ne + 1)
    cortante = [0.0] * (ne + 1)
    for e, Ke in enumerate(elementos):
        ue = u[2 * e: 2 * e + 4]
        f = [sum(Ke[i][j] * ue[j] for j in range(4)) for i in range(4)]
        if e == 0:
            momento[0], cortante[0] = -f[1], f[0]
        else:  # promedio con el valor del final del elemento anterior
            momento[e] = (momento[e] - f[1]) / 2
            cortante[e] = (cortante[e] + f[0]) / 2
        momento[e + 1], cortante[e + 1] = f[3], -f[2]
    reaccion = [k_z(zi) * yi for zi, yi in zip(z, y)]
    return ResultadoLateral(pilote=pilote, H=H, M=M, cabeza=cabeza, modelo=modelo, nh=nh, kh=kh, z=z,
                            y=y, theta=theta, momento=momento, cortante=cortante, reaccion=reaccion)
