"""Dimensionamiento en planta con cargas de servicio.

Se compara la presión que transmite la columna con la presión admisible
efectiva: q_ef = q_adm - gamma_prom * Df, que descuenta el peso de la
zapata y del relleno sobre ella.

Convención de ejes:
- B: lado de la zapata en dirección x.  L: lado en dirección y.
- Mx: momento que produce excentricidad en x (ex = Mx / P).
- My: momento que produce excentricidad en y (ey = My / P).

Unidades: kN, kN·m, m, kPa.
"""

from __future__ import annotations

import math
from typing import Callable, Optional


def presiones(P: float, Mx: float, My: float, B: float, L: float) -> tuple[float, float]:
    """Presiones máxima y mínima en el suelo (distribución lineal)."""
    A = B * L
    ex, ey = abs(Mx) / P, abs(My) / P
    k = 6 * ex / B + 6 * ey / L
    return P / A * (1 + k), P / A * (1 - k)


def presiones_suelo(P: float, Mx: float, My: float, B: float, L: float, n: int = 60) -> tuple[float, float, float]:
    """(q_max, q_min, fracción del área en contacto) sin tracción en el suelo
    (ver _presiones_y_plano)."""
    return _presiones_y_plano(P, Mx, My, B, L, n)[:3]


def plano_presiones(P: float, Mx: float, My: float, B: float, L: float, n: int = 60) -> tuple[float, float, float]:
    """(a, b, c) del plano de presiones: q(x, y) = max(0, a + b x + c y), con el
    origen en el centro de la zapata, x en la dirección de B y Mx = P ex."""
    return _presiones_y_plano(P, Mx, My, B, L, n)[3]


def _presiones_y_plano(P: float, Mx: float, My: float, B: float, L: float, n: int = 60) -> tuple:
    """(q_max, q_min, fracción del área en contacto, (a, b, c)) sin tracción en el suelo.

    Si la resultante cae en el núcleo central es la distribución lineal.
    Si no, parte de la base se despega (q_min = 0):
    - en una sola dirección, la solución exacta: contacto en 3 (B/2 - e) y
      q_max = 2 P / (3 L (B/2 - e));
    - en dos direcciones, una solución numérica en una malla de n x n
      celdas: se ajusta el plano q = a + b x + c y con las celdas
      comprimidas hasta que el conjunto de celdas comprimidas no cambia.
      q_max es el valor del plano en la esquina más cargada.
    """
    if P <= 0:
        raise ValueError("La carga axial debe ser positiva")
    ex, ey = abs(Mx) / P, abs(My) / P
    if ex >= B / 2 or ey >= L / 2:
        raise ValueError("La resultante cae fuera de la zapata")
    qmax, qmin = presiones(P, Mx, My, B, L)
    if qmin >= 0:
        return qmax, qmin, 1.0, (P / (B * L), 12 * Mx / (B ** 3 * L), 12 * My / (B * L ** 3))
    if ey == 0 or ex == 0:
        e, lado, otro, M = (ex, B, L, Mx) if ey == 0 else (ey, L, B, My)
        largo = 3 * (lado / 2 - e)
        qmax = 2 * P / (largo * otro)
        # triángulo de presiones: cero a una distancia `largo` del borde más cargado
        pendiente = math.copysign(qmax / largo, M)
        a = qmax - pendiente * math.copysign(lado / 2, M)
        plano = (a, pendiente, 0.0) if ey == 0 else (a, 0.0, pendiente)
        return qmax, 0.0, largo / lado, plano

    # Dos direcciones (por simetría, con ex, ey >= 0). Se resuelve el equilibrio
    #   F(a, b, c) = suma de max(0, a + b x + c y) [1, x, y] dA - [P, P ex, P ey] = 0
    # con el método de Newton (el jacobiano es la misma suma sobre las celdas
    # comprimidas) y búsqueda lineal, porque el conjunto de celdas comprimidas
    # cambia a saltos y sin ella la iteración puede oscilar.
    dA = B * L / n ** 2
    celdas = [(-B / 2 + (i + 0.5) * B / n, -L / 2 + (j + 0.5) * L / n) for i in range(n) for j in range(n)]
    objetivo = (P, P * ex, P * ey)

    def residuo(z):
        f = [0.0, 0.0, 0.0]
        for x, y in celdas:
            q = z[0] + z[1] * x + z[2] * y
            if q > 0:
                f[0] += q * dA
                f[1] += q * x * dA
                f[2] += q * y * dA
        return [f[k] - objetivo[k] for k in range(3)]

    def norma(f):
        return abs(f[0]) / P + (abs(f[1]) + abs(f[2])) / (P * max(B, L))

    def det(m):
        return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
                - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

    z = [P / (B * L), 12 * P * ex / (B ** 3 * L), 12 * P * ey / (B * L ** 3)]  # solución lineal
    f = residuo(z)
    for _ in range(100):
        if norma(f) < 1e-10:
            break
        activas = [(x, y) for x, y in celdas if z[0] + z[1] * x + z[2] * y > 0]
        s = lambda g: sum(g(x, y) for x, y in activas) * dA  # noqa: E731
        J = [[s(lambda x, y: 1.0), s(lambda x, y: x), s(lambda x, y: y)],
             [s(lambda x, y: x), s(lambda x, y: x * x), s(lambda x, y: x * y)],
             [s(lambda x, y: y), s(lambda x, y: x * y), s(lambda x, y: y * y)]]
        D = det(J)
        paso = [det([[-f[k] if col == j else J[k][col] for col in range(3)] for k in range(3)]) / D
                for j in range(3)]
        t = 1.0
        while t > 1e-4:
            prueba = [z[k] + t * paso[k] for k in range(3)]
            f_prueba = residuo(prueba)
            if norma(f_prueba) < norma(f):
                break
            t /= 2
        else:
            break  # ya no mejora: el residuo que queda es el de la discretización
        z, f = prueba, f_prueba
    if norma(f) > 1e-3:
        raise ValueError("No convergió el cálculo de la presión con contacto parcial")
    activas = sum(1 for x, y in celdas if z[0] + z[1] * x + z[2] * y > 0)
    plano = (z[0], math.copysign(z[1], Mx), math.copysign(z[2], My))
    return z[0] + z[1] * B / 2 + z[2] * L / 2, 0.0, activas / n ** 2, plano


