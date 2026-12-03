"""Geometría y rigidez de un pilote individual.

- Sección circular (diámetro D) o cuadrada (lado D). Para perfiles de acero
  u otras formas se pueden dar el área de punta, el perímetro y la inercia.
- Tipo de pilote según el desplazamiento que produce al instalarse, que es
  lo que gobierna el coeficiente de presión lateral K en la fricción (Das,
  capítulo 11): preexcavado (pila), hincado de bajo desplazamiento (perfil
  H, tubo abierto) e hincado de alto desplazamiento (concreto, tubo cerrado).
- Módulo de elasticidad: concreto Ec = 4700 raíz(f'c) MPa (NSR-10 C.8.5.1)
  y acero Es = 200 000 MPa (NSR-10 C.8.5.2), salvo que se dé E.

La cabeza del pilote está a la profundidad z_cabeza bajo la superficie del
perfil (0 si arranca en la superficie) y la punta en z_cabeza + L.
Unidades: m, kPa (E en kPa, f'c en MPa).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

SECCIONES = {"circular": "Circular (D = diámetro)", "cuadrada": "Cuadrada (D = lado)"}
TIPOS = {
    "preexcavado": "Preexcavado (pila) o con chorro de agua",
    "hincado_bajo": "Hincado de bajo desplazamiento (perfil H, tubo abierto)",
    "hincado": "Hincado de alto desplazamiento (concreto, tubo cerrado)",
}
MATERIALES = {"concreto": "Concreto", "acero": "Acero"}
E_ACERO = 200e6  # [kPa], NSR-10 C.8.5.2


def modulo_concreto(fc: float) -> float:
    """Ec = 4700 raíz(f'c) [MPa] (NSR-10 C.8.5.1, concreto de peso normal),
    devuelto en kPa. f'c en MPa."""
    if fc <= 0:
        raise ValueError("f'c debe ser mayor que cero.")
    return 4700 * math.sqrt(fc) * 1000


@dataclass
class Pilote:
    """Pilote individual.

    D: diámetro (circular) o lado (cuadrada) [m].
    L: longitud dentro del suelo, de la cabeza a la punta [m].
    area, perimetro, inercia: si se dan, reemplazan los de la sección
        (perfiles H, tubos, pilotes octogonales). Para un perfil H se suele
        usar el área y el perímetro del rectángulo que lo envuelve.
    E: módulo de elasticidad del pilote [kPa]; si no se da, sale del material.
    """

    D: float
    L: float
    seccion: str = "circular"
    tipo: str = "preexcavado"
    z_cabeza: float = 0.0
    material: str = "concreto"
    fc: float = 21.0
    E: Optional[float] = None
    area: Optional[float] = None
    perimetro: Optional[float] = None
    inercia: Optional[float] = None

    def __post_init__(self):
        if self.D <= 0 or self.L <= 0:
            raise ValueError("El diámetro (o lado) y la longitud del pilote deben ser mayores que cero.")
        if self.seccion not in SECCIONES:
            raise ValueError(f"Sección desconocida: {self.seccion}. Use {', '.join(SECCIONES)}.")
        if self.tipo not in TIPOS:
            raise ValueError(f"Tipo de pilote desconocido: {self.tipo}. Use {', '.join(TIPOS)}.")
        if self.material not in MATERIALES:
            raise ValueError(f"Material desconocido: {self.material}. Use {', '.join(MATERIALES)}.")
        if self.z_cabeza < 0:
            raise ValueError("La cabeza del pilote no puede estar sobre la superficie del perfil.")
        for nombre in ("E", "area", "perimetro", "inercia"):
            v = getattr(self, nombre)
            if v is not None and v <= 0:
                raise ValueError(f"{nombre} debe ser mayor que cero.")

    @property
    def z_punta(self) -> float:
        return self.z_cabeza + self.L

    @property
    def Ap(self) -> float:
        """Área de la punta [m2]."""
        if self.area is not None:
            return self.area
        return math.pi * self.D ** 2 / 4 if self.seccion == "circular" else self.D ** 2

    @property
    def p(self) -> float:
        """Perímetro del fuste [m]."""
        if self.perimetro is not None:
            return self.perimetro
        return math.pi * self.D if self.seccion == "circular" else 4 * self.D

    @property
    def I(self) -> float:
        """Momento de inercia de la sección [m4]."""
        if self.inercia is not None:
            return self.inercia
        return math.pi * self.D ** 4 / 64 if self.seccion == "circular" else self.D ** 4 / 12

    @property
    def Ep(self) -> float:
        """Módulo de elasticidad del pilote [kPa]."""
        if self.E is not None:
            return self.E
        return modulo_concreto(self.fc) if self.material == "concreto" else E_ACERO

    @property
    def EI(self) -> float:
        """Rigidez a flexión [kN·m2]."""
        return self.Ep * self.I

    @property
    def esbeltez(self) -> float:
        """Relación L/D."""
        return self.L / self.D

    def resumen(self) -> str:
        return (f"Pilote de sección {self.seccion}, D = {self.D:.3f} m, L = {self.L:.2f} m "
                f"(cabeza a {self.z_cabeza:.2f} m, punta a {self.z_punta:.2f} m), "
                f"{TIPOS[self.tipo].lower()}. Ap = {self.Ap:.4f} m2, p = {self.p:.3f} m, "
                f"Ep = {self.Ep / 1e6:.1f} GPa, I = {self.I:.3e} m4")
