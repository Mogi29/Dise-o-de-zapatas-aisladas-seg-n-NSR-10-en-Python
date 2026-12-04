"""Tablestacas (pantallas) en arena: en voladizo y ancladas con soporte libre.

Método del diagrama de presión neta de Das ("Principles of Foundation
Engineering", capítulo 9, secciones 9.4 y 9.9). Arena con c' = 0, el mismo
phi' arriba y abajo del nivel de dragado (excavación) y Rankine:
    Ka = tan²(45 - phi/2),  Kp = tan²(45 + phi/2) / FS_Kp
El nivel freático está a L1 bajo la corona; L2 es la altura entre el nivel
freático y el dragado (L = L1 + L2 es la altura libre). El agua está al
mismo nivel a los dos lados, así que su presión se cancela. Sin nivel
freático, L2 = 0 y debajo del dragado se usa gamma en lugar de gamma'.

Presiones netas (activa menos pasiva), con k = gamma' (Kp - Ka):
    sigma1 = gamma L1 Ka,  sigma2 = (gamma L1 + gamma' L2) Ka     (Ec. 9.1, 9.2)
    L3 = sigma2 / k   (presión neta nula bajo el dragado)          (Ec. 9.6)
    P = área del diagrama hasta L + L3, a z_barra sobre ese punto

Voladizo (sección 9.4): L4 sale de la ecuación de cuarto grado (9.16)
    L4^4 + A1 L4^3 - A2 L4^2 - A3 L4 - A4 = 0
    A1 = sigma5/k, A2 = 8P/k, A3 = 6P(2 z_barra k + sigma5)/k², A4 = P(6 z_barra sigma5 + 4P)/k²
    sigma5 = (gamma L1 + gamma' L2) Kp + gamma' L3 (Kp - Ka)        (Ec. 9.11)
y el diagrama cerca de la punta con sigma3 = k L4, sigma4 = sigma5 + k L4 y
L5 = (sigma3 L4 - 2P) / (sigma3 + sigma4)                          (Ec. 9.7, 9.10, 9.15)

Anclada, soporte libre (sección 9.9): ancla a l1 bajo la corona,
l2 = L1 - l1. L4 sale de la ecuación cúbica (9.67)
    L4³ + 1.5 L4² (l2 + L2 + L3) - 3P[(L1 + L2 + L3) - (z_barra + l1)] / k = 0
y la fuerza en el ancla F = P - k L4² / 2 (Ec. 9.66).

Profundidad teórica D = L3 + L4; la de construcción se aumenta (Das: 20 a
30 % en voladizo, 30 a 40 % anclada) o se usa FS_Kp desde el principio.
El momento máximo se obtiene integrando el diagrama de presión neta (con la
fuerza del ancla), lo que equivale a las Ec. 9.21, 9.22 y 9.69.

Unidades: m, kN, kPa, kN/m3, grados; fuerzas y momentos por metro de muro.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from ..empujes import ka_rankine, kp_rankine
from ..suelo import GAMMA_W


@dataclass
class Tablestaca:
    """Datos de la pantalla. Con nivel_freatico=False, L2 debe ser 0 y no se
    usa gamma_sat. ancla: profundidad l1 del ancla bajo la corona (None =
    voladizo). FS_Kp divide a Kp; aumento: fracción que se suma a D."""

    L1: float
    L2: float
    gamma: float
    phi: float
    gamma_sat: Optional[float] = None
    ancla: Optional[float] = None
    FS_Kp: float = 1.0
    aumento: float = 0.3
    gamma_w: float = GAMMA_W
    nivel_freatico: bool = True
    sigma_adm: Optional[float] = None  # esfuerzo admisible del acero [kPa], para el módulo de sección

    def __post_init__(self):
        if self.L1 < 0 or self.L2 < 0 or self.L1 + self.L2 <= 0:
            raise ValueError("L1 y L2 no pueden ser negativos y la altura libre debe ser mayor que cero")
        if not 0 < self.phi < 50 or self.gamma <= 0:
            raise ValueError("phi debe estar entre 0 y 50 grados y gamma ser positivo")
        if self.nivel_freatico:
            if self.gamma_sat is None or self.gamma_sat <= self.gamma_w:
                raise ValueError("Con nivel freático hace falta gamma_sat mayor que gamma_w")
        elif self.L2 > 0:
            raise ValueError("Sin nivel freático, toda la altura libre va en L1 (L2 = 0)")
        if self.ancla is not None and not 0 <= self.ancla <= self.L1:
            raise ValueError("El ancla debe estar entre la corona y el nivel freático (0 <= l1 <= L1)")
        if self.FS_Kp < 1 or self.aumento < 0:
            raise ValueError("FS_Kp debe ser al menos 1 y el aumento no puede ser negativo")


@dataclass
class ResultadoTablestaca:
    datos: Tablestaca
    Ka: float
    Kp: float
    sigma1: float
    sigma2: float
    L3: float
    P: float
    z_barra: float
    L4: float
    D_teorica: float
    D: float
    longitud: float
    F_ancla: Optional[float]
    M_max: float
    z_M_max: float
    S_requerido: Optional[float]
    diagrama: list = field(repr=False)  # (z, presión neta) para dibujar

    @property
    def tipo(self) -> str:
        return "voladizo" if self.datos.ancla is None else "anclada (soporte libre)"

    def resumen(self) -> str:
        d = self.datos
        l = [f"TABLESTACA EN ARENA, {self.tipo.upper()} (Das, cap. 9)",
             f"L1 = {d.L1:.2f} m, L2 = {d.L2:.2f} m, gamma = {d.gamma:g}, "
             f"gamma_sat = {d.gamma_sat if d.nivel_freatico else '-'} kN/m3, phi = {d.phi:g}°",
             f"Ka = {self.Ka:.4f}, Kp = {self.Kp:.4f} (FS sobre Kp = {d.FS_Kp:g})",
             f"sigma1' = {self.sigma1:.2f} kPa, sigma2' = {self.sigma2:.2f} kPa, L3 = {self.L3:.3f} m",
             f"P = {self.P:.2f} kN/m a {self.z_barra:.3f} m sobre el punto de presión nula",
             f"L4 = {self.L4:.3f} m; D teórica = {self.D_teorica:.3f} m; "
             f"D de diseño = {self.D:.2f} m (+{100 * d.aumento:.0f} %)",
             f"Longitud total = {self.longitud:.2f} m"]
        if self.F_ancla is not None:
            l.append(f"Fuerza en el ancla (a {d.ancla:.2f} m) = {self.F_ancla:.2f} kN/m")
        l.append(f"Momento máximo = {self.M_max:.2f} kN·m/m a z = {self.z_M_max:.2f} m")
        if self.S_requerido is not None:
            l.append(f"Módulo de sección requerido = {self.S_requerido * 1e6:.0f} cm3/m "
                     f"(sigma_adm = {d.sigma_adm / 1000:g} MPa)")
        return "\n".join(l)


def _raiz(f, a: float, b: float) -> float:
    """Raíz de f en [a, b] por bisección (f(a) y f(b) de signo contrario)."""
    fa = f(a)
    for _ in range(200):
        m = (a + b) / 2
        fm = f(m)
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2


def _momentos(diagrama: list, ancla: Optional[tuple[float, float]], pasos: int = 4000):
    """Momento flector máximo (en valor absoluto) y su profundidad, integrando
    la presión neta desde la corona (regla del trapecio) con la fuerza del
    ancla como carga puntual opuesta."""
    z_fin = diagrama[-1][0]

    def p(z):
        for (z1, p1), (z2, p2) in zip(diagrama, diagrama[1:]):
            if z1 <= z <= z2:
                return p1 if z2 == z1 else p1 + (p2 - p1) * (z - z1) / (z2 - z1)
        return 0.0
    dz = z_fin / pasos
    V = M = 0.0
    mejor = (0.0, 0.0)
    anclado = False
    for i in range(pasos):
        z0, z1 = i * dz, (i + 1) * dz
        if ancla and not anclado and z1 >= ancla[0]:
            # integrar hasta el ancla, aplicar F y seguir
            dz1 = ancla[0] - z0
            pm = (p(z0) + p(ancla[0])) / 2
            M += V * dz1 + pm * dz1 ** 2 / 2
            V += pm * dz1
            V -= ancla[1]
            dz2 = z1 - ancla[0]
            pm2 = (p(ancla[0]) + p(z1)) / 2
            M += V * dz2 + pm2 * dz2 ** 2 / 2
            V += pm2 * dz2
            anclado = True
        else:
            pm = (p(z0) + p(z1)) / 2
            M += V * dz + pm * dz ** 2 / 2
            V += pm * dz
        if abs(M) > abs(mejor[0]):
            mejor = (M, z1)
    return abs(mejor[0]), mejor[1]


def analizar_tablestaca(t: Tablestaca) -> ResultadoTablestaca:
    Ka = ka_rankine(t.phi)
    Kp = kp_rankine(t.phi) / t.FS_Kp
    if Kp <= Ka:
        raise ValueError("Con ese FS sobre Kp el pasivo neto es nulo o negativo")
    g = t.gamma
    gp = (t.gamma_sat - t.gamma_w) if t.nivel_freatico else t.gamma
    L1, L2 = t.L1, t.L2
    L = L1 + L2
    k = gp * (Kp - Ka)
    s1 = g * L1 * Ka
    s2 = (g * L1 + gp * L2) * Ka
    L3 = s2 / k
    # P y su brazo sobre E (punto de presión nula) por áreas: triángulo, rectángulo,
    # triángulo y el triángulo bajo el dragado (Das, ejemplo 9.1)
    areas = [(0.5 * s1 * L1, L3 + L2 + L1 / 3), (s1 * L2, L3 + L2 / 2),
             (0.5 * (s2 - s1) * L2, L3 + L2 / 3), (0.5 * s2 * L3, 2 * L3 / 3)]
    P = sum(a for a, _ in areas)
    zb = sum(a * y for a, y in areas) / P

    diagrama = [(0.0, 0.0), (L1, s1), (L, s2), (L + L3, 0.0)]
    if t.ancla is None:
        s5 = (g * L1 + gp * L2) * Kp + gp * L3 * (Kp - Ka)
        A1, A2 = s5 / k, 8 * P / k
        A3 = 6 * P * (2 * zb * k + s5) / k ** 2
        A4 = P * (6 * zb * s5 + 4 * P) / k ** 2
        cuartica = lambda x: x ** 4 + A1 * x ** 3 - A2 * x ** 2 - A3 * x - A4  # noqa: E731
        b = 1.0
        while cuartica(b) < 0:
            b *= 2
        L4 = _raiz(cuartica, 0.0, b)
        s3, s4 = k * L4, s5 + k * L4
        L5 = (s3 * L4 - 2 * P) / (s3 + s4)
        diagrama += [(L + L3 + L4 - L5, -k * (L4 - L5)), (L + L3 + L4, s4)]
        F = None
        ancla = None
    else:
        l1 = t.ancla
        l2 = L1 - l1
        cubica = lambda x: x ** 3 + 1.5 * x ** 2 * (l2 + L2 + L3) - 3 * P * (L - (zb + l1) + L3) / k  # noqa: E731
        b = 1.0
        while cubica(b) < 0:
            b *= 2
        L4 = _raiz(cubica, 0.0, b)
        F = P - 0.5 * k * L4 ** 2
        diagrama += [(L + L3 + L4, -k * L4)]
        ancla = (l1, F)
    Dt = L3 + L4
    D = Dt * (1 + t.aumento)
    M, zM = _momentos(diagrama, ancla)
    S = M / t.sigma_adm if t.sigma_adm else None
    return ResultadoTablestaca(t, Ka, Kp, s1, s2, L3, P, zb, L4, Dt, D, L + D, F, M, zM, S, diagrama)
