"""Empuje lateral de una sobrecarga en franja paralela al muro.

Franja de intensidad q [kPa] y ancho a', a una distancia b' del muro (medida
en la superficie desde el plano del empuje). Por la teoría de la elasticidad,
duplicada para el suelo que cede (Das, "Principles of Foundation
Engineering", Ec. 7.33):
    sigma(z) = 2 q / pi (beta - sen(beta) cos(2 alpha))
beta: ángulo que subtiende la franja vista desde el punto a la profundidad z;
alpha: ángulo entre la vertical y la bisectriz de beta.

Fuerza total y su posición sobre la base del muro (Jarquio, 1981; Das,
Ec. 7.34 a 7.39), con los ángulos en grados:
    theta1 = atan(b'/H),  theta2 = atan((a' + b')/H)
    P = q / 90 [H (theta2 - theta1)]
    R = (a' + b')^2 (90 - theta2),  Q = b'^2 (90 - theta1)
    z_barra = H - [H^2 (theta2 - theta1) + (R - Q) - (180/pi) a' H] / [2 H (theta2 - theta1)]

Das escribe 57.3 en lugar de 180/pi; con franjas anchas ese redondeo mueve la
resultante, así que aquí se usa el valor exacto. Es una fuerza horizontal
adicional al empuje activo. Unidades: m, kPa, kN/m.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SobrecargaFranja:
    q: float  # intensidad [kPa]
    ancho: float  # a' [m]
    distancia: float = 0.0  # b' [m], desde el plano del empuje

    def __post_init__(self):
        if self.q < 0 or self.ancho <= 0 or self.distancia < 0:
            raise ValueError("La franja necesita q >= 0, ancho > 0 y distancia >= 0")

    def presion(self, z: float) -> float:
        """Presión horizontal sigma [kPa] a la profundidad z (Ec. 7.33)."""
        if z <= 0:
            return 0.0
        t1 = math.atan(self.distancia / z)
        beta = math.atan((self.distancia + self.ancho) / z) - t1
        alfa = t1 + beta / 2
        return 2 * self.q / math.pi * (beta - math.sin(beta) * math.cos(2 * alfa))

    def empuje(self, H: float) -> tuple[float, float]:
        """(P [kN/m], altura de la resultante sobre la base [m]) en un muro de
        altura H (Jarquio, 1981)."""
        if H <= 0:
            raise ValueError("La altura del muro debe ser mayor que cero")
        a, b = self.ancho, self.distancia
        t1 = math.degrees(math.atan(b / H))
        t2 = math.degrees(math.atan((a + b) / H))
        P = self.q / 90 * H * (t2 - t1)
        R = (a + b) ** 2 * (90 - t2)
        Q = b ** 2 * (90 - t1)
        z = H - (H ** 2 * (t2 - t1) + (R - Q) - 180 / math.pi * a * H) / (2 * H * (t2 - t1))
        return P, z
