"""Coeficientes de presión lateral de tierras.

- Reposo (Jaky, 1944):  K0 = 1 - sen(phi), y para suelos sobreconsolidados
  K0 = (1 - sen phi) * OCR^sen(phi)  (Mayne y Kulhawy, 1982).
- Rankine, relleno horizontal:  Ka = tan²(45 - phi/2),  Kp = tan²(45 + phi/2).
- Rankine, relleno inclinado un ángulo alpha (paramento vertical):
      Ka = cos a * (cos a - sqrt(cos² a - cos² phi)) / (cos a + sqrt(cos² a - cos² phi))
- Coulomb (fricción del muro delta, paramento inclinado theta respecto a la
  vertical, relleno inclinado alpha):
      Ka = cos²(phi - theta) / { cos² theta cos(delta + theta)
           [1 + sqrt( sen(phi + delta) sen(phi - alpha) / (cos(delta + theta) cos(theta - alpha)) )]² }
- Mononobe-Okabe (sismo, coeficientes kh y kv, psi = atan(kh / (1 - kv))):
      KAE = cos²(phi - theta - psi) / { cos psi cos² theta cos(delta + theta + psi)
            [1 + sqrt( sen(phi + delta) sen(phi - alpha - psi) / (cos(delta + theta + psi) cos(theta - alpha)) )]² }
  con el empuje total PAE = 1/2 gamma H² (1 - kv) KAE.

Referencia: Das, "Principios de ingeniería de cimentaciones", capítulos
de presión lateral de tierras. Ángulos en grados.
"""

from __future__ import annotations

import math


def _r(grados: float) -> float:
    return math.radians(grados)


def k_reposo(phi: float, ocr: float = 1.0) -> float:
    s = math.sin(_r(phi))
    return (1 - s) * ocr ** s


def ka_rankine(phi: float, alpha: float = 0.0) -> float:
    """Coeficiente activo de Rankine; alpha es la inclinación del relleno."""
    if alpha == 0:
        return math.tan(_r(45 - phi / 2)) ** 2
    if alpha >= phi:
        raise ValueError("La inclinación del relleno debe ser menor que phi")
    ca, cf = math.cos(_r(alpha)), math.cos(_r(phi))
    raiz = math.sqrt(ca * ca - cf * cf)
    return ca * (ca - raiz) / (ca + raiz)


def kp_rankine(phi: float, alpha: float = 0.0) -> float:
    """Coeficiente pasivo de Rankine."""
    if alpha == 0:
        return math.tan(_r(45 + phi / 2)) ** 2
    if alpha >= phi:
        raise ValueError("La inclinación del relleno debe ser menor que phi")
    ca, cf = math.cos(_r(alpha)), math.cos(_r(phi))
    raiz = math.sqrt(ca * ca - cf * cf)
    return ca * (ca + raiz) / (ca - raiz)


def ka_coulomb(phi: float, delta: float = 0.0, theta: float = 0.0, alpha: float = 0.0) -> float:
    """Coeficiente activo de Coulomb."""
    return kae_mononobe_okabe(phi, 0.0, 0.0, delta, theta, alpha)


def kae_mononobe_okabe(phi: float, kh: float, kv: float = 0.0, delta: float = 0.0,
                       theta: float = 0.0, alpha: float = 0.0) -> float:
    """Coeficiente activo sísmico de Mononobe-Okabe (con kh = kv = 0 es Coulomb)."""
    psi = math.atan(kh / (1 - kv))
    f, d, t, a = _r(phi), _r(delta), _r(theta), _r(alpha)
    arg = f - a - psi
    if arg < 0:
        raise ValueError("phi - alpha - psi < 0: la cuña no es estable con este sismo")
    num = math.cos(f - t - psi) ** 2
    raiz = math.sqrt(math.sin(f + d) * math.sin(arg) / (math.cos(d + t + psi) * math.cos(t - a)))
    den = math.cos(psi) * math.cos(t) ** 2 * math.cos(d + t + psi) * (1 + raiz) ** 2
    return num / den


def empuje_mononobe_okabe(gamma: float, H: float, phi: float, kh: float, kv: float = 0.0,
                          delta: float = 0.0, theta: float = 0.0, alpha: float = 0.0) -> dict:
    """Empuje activo total con sismo PAE = 1/2 gamma H² (1 - kv) KAE [kN/m],
    su parte estática Pa (Coulomb) y el incremento sísmico dPAE."""
    KAE = kae_mononobe_okabe(phi, kh, kv, delta, theta, alpha)
    Ka = ka_coulomb(phi, delta, theta, alpha)
    PAE = 0.5 * gamma * H * H * (1 - kv) * KAE
    Pa = 0.5 * gamma * H * H * Ka
    return {"KAE": KAE, "Ka": Ka, "PAE": PAE, "Pa": Pa, "dPAE": PAE - Pa}