def _redondear_arriba(x: float, paso: float) -> float:
    return math.ceil(round(x / paso, 9)) * paso


def dimensionar_planta(
    P: float,
    Mx: float = 0.0,
    My: float = 0.0,
    q_adm: Optional[float] = None,
    q_adm_func: Optional[Callable[[float, float], float]] = None,
    gamma_prom: float = 20.0,
    Df: float = 1.5,
    relacion_LB: float = 1.0,
    B_min: float = 0.80,
    paso: float = 0.05,
    B_max: float = 10.0,
    contacto_min: Optional[float] = None,
) -> dict:
    """Encuentra las dimensiones mínimas B x L (múltiplos de `paso`).

    Se debe dar `q_adm` [kPa] fija, o bien `q_adm_func(B, L)` que la calcule
    según el tamaño (por ejemplo, a partir de capacidad_portante).
    Requisitos: q_max <= q_ef y, sin `contacto_min`, q_min >= 0 (resultante
    dentro del núcleo). Con `contacto_min` (fracción de 0 a 1) se acepta que
    parte de la base se despegue si el área en contacto es al menos esa
    fracción; q_max es entonces la del contacto parcial.
    """
    if contacto_min is not None and not 0 < contacto_min <= 1:
        raise ValueError("contacto_min debe estar entre 0 y 1")
    if (q_adm is None) == (q_adm_func is None):
        raise ValueError("Indique q_adm o q_adm_func, pero no ambos")
    if P <= 0:
        raise ValueError("La carga axial de servicio debe ser positiva")

    B = B_min
    while B <= B_max + 1e-9:
        L = _redondear_arriba(B * relacion_LB, paso)
        qa = q_adm if q_adm is not None else q_adm_func(B, L)
        q_ef = qa - gamma_prom * Df
        if q_ef <= 0:
            raise ValueError("La presión admisible no alcanza para el peso del relleno")
        qmax, qmin = presiones(P, Mx, My, B, L)
        contacto = 1.0
        if contacto_min is not None and qmin < -1e-9 and abs(Mx) / P < B / 2 and abs(My) / P < L / 2:
            qmax, qmin, contacto = presiones_suelo(P, Mx, My, B, L)
        cabe = qmin >= -1e-9 and contacto >= (contacto_min or 1.0) - 1e-9
        if qmax <= q_ef + 1e-9 and cabe:
            return {"B": round(B, 3), "L": round(L, 3), "q_adm": qa,
                    "q_ef": q_ef, "q_max": qmax, "q_min": qmin, "contacto": contacto}
        B = round(B + paso, 6)
    raise ValueError(f"No se encontró una zapata con B <= {B_max} m")
