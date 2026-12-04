"""Perfil estratigráfico y esfuerzos verticales in situ.

Es la descripción del suelo que comparten todos los módulos: estratos
horizontales con su peso unitario y parámetros de resistencia, y un nivel
freático con presión de poros hidrostática.

- Esfuerzo vertical total: sigma = suma(gamma_i * h_i), usando gamma sobre
  el nivel freático y gamma_sat debajo de él.
- Presión de poros hidrostática: u = gamma_w * (z - z_NF) para z > z_NF.
- Esfuerzo vertical efectivo (principio de Terzaghi): sigma' = sigma - u.

Referencia: Das, B. M. "Fundamentos de ingeniería geotécnica", capítulo de
esfuerzos en una masa de suelo.

Limitaciones: estratos horizontales, sin ascenso capilar, sin flujo de agua
(no hay presión artesiana ni subpresión por flujo).

Profundidades z medidas desde la superficie hacia abajo, en m. Pesos
unitarios en kN/m3, esfuerzos en kPa, ángulos en grados.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

GAMMA_W = 9.81  # peso unitario del agua [kN/m3]


@dataclass(frozen=True)
class Estrato:
    """Estrato horizontal de suelo.

    gamma: peso unitario sobre el nivel freático (húmedo o seco).
    gamma_sat: peso unitario saturado, usado debajo del nivel freático.
        Si no se da, se usa gamma.
    c, phi: parámetros de resistencia (cohesión en kPa, fricción en grados).

    Parámetros de deformación (opcionales, para asentamientos):
    E: módulo de elasticidad [kPa] (asentamiento inmediato, Schmertmann).
    Cc, Cr, e0: índices de compresión y recompresión y relación de vacíos
        inicial. Un estrato con Cc se considera compresible (consolidación).
    ocr: relación de sobreconsolidación sigma'_p / sigma'_v0 (1 = NC).
    cv: coeficiente de consolidación [m2/año].
    """

    espesor: float
    gamma: float
    gamma_sat: Optional[float] = None
    c: float = 0.0
    phi: float = 0.0
    nombre: str = ""
    E: Optional[float] = None
    Cc: Optional[float] = None
    Cr: Optional[float] = None
    e0: Optional[float] = None
    ocr: float = 1.0
    cv: Optional[float] = None

    def __post_init__(self):
        if self.espesor <= 0:
            raise ValueError("El espesor del estrato debe ser mayor que cero.")
        if self.gamma <= 0 or (self.gamma_sat is not None and self.gamma_sat <= 0):
            raise ValueError("Los pesos unitarios deben ser mayores que cero.")
        if self.E is not None and self.E <= 0:
            raise ValueError("El módulo E debe ser mayor que cero.")
        if self.Cc is not None and (self.e0 is None or self.e0 <= 0):
            raise ValueError("Un estrato con Cc necesita la relación de vacíos e0.")
        if self.ocr < 1:
            raise ValueError("OCR debe ser mayor o igual a 1.")
        if self.Cc is not None and self.ocr > 1 and self.Cr is None:
            raise ValueError("Un estrato compresible sobreconsolidado (OCR > 1) necesita el índice Cr.")
        if not 0 <= self.phi < 50:
            raise ValueError("phi debe estar entre 0 y 50 grados.")
        if self.c < 0:
            raise ValueError("La cohesión c no puede ser negativa.")

    @property
    def gamma_bajo_nf(self) -> float:
        return self.gamma_sat if self.gamma_sat is not None else self.gamma


@dataclass
class PerfilSuelo:
    """Perfil de estratos, de arriba hacia abajo.

    nivel_freatico: profundidad del nivel freático en m (None si es profundo,
    es decir, si no afecta el perfil).
    """

    estratos: list[Estrato]
    nivel_freatico: Optional[float] = None
    gamma_w: float = GAMMA_W
    _techos: list[float] = field(init=False, repr=False)

    def __post_init__(self):
        if not self.estratos:
            raise ValueError("El perfil debe tener al menos un estrato.")
        if self.nivel_freatico is not None and self.nivel_freatico < 0:
            raise ValueError("El nivel freático no puede estar sobre la superficie.")
        self._techos = [0.0]
        for e in self.estratos:
            self._techos.append(self._techos[-1] + e.espesor)
            sumergido = self.nivel_freatico is not None and self._techos[-1] > self.nivel_freatico
            if sumergido and e.gamma_bajo_nf < self.gamma_w:
                # con gamma_sat < gamma_w el esfuerzo efectivo bajaría con la profundidad
                raise ValueError(f"El estrato '{e.nombre or len(self._techos) - 1}' está bajo el nivel "
                                 f"freático y su peso saturado ({e.gamma_bajo_nf:g} kN/m3) es menor que "
                                 f"el del agua ({self.gamma_w:g} kN/m3).")

    @property
    def profundidad_total(self) -> float:
        return self._techos[-1]

    def _validar(self, z: float) -> None:
        if z < 0 or z > self.profundidad_total + 1e-9:
            raise ValueError(
                f"z = {z} m está fuera del perfil (0 a {self.profundidad_total} m)."
            )

    def estrato_en(self, z: float) -> Estrato:
        """Estrato que contiene la profundidad z. En una frontera entre
        estratos devuelve el de abajo; en el fondo del perfil, el último."""
        self._validar(z)
        for i, e in enumerate(self.estratos):
            if z < self._techos[i + 1]:
                return e
        return self.estratos[-1]

    def esfuerzo_total(self, z: float) -> float:
        """Esfuerzo vertical total sigma_v [kPa] a la profundidad z."""
        self._validar(z)
        nf = self.nivel_freatico if self.nivel_freatico is not None else float("inf")
        sigma = 0.0
        for i, e in enumerate(self.estratos):
            arriba, abajo = self._techos[i], min(self._techos[i + 1], z)
            if abajo <= arriba:
                break
            # parte del estrato sobre el nivel freático y parte debajo
            seco = max(0.0, min(abajo, nf) - arriba)
            saturado = (abajo - arriba) - seco
            sigma += e.gamma * seco + e.gamma_bajo_nf * saturado
        return sigma

    def presion_poros(self, z: float) -> float:
        """Presión de poros hidrostática u [kPa] a la profundidad z."""
        self._validar(z)
        if self.nivel_freatico is None or z <= self.nivel_freatico:
            return 0.0
        return self.gamma_w * (z - self.nivel_freatico)

    def esfuerzo_efectivo(self, z: float) -> float:
        """Esfuerzo vertical efectivo sigma'_v = sigma_v - u [kPa]."""
        return self.esfuerzo_total(z) - self.presion_poros(z)

    def profundidades_clave(self) -> list[float]:
        """Superficie, fronteras entre estratos y nivel freático (si está
        dentro del perfil), ordenadas. Entre ellas los esfuerzos varían
        linealmente, así que bastan para dibujar el perfil."""
        zs = set(round(t, 6) for t in self._techos)
        if self.nivel_freatico is not None and self.nivel_freatico < self.profundidad_total:
            zs.add(round(self.nivel_freatico, 6))
        return sorted(zs)

    def tabla_esfuerzos(self, profundidades: Optional[list[float]] = None) -> list[dict]:
        """Lista de filas {z, sigma, u, sigma_ef} en las profundidades dadas
        o, si no se dan, en las profundidades clave."""
        zs = profundidades if profundidades is not None else self.profundidades_clave()
        return [
            {
                "z": z,
                "sigma": self.esfuerzo_total(z),
                "u": self.presion_poros(z),
                "sigma_ef": self.esfuerzo_efectivo(z),
            }
            for z in zs
        ]

    def resumen(self) -> str:
        """Texto con los estratos y la tabla de esfuerzos."""
        lineas = ["PERFIL DE SUELO"]
        for i, e in enumerate(self.estratos):
            nombre = e.nombre or f"Estrato {i + 1}"
            sat = f", gamma_sat = {e.gamma_sat:g}" if e.gamma_sat is not None else ""
            lineas.append(
                f"{nombre}: {self._techos[i]:.2f} a {self._techos[i + 1]:.2f} m, "
                f"gamma = {e.gamma:g}{sat} kN/m3, c = {e.c:g} kPa, phi = {e.phi:g}°"
            )
        nf = "profundo" if self.nivel_freatico is None else f"{self.nivel_freatico:.2f} m"
        lineas.append(f"Nivel freático: {nf}")
        lineas.append("")
        lineas.append(f"{'z [m]':>7} {'sigma [kPa]':>12} {'u [kPa]':>9} {'sigma_ef [kPa]':>15}")
        for f in self.tabla_esfuerzos():
            lineas.append(
                f"{f['z']:7.2f} {f['sigma']:12.1f} {f['u']:9.1f} {f['sigma_ef']:15.1f}"
            )
        return "\n".join(lineas)
