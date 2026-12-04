"""Estabilidad de taludes con superficies de falla circulares (método de dovelas).

Geometría: talud simple de altura H e inclinación beta. El pie está en
(0, 0), la corona en (H / tan beta, H); el terreno es horizontal a la
izquierda del pie (y = 0) y a la derecha de la corona (y = H). La masa
desliza hacia la izquierda.

El suelo es un PerfilSuelo con profundidades medidas desde la corona
(estratos horizontales; la elevación de un punto es y = H - z). El nivel
freático es horizontal a la profundidad perfil.nivel_freatico bajo la
corona y la presión de poros en la base de cada dovela es hidrostática.

Para cada dovela i (ancho b, peso W, ángulo de la base alpha, longitud de
la base l = b / cos alpha, presión de poros u):
- Fellenius (ordinario):
      FS = suma[c l + (W cos a - u l) tan phi] / suma[W sen a]
- Bishop simplificado:
      FS = suma{[c b + (W - u b) tan phi] / m_a} / suma[W sen a],
      m_a = cos a + sen a tan phi / FS   (se itera)
- Spencer (equilibrio completo, fuerzas entre dovelas paralelas, inclinadas
  theta respecto a la horizontal). En cada dovela la resultante de las
  fuerzas entre dovelas es
      Q = [c l + (W cos a - u l) tan phi - FS W sen a] / (FS m),
      m = cos(a - theta) + sen(a - theta) tan phi / FS
  y se exige equilibrio de fuerzas (suma Q = 0) y de momentos respecto al
  centro (suma Q cos(a - theta) = 0). Para cada theta se obtiene un FS de
  fuerzas y uno de momentos; se busca el theta en que coinciden. Con
  theta = 0 el FS de momentos es el de Bishop (con u l en vez de u b).
  Con phi = 0 en toda la superficie el FS de momentos no depende de theta
  y es el exacto (suma c l / suma W sen a); en círculos profundos la
  ecuación de fuerzas puede no tener solución, así que se devuelve ese FS.
Con phi = 0 los tres métodos coinciden.

Limitaciones: nivel freático horizontal a la altura del pie o más abajo
(no hay red de flujo dentro del talud), sin cargas externas ni sismo.

Referencia: Das, "Fundamentos de ingeniería geotécnica", capítulo de
estabilidad de taludes. Unidades: m, kN/m3, kPa, grados; fuerzas por metro.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..suelo import PerfilSuelo


@dataclass
class Talud:
    H: float
    beta: float  # grados
    perfil: PerfilSuelo

    def __post_init__(self):
        if self.H <= 0 or not 0 < self.beta <= 90:
            raise ValueError("H debe ser positiva y beta estar entre 0 y 90 grados")
        if self.perfil.profundidad_total <= self.H + 1e-9:
            raise ValueError(
                f"El perfil llega a {self.perfil.profundidad_total:g} m bajo la corona y debe pasar "
                f"de la altura del talud (H = {self.H:g} m) para que los círculos puedan cortar el pie."
            )
        nf = self.perfil.nivel_freatico
        if nf is not None and nf < self.H:
            raise ValueError(
                "El nivel freático debe estar a la altura del pie o más abajo "
                f"(profundidad >= H = {self.H} m bajo la corona): con un nivel horizontal "
                "más alto el agua aflora en la cara del talud y este modelo no representa ese flujo."
            )

    @property
    def x_corona(self) -> float:
        return self.H / math.tan(math.radians(self.beta)) if self.beta < 90 else 0.0

    def superficie(self, x: float) -> float:
        """Elevación del terreno en x."""
        if x <= 0:
            return 0.0
        if x >= self.x_corona:
            return self.H
        return x * math.tan(math.radians(self.beta))

    def profundidad(self, y: float) -> float:
        """Profundidad bajo la corona de un punto de elevación y."""
        return self.H - y


@dataclass(frozen=True)
class Circulo:
    xc: float
    yc: float
    R: float

    def base(self, x: float) -> float:
        """Elevación del arco inferior en x."""
        return self.yc - math.sqrt(max(self.R ** 2 - (x - self.xc) ** 2, 0.0))


def _limites(talud: Talud, c: Circulo, muestras: int = 400) -> tuple[float, float] | None:
    """Abscisas de los extremos de la superficie de falla: el tramo continuo
    del arco bajo el terreno que sale por el lado de la corona. Si el arco
    toca el terreno en el pie (círculo de pie con el punto más bajo a la
    izquierda del pie), la superficie termina ahí. None si no corta."""
    tol = 1e-6
    x0, x1 = c.xc - c.R, c.xc + c.R
    xs = sorted({x0 + (x1 - x0) * i / muestras for i in range(muestras + 1)}
                | {x for x in (0.0, talud.x_corona) if x0 < x < x1})

    def adentro(x):
        return talud.superficie(x) - c.base(x) > tol

    dentro = [adentro(x) for x in xs]
    if not any(dentro):
        return None
    i1 = len(dentro) - 1 - dentro[::-1].index(True)
    i0 = i1
    while i0 > 0 and dentro[i0 - 1]:
        i0 -= 1
    if i0 == 0 or i1 == len(xs) - 1:
        # el arco inferior llega a la vertical sin salir a la superficie:
        # la masa no queda limitada por el círculo (centro demasiado bajo)
        return None

    def biseccion(afuera, dentro_):
        for _ in range(60):
            m = (afuera + dentro_) / 2
            if adentro(m):
                dentro_ = m
            else:
                afuera = m
        return (afuera + dentro_) / 2

    return biseccion(xs[i0 - 1], xs[i0]), biseccion(xs[i1 + 1], xs[i1])


def dovelas(talud: Talud, c: Circulo, n: int = 40) -> list[dict]:
    """Divide la masa deslizante en n dovelas de igual ancho."""
    lim = _limites(talud, c)
    if lim is None:
        raise ValueError("El círculo no corta el talud")
    xa, xb = lim
    p = talud.perfil
    b = (xb - xa) / n
    filas = []
    for i in range(n):
        xm = xa + (i + 0.5) * b
        ys, yb = talud.superficie(xm), c.base(xm)
        if ys - yb <= 0:
            continue
        z_top, z_base = talud.profundidad(ys), talud.profundidad(yb)
        if z_base > p.profundidad_total + 1e-9:
            raise ValueError("El círculo pasa por debajo del perfil de suelo")
        W = (p.esfuerzo_total(z_base) - p.esfuerzo_total(z_top)) * b
        alpha = math.asin(max(-1.0, min(1.0, (xm - c.xc) / c.R)))
        # longitud exacta del tramo de arco (b / cos alpha la subestima en las
        # dovelas muy inclinadas)
        s1 = math.asin(max(-1.0, min(1.0, (xm - b / 2 - c.xc) / c.R)))
        s2 = math.asin(max(-1.0, min(1.0, (xm + b / 2 - c.xc) / c.R)))
        e = p.estrato_en(z_base)
        filas.append({"x": xm, "b": b, "h": ys - yb, "W": W, "alpha": alpha,
                      "l": c.R * (s2 - s1), "u": p.presion_poros(z_base),
                      "c": e.c, "phi": e.phi})
    return filas


def fs_fellenius(talud: Talud, c: Circulo, n: int = 40) -> float:
    filas = dovelas(talud, c, n)
    resiste = mueve = 0.0
    for d in filas:
        t = math.tan(math.radians(d["phi"]))
        N_ef = max(d["W"] * math.cos(d["alpha"]) - d["u"] * d["l"], 0.0)
        resiste += d["c"] * d["l"] + N_ef * t
        mueve += d["W"] * math.sin(d["alpha"])
    if mueve <= 0:
        return math.inf
    return resiste / mueve


def fs_bishop(talud: Talud, c: Circulo, n: int = 40, tol: float = 1e-6) -> float:
    filas = dovelas(talud, c, n)
    mueve = sum(d["W"] * math.sin(d["alpha"]) for d in filas)
    if mueve <= 0:
        return math.inf
    FS = fs_fellenius(talud, c, n)
    for _ in range(100):
        resiste = 0.0
        for d in filas:
            t = math.tan(math.radians(d["phi"]))
            m_a = math.cos(d["alpha"]) + math.sin(d["alpha"]) * t / FS
            if d["alpha"] < 0 and m_a < 0.2:
                # dovelas del pie con base muy inclinada hacia arriba: m_a tiende a
                # cero y pierde sentido físico; se limita a 0.2 (Whitman y Bailey)
                m_a = 0.2
            # c * l * cos(a) es c * b con la longitud exacta del arco: con phi = 0
            # el término resistente queda c * l, igual que en Fellenius
            b_ef = d["l"] * math.cos(d["alpha"])
            resiste += (d["c"] * b_ef + max(d["W"] - d["u"] * d["b"], 0.0) * t) / m_a
        nuevo = resiste / mueve
        if abs(nuevo - FS) < tol:
            return nuevo
        FS = nuevo
    return FS


def _fs_spencer_theta(filas: list[dict], theta: float, FS: float, momentos: bool,
                      tol: float = 1e-7) -> float:
    """FS que cumple el equilibrio de momentos (o de fuerzas) con theta fija,
    por sustitución sucesiva como en Bishop."""
    for _ in range(200):
        resiste = mueve = 0.0
        for d in filas:
            a, t = d["alpha"], math.tan(math.radians(d["phi"]))
            m = math.cos(a - theta) + math.sin(a - theta) * t / FS
            if a < 0 and m < 0.2:
                m = 0.2  # mismo límite que en Bishop para las dovelas del pie
            brazo = math.cos(a - theta) if momentos else 1.0
            N_ef = max(d["W"] * math.cos(a) - d["u"] * d["l"], 0.0)
            resiste += (d["c"] * d["l"] + N_ef * t) * brazo / m
            mueve += d["W"] * math.sin(a) * brazo / m
        if mueve <= 0:
            return math.inf
        nuevo = resiste / mueve
        if abs(nuevo - FS) < tol:
            return nuevo
        FS = nuevo
    return FS


def spencer(talud: Talud, c: Circulo, n: int = 40) -> dict:
    """Método de Spencer: {"FS", "theta" [grados], "FS_momentos_0"} donde
    FS_momentos_0 es el FS de momentos con theta = 0 (theta es None con phi = 0)."""
    filas = dovelas(talud, c, n)
    if sum(d["W"] * math.sin(d["alpha"]) for d in filas) <= 0:
        return {"FS": math.inf, "theta": 0.0, "FS_momentos_0": math.inf}
    FS0 = fs_fellenius(talud, c, n)
    if all(d["phi"] == 0 for d in filas):
        return {"FS": FS0, "theta": None, "FS_momentos_0": FS0}

    def diferencia(th):
        Fm = _fs_spencer_theta(filas, th, FS0, True)
        return Fm - _fs_spencer_theta(filas, th, Fm, False), Fm

    # primer cambio de signo de la diferencia, desde theta = 0 hacia 60° y luego hacia -10°
    F0 = diferencia(0.0)
    for tramo in ((5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60), (-5, -10)):
        a, (fa, Fm) = 0.0, F0
        for g in tramo:
            if abs(fa) < 1e-9:
                return {"FS": Fm, "theta": math.degrees(a), "FS_momentos_0": F0[1]}
            b = math.radians(g)
            fb, Fm = diferencia(b)
            if (fa > 0) != (fb > 0):
                for _ in range(60):  # bisección
                    mitad = (a + b) / 2
                    fm, Fm = diferencia(mitad)
                    if (fm > 0) == (fa > 0):
                        a, fa = mitad, fm
                    else:
                        b = mitad
                return {"FS": Fm, "theta": math.degrees((a + b) / 2), "FS_momentos_0": F0[1]}
            a, fa = b, fb
    raise ValueError("Spencer no encontró un ángulo theta entre -10° y 60° que cumpla los dos equilibrios")


def fs_spencer(talud: Talud, c: Circulo, n: int = 40) -> float:
    return spencer(talud, c, n)["FS"]


def buscar_circulo_critico(talud: Talud, metodo: str = "bishop", divisiones: int = 15,
                           n: int = 30) -> dict:
    """Búsqueda en malla del círculo de menor FS.

    Centros en una malla sobre el talud (x entre -1.0 H y x_corona + 0.5 H,
    y entre 0.5 H y 3.0 H); los centros bajos generan círculos que salen por
    la cara del talud. Para cada centro se prueban círculos que pasan
    por el pie y por puntos bajo el pie (hasta la base del perfil), y la
    malla se refina dos veces alrededor del mejor centro.

    Con metodo = "spencer" la búsqueda se hace con Bishop (mucho más rápido)
    y el FS de Spencer se calcula en el círculo crítico de Bishop: en
    superficies circulares los dos métodos dan FS y círculos muy parecidos.
    """
    funcion = {"bishop": fs_bishop, "fellenius": fs_fellenius, "spencer": fs_bishop}.get(metodo)
    if funcion is None:
        raise ValueError("metodo debe ser 'bishop', 'fellenius' o 'spencer'")
    H, xcor = talud.H, talud.x_corona
    fondo = talud.perfil.profundidad_total - H  # profundidad disponible bajo el pie
    profundidades = [d for d in (0.0, 0.1 * H, 0.25 * H, 0.5 * H, 0.75 * H, 1.0 * H)
                     if d <= fondo - 1e-6]

    def evaluar(xc, yc):
        mejor = None
        for d in profundidades:
            R = math.hypot(xc, yc + d)
            circ = Circulo(xc, yc, R)
            try:
                fs = funcion(talud, circ, n)
            except ValueError:
                continue
            if mejor is None or fs < mejor[0]:
                mejor = (fs, circ)
        return mejor

    x_min, x_max = -1.0 * H, xcor + 0.5 * H
    y_min, y_max = 0.5 * H, 3.0 * H
    mejor = None
    for _ in range(3):
        for i in range(divisiones + 1):
            for j in range(divisiones + 1):
                xc = x_min + (x_max - x_min) * i / divisiones
                yc = y_min + (y_max - y_min) * j / divisiones
                r = evaluar(xc, yc)
                if r and (mejor is None or r[0] < mejor[0]):
                    mejor = r
        if mejor is None:
            raise ValueError("No se encontró ningún círculo válido")
        # refinar alrededor del mejor centro
        dx, dy = (x_max - x_min) / divisiones, (y_max - y_min) / divisiones
        c = mejor[1]
        x_min, x_max = c.xc - 2 * dx, c.xc + 2 * dx
        y_min, y_max = max(c.yc - 2 * dy, 0.25 * H), c.yc + 2 * dy
    # FS final con el número de dovelas por defecto (la búsqueda usa n por velocidad)
    circ = mejor[1]
    if metodo == "spencer":
        sp = spencer(talud, circ)
        return {"FS": sp["FS"], "theta": sp["theta"], "circulo": circ, "metodo": metodo,
                "limites": _limites(talud, circ)}
    return {"FS": funcion(talud, circ), "circulo": circ, "metodo": metodo, "limites": _limites(talud, circ)}
