"""Geometría de muros de contención.

- MuroVoladizo: muro en voladizo de concreto reforzado (pantalla con la cara
  trasera vertical y la delantera inclinada si el espesor varía, más la losa
  de base con puntera y talón).
- MuroGravedad: muro de gravedad de concreto simple o ciclópeo (cuerpo
  trapezoidal con taludes delantero y trasero, sobre una base opcional).

Sistema de coordenadas: origen en la esquina inferior de la puntera (el
punto C de Das), x positivo hacia el relleno y y hacia arriba; la cara
inferior de la base está en y = 0. Los momentos se toman respecto a ese
punto. Unidades: m, kN/m3; todo por metro de longitud de muro.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

Punto = tuple[float, float]


def area_centroide(poligono) -> tuple[float, float, float]:
    """Área y centroide (xc, yc) de un polígono simple (fórmula de Gauss)."""
    A = cx = cy = 0.0
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        cruz = x1 * y2 - x2 * y1
        A += cruz
        cx += (x1 + x2) * cruz
        cy += (y1 + y2) * cruz
    if abs(A) < 1e-12:
        return 0.0, 0.0, 0.0
    return abs(A) / 2, cx / (3 * A), cy / (3 * A)


@dataclass(frozen=True)
class Seccion:
    """Parte del muro (o del suelo que se mueve con él) con peso propio."""

    nombre: str
    poligono: tuple[Punto, ...]
    gamma: float
    material: str  # "concreto" o "suelo"

    @property
    def area(self) -> float:
        return area_centroide(self.poligono)[0]

    @property
    def peso(self) -> float:
        return self.area * self.gamma

    @property
    def centroide(self) -> Punto:
        _, xc, yc = area_centroide(self.poligono)
        return xc, yc


def _positivos(**valores):
    for nombre, v in valores.items():
        if v <= 0:
            raise ValueError(f"{nombre} debe ser mayor que cero")


@dataclass
class MuroVoladizo:
    """Muro en voladizo. La cara trasera de la pantalla es vertical."""

    altura_pantalla: float  # desde la cara superior de la base hasta la corona [m]
    espesor_base: float  # espesor de la losa de base [m]
    corona: float  # espesor de la pantalla en la corona [m]
    espesor_pantalla: float  # espesor de la pantalla en su arranque [m]
    puntera: float  # de la cara delantera de la base a la cara delantera de la pantalla [m]
    talon: float  # de la cara trasera de la pantalla al extremo de la base [m]
    gamma_concreto: float = 24.0

    tipo = "voladizo"

    def __post_init__(self):
        _positivos(altura_pantalla=self.altura_pantalla, espesor_base=self.espesor_base,
                   corona=self.corona, espesor_pantalla=self.espesor_pantalla,
                   gamma_concreto=self.gamma_concreto)
        if self.corona > self.espesor_pantalla + 1e-12:
            raise ValueError("La corona no puede ser más gruesa que el arranque de la pantalla")
        if self.puntera < 0 or self.talon <= 0:
            raise ValueError("La puntera debe ser >= 0 y el talón > 0")

    @property
    def B(self) -> float:
        return self.puntera + self.espesor_pantalla + self.talon

    @property
    def H(self) -> float:
        """Altura total, de la cara inferior de la base a la corona."""
        return self.espesor_base + self.altura_pantalla

    @property
    def x_trasdos(self) -> float:
        """Abscisa de la cara trasera de la pantalla (vertical)."""
        return self.puntera + self.espesor_pantalla

    def secciones_concreto(self) -> list[Seccion]:
        p, tb, tc, hb, H = self.puntera, self.espesor_pantalla, self.corona, self.espesor_base, self.H
        pantalla = ((p, hb), (p + tb, hb), (p + tb, H), (p + tb - tc, H))
        base = ((0.0, 0.0), (self.B, 0.0), (self.B, hb), (0.0, hb))
        return [Seccion("Pantalla", pantalla, self.gamma_concreto, "concreto"),
                Seccion("Base", base, self.gamma_concreto, "concreto")]

    def contorno(self) -> list[Punto]:
        """Contorno exterior del concreto (para dibujar)."""
        p, tb, tc, hb, H, B = (self.puntera, self.espesor_pantalla, self.corona,
                               self.espesor_base, self.H, self.B)
        return [(0.0, 0.0), (B, 0.0), (B, hb), (p + tb, hb), (p + tb, H),
                (p + tb - tc, H), (p, hb), (0.0, hb)]

    def x_cara_delantera(self, y: float) -> float:
        """Abscisa de la cara delantera de la pantalla a la elevación y."""
        hb = self.espesor_base
        if y <= hb:
            return self.puntera
        f = min((y - hb) / self.altura_pantalla, 1.0)
        return self.puntera + f * (self.espesor_pantalla - self.corona)


@dataclass
class MuroGravedad:
    """Muro de gravedad: cuerpo trapezoidal sobre una base opcional."""

    altura_cuerpo: float  # desde la cara superior de la base hasta la corona [m]
    corona: float  # ancho de la corona [m]
    talud_frontal: float  # proyección horizontal de la cara delantera inclinada [m]
    talud_trasero: float  # proyección horizontal de la cara trasera inclinada [m]
    espesor_base: float = 0.0  # 0 si el cuerpo se apoya directamente [m]
    puntera: float = 0.0  # saliente de la base delante del cuerpo [m]
    talon: float = 0.0  # saliente de la base detrás del cuerpo [m]
    gamma_concreto: float = 23.0

    tipo = "gravedad"

    def __post_init__(self):
        _positivos(altura_cuerpo=self.altura_cuerpo, corona=self.corona,
                   gamma_concreto=self.gamma_concreto)
        if min(self.talud_frontal, self.talud_trasero, self.espesor_base,
               self.puntera, self.talon) < 0:
            raise ValueError("Taludes, base, puntera y talón no pueden ser negativos")
        if self.espesor_base == 0 and (self.puntera > 0 or self.talon > 0):
            raise ValueError("Sin base no puede haber puntera ni talón")

    @property
    def ancho_cuerpo(self) -> float:
        return self.talud_frontal + self.corona + self.talud_trasero

    @property
    def B(self) -> float:
        return self.puntera + self.ancho_cuerpo + self.talon

    @property
    def H(self) -> float:
        return self.espesor_base + self.altura_cuerpo

    @property
    def x_trasdos(self) -> float:
        """Abscisa de la arista trasera de la corona."""
        return self.puntera + self.talud_frontal + self.corona

    @property
    def theta(self) -> float:
        """Inclinación de la cara trasera respecto a la vertical [grados]
        (positiva si el cuerpo se ensancha hacia abajo del lado del relleno)."""
        return math.degrees(math.atan(self.talud_trasero / self.altura_cuerpo))

    def secciones_concreto(self) -> list[Seccion]:
        p, tf, c, hb, H = self.puntera, self.talud_frontal, self.corona, self.espesor_base, self.H
        cuerpo = ((p, hb), (p + self.ancho_cuerpo, hb), (p + tf + c, H), (p + tf, H))
        secciones = [Seccion("Cuerpo", cuerpo, self.gamma_concreto, "concreto")]
        if hb > 0:
            base = ((0.0, 0.0), (self.B, 0.0), (self.B, hb), (0.0, hb))
            secciones.append(Seccion("Base", base, self.gamma_concreto, "concreto"))
        return secciones

    def contorno(self) -> list[Punto]:
        p, tf, c, hb, H, B = (self.puntera, self.talud_frontal, self.corona,
                              self.espesor_base, self.H, self.B)
        xb = p + self.ancho_cuerpo
        if hb == 0:
            return [(p, 0.0), (xb, 0.0), (p + tf + c, H), (p + tf, H)]
        return [(0.0, 0.0), (B, 0.0), (B, hb), (xb, hb), (p + tf + c, H),
                (p + tf, H), (p, hb), (0.0, hb)]
