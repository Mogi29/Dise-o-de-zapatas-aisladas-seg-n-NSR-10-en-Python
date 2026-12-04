"""Capacidad axial de un pilote individual: resistencia por punta y por
fricción (fuste), con los factores de seguridad de la NSR-10.

Métodos (Das, "Principles of Foundation Engineering", capítulo 11):

Punta
- Meyerhof en arena (Ec. 11.15 a 11.17, Tabla 11.5):
  Qp = Ap q' Nq* <= Ap ql, con ql = 0.5 pa Nq* tan(phi').
- Meyerhof en arcilla (Ec. 11.18): Qp = 9 cu Ap.
- Vesić en arena (Ec. 11.19 a 11.28): Qp = Ap sigma'_o Nsigma*, con
  sigma'_o = (1 + 2 K0)/3 q' y Nsigma* función del índice de rigidez
  reducido Irr (la fórmula reproduce la Tabla 11.7).
- Vesić en arcilla (Ec. 11.31 a 11.35): Qp = Ap cu Nc*, con
  Nc* = 4/3 (ln Irr + 1) + pi/2 + 1 e Irr = Ir = 347 cu/pa - 33 <= 300.
- En suelos c'-phi' se suma c' Nc*, con Nc* = (N* - 1) cot(phi')
  (principio de estados correspondientes).
- Correlaciones con el SPT (Ec. 11.37 y 11.38): Meyerhof y Briaud.

Fuste
- Suelo con fricción: f = K sigma'_v tan(delta') (Ec. 11.41 y 11.42), con
  sigma'_v constante bajo la profundidad crítica L' = 15 D (Ec. 11.40).
  K por defecto según el tipo de pilote: K0 (preexcavado), 1.2 K0 (hincado
  de bajo desplazamiento) y 1.4 K0 (hincado de alto desplazamiento), que
  son los valores medios de los rangos que da Das; K0 = 1 - sen(phi').
- Arcilla (phi = 0): método alfa, f = alfa cu (Ec. 11.53), con alfa de la
  NSR-10 (Ec. H.4.7-3) o de la Tabla 11.10 de Das; método beta,
  f = (1 - sen phi_R) tan(phi_R) raíz(OCR) sigma'_v (Ec. 11.56 a 11.61);
  método lambda, f_prom = lambda (sigma'_prom + 2 cu_prom) (Tabla 11.9 y
  Ec. 11.52), solo si todo el fuste está en arcilla.
- Correlaciones con el SPT (Ec. 11.45 a 11.47).

NSR-10
- H.4.4: la punta y la fricción se evalúan por separado; un pilote no
  trabaja a tracción a menos que se diseñe para ello.
- H.4.7.1, Tabla H.4.7-1: factor de seguridad indirecto de la punta
  (3.0, 2.5 o 1.5 según la condición de carga).
- H.4.7.2: la resistencia en la interfaz es tau_L = 2/3 tau_F (Ec. H.4.7-2)
  salvo que ensayos de la obra digan otra cosa, es decir
  tan(delta') = 2/3 tan(phi') y adhesión 2/3 c'; en arcilla no drenada
  tau_L = alfa Su (Ec. H.4.7-3). El factor de seguridad del fuste se toma
  igual al FS_BM de diseño de la Tabla H.2.4-1 (1.50, 1.25 o 1.10).
- H.4.4.1: punta y fricción con factores de seguridad diferentes:
  Q_adm = Qp/FS_punta + Qs/FS_fuste.
- H.4.4.2: la fricción negativa se tiene en cuenta. Aquí, por encima de la
  profundidad z_neutro el suelo baja más que el pilote: ese tramo no aporta
  resistencia y su fricción es una carga de arrastre Qn que se resta.

Unidades: m, kN, kPa, grados. Profundidades z desde la superficie del
perfil hacia abajo.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from ..suelo.perfil import Estrato, PerfilSuelo
from .geometria import TIPOS, Pilote

PA = 100.0  # presión atmosférica [kPa], como en Das y en la NSR-10

# Tabla 11.5 de Das: Nq* de Meyerhof según phi' [grados]
_NQ_MEYERHOF = {
    20: 12.4, 21: 13.8, 22: 15.5, 23: 17.9, 24: 21.4, 25: 26.0, 26: 29.5, 27: 34.0,
    28: 39.7, 29: 46.5, 30: 56.7, 31: 68.2, 32: 81.0, 33: 96.0, 34: 115.0, 35: 143.0,
    36: 168.0, 37: 194.0, 38: 231.0, 39: 276.0, 40: 346.0, 41: 420.0, 42: 525.0,
    43: 650.0, 44: 780.0, 45: 930.0,
}
# Tabla 11.9 de Das: lambda según la longitud embebida L [m]
_LAMBDA = [(0, 0.5), (5, 0.336), (10, 0.245), (15, 0.200), (20, 0.173), (25, 0.150),
           (30, 0.136), (35, 0.132), (40, 0.127), (50, 0.118), (60, 0.113), (70, 0.110),
           (90, 0.110)]
# Tabla 11.10 de Das: alfa según cu/pa
_ALFA_DAS = [(0.1, 1.00), (0.2, 0.92), (0.3, 0.82), (0.4, 0.74), (0.6, 0.62), (0.8, 0.54),
             (1.0, 0.48), (1.2, 0.42), (1.4, 0.40), (1.6, 0.38), (1.8, 0.36), (2.0, 0.35),
             (2.4, 0.34), (2.8, 0.34)]
# K = factor * K0 según el tipo de pilote (valor medio de los rangos de Das)
FACTOR_K = {"preexcavado": 1.0, "hincado_bajo": 1.2, "hincado": 1.4}

CONDICIONES = {
    "normal": "Carga muerta + carga viva normal",
    "maxima": "Carga muerta + carga viva máxima",
    "sismo": "Carga muerta + carga viva normal + sismo de diseño seudoestático",
}
FS_PUNTA_NSR10 = {"normal": 3.0, "maxima": 2.5, "sismo": 1.5}  # Tabla H.4.7-1
FS_FUSTE_NSR10 = {"normal": 1.50, "maxima": 1.25, "sismo": 1.10}  # Tabla H.2.4-1 (FS_BM, diseño)

METODOS_PUNTA = {"meyerhof": "Meyerhof", "vesic": "Vesić"}
METODOS_ARCILLA = {
    "alfa_nsr10": "alfa de la NSR-10 (Ec. H.4.7-3)",
    "alfa_das": "alfa de la Tabla 11.10 de Das",
    "beta": "beta (esfuerzos efectivos)",
    "lambda": "lambda (todo el fuste en arcilla)",
}

_TOL = 1e-6


def _interpolar(tabla, x: float) -> float:
    """Interpolación lineal en una tabla [(x, y), ...]; fuera de ella se
    toma el valor del extremo."""
    if x <= tabla[0][0]:
        return tabla[0][1]
    for (x1, y1), (x2, y2) in zip(tabla, tabla[1:]):
        if x <= x2:
            return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    return tabla[-1][1]


def _numero(v: float) -> str:
    """Número para la memoria: sin notación científica en valores grandes."""
    return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:.3g}"


def _nombre(estrato: Estrato, perfil: PerfilSuelo) -> str:
    return estrato.nombre or f"Estrato {perfil.estratos.index(estrato) + 1}"


# ---------------------------------------------------------------------------
# Factores
# ---------------------------------------------------------------------------

def nq_meyerhof(phi: float) -> float:
    """Nq* de Meyerhof (Tabla 11.5 de Das), interpolado en escala
    logarítmica entre grados enteros. Válido para phi' de 20° a 45°."""
    if phi < 20 - _TOL or phi > 45 + _TOL:
        raise ValueError(f"Meyerhof (Tabla 11.5 de Das) cubre phi' de 20° a 45°; phi' = {phi:g}°. "
                         "Use el método de Vesić.")
    phi = min(max(phi, 20.0), 45.0)
    i = min(int(math.floor(phi)), 44)
    t = phi - i
    return math.exp((1 - t) * math.log(_NQ_MEYERHOF[i]) + t * math.log(_NQ_MEYERHOF[i + 1]))


def poisson_vesic(phi: float) -> float:
    """mu_s = 0.1 + 0.3 (phi' - 25)/20 (Das, Ec. 11.27; 25° <= phi' <= 45°).
    Fuera de ese rango se toma el valor del extremo."""
    return 0.1 + 0.3 * min(max((phi - 25) / 20, 0.0), 1.0)


def deformacion_vesic(phi: float, q: float) -> float:
    """Deformación volumétrica media en la zona plástica,
    Delta = 0.005 (1 - (phi' - 25)/20) q'/pa (Das, Ec. 11.28)."""
    return 0.005 * (1 - min(max((phi - 25) / 20, 0.0), 1.0)) * q / PA


def n_sigma_vesic(phi: float, Irr: float) -> float:
    """Nsigma* de Vesić para phi' [grados] e índice de rigidez reducido Irr:
    3/(3 - sen phi) exp[(pi/2 - phi) tan phi] tan2(45 + phi/2)
    Irr^(4 sen phi / (3 (1 + sen phi))). Reproduce la Tabla 11.7 de Das."""
    r = math.radians(phi)
    s = math.sin(r)
    return (3 / (3 - s) * math.exp((math.pi / 2 - r) * math.tan(r))
            * math.tan(math.pi / 4 + r / 2) ** 2 * Irr ** (4 * s / (3 * (1 + s))))


def nc_vesic(Irr: float) -> float:
    """Nc* = 4/3 (ln Irr + 1) + pi/2 + 1 (Vesić, arcilla con phi = 0)."""
    return 4 / 3 * (math.log(Irr) + 1) + math.pi / 2 + 1


def rigidez_arcilla(cu: float) -> float:
    """Ir = 347 cu/pa - 33 <= 300 (Das, Ec. 11.35), y al menos 1."""
    return min(max(347 * cu / PA - 33, 1.0), 300.0)


def k_lateral(tipo: str, phi: float) -> float:
    """K por defecto para la fricción en suelos con fricción: factor * K0,
    con K0 = 1 - sen(phi') y el factor según el tipo de pilote."""
    if tipo not in FACTOR_K:
        raise ValueError(f"Tipo de pilote desconocido: {tipo}.")
    return FACTOR_K[tipo] * (1 - math.sin(math.radians(phi)))


def alfa_nsr10(su: float) -> float:
    """alfa = 0.2 + 0.8 exp[0.35 - 2 Su/PA] <= 1.0 (NSR-10, Ec. H.4.7-3)."""
    return min(1.0, 0.2 + 0.8 * math.exp(0.35 - 2 * su / PA))


def alfa_das(cu: float) -> float:
    """alfa de la Tabla 11.10 de Das (Terzaghi, Peck y Mesri), interpolado
    según cu/pa."""
    return _interpolar(_ALFA_DAS, cu / PA)


def beta_arcilla(phi_R: float, ocr: float = 1.0) -> float:
    """beta = (1 - sen phi_R) tan(phi_R) raíz(OCR) (Das, Ec. 11.56 a 11.61).
    phi_R: ángulo de fricción drenado de la arcilla remoldeada [grados]."""
    r = math.radians(phi_R)
    return (1 - math.sin(r)) * math.tan(r) * math.sqrt(ocr)


def factor_lambda(L: float) -> float:
    """lambda según la longitud embebida L [m] (Tabla 11.9 de Das)."""
    return _interpolar(_LAMBDA, L)


# ---------------------------------------------------------------------------
# Punta
# ---------------------------------------------------------------------------

def _sin_resistencia(estrato: Estrato):
    if estrato.phi <= 0 and estrato.c <= 0:
        raise ValueError("El estrato de la punta no tiene resistencia (c = 0 y phi = 0).")


def punta_meyerhof(estrato: Estrato, q: float, Ap: float) -> dict:
    """Resistencia por punta de Meyerhof. q: esfuerzo vertical efectivo en
    la punta [kPa]. Devuelve qp [kPa], Qp [kN] y los factores usados."""
    _sin_resistencia(estrato)
    if estrato.phi > 0:
        Nq = nq_meyerhof(estrato.phi)
        tan = math.tan(math.radians(estrato.phi))
        q_nq = q * Nq
        ql = 0.5 * PA * Nq * tan
        Nc = (Nq - 1) / tan
        qp = min(q_nq, ql) + estrato.c * Nc
        datos = {"qp": qp, "Qp": Ap * qp, "Nq*": Nq, "q'Nq*": q_nq, "ql": ql, "limitada": q_nq > ql}
        if estrato.c > 0:
            datos["Nc*"] = Nc
        return datos
    qp = 9 * estrato.c
    return {"qp": qp, "Qp": Ap * qp, "Nc*": 9.0, "limitada": False}


def punta_vesic(estrato: Estrato, q: float, Ap: float) -> dict:
    """Resistencia por punta de Vesić (expansión de cavidades). En suelos
    con fricción necesita el módulo E del estrato; en arcilla usa la
    correlación de Ir con cu."""
    _sin_resistencia(estrato)
    if estrato.phi > 0:
        if estrato.E is None:
            raise ValueError("El método de Vesić en suelos con fricción necesita el módulo E del "
                             "estrato de la punta (Das: Es = m pa, con m de 100 a 200 en arena suelta, "
                             "200 a 500 en media y 500 a 1000 en densa).")
        r = math.radians(estrato.phi)
        K0 = 1 - math.sin(r)
        sigma_o = (1 + 2 * K0) / 3 * q
        mu = poisson_vesic(estrato.phi)
        delta = deformacion_vesic(estrato.phi, q)
        Ir = estrato.E / (2 * (1 + mu) * q * math.tan(r))
        Irr = Ir / (1 + Ir * delta)
        Ns = n_sigma_vesic(estrato.phi, Irr)
        Nc = (Ns - 1) / math.tan(r)
        qp = sigma_o * Ns + estrato.c * Nc
        datos = {"qp": qp, "Qp": Ap * qp, "sigma'_o": sigma_o, "mu_s": mu, "Delta": delta,
                 "Ir": Ir, "Irr": Irr, "Nsigma*": Ns, "limitada": False}
        if estrato.c > 0:
            datos["Nc*"] = Nc
        return datos
    Irr = rigidez_arcilla(estrato.c)
    Nc = nc_vesic(Irr)
    qp = estrato.c * Nc
    return {"qp": qp, "Qp": Ap * qp, "Ir": Irr, "Irr": Irr, "Nc*": Nc, "limitada": False}


def punta_spt(N60: float, pilote: Pilote, metodo: str = "meyerhof") -> dict:
    """Resistencia por punta con el SPT. N60: promedio cerca de la punta
    (unos 10 D arriba y 5 D abajo).
    - meyerhof: qp = 0.4 pa N60 L/D <= 4 pa N60 (Das, Ec. 11.37)
    - briaud: qp = 19.7 pa N60^0.36 (Das, Ec. 11.38)"""
    if N60 <= 0:
        raise ValueError("N60 debe ser mayor que cero.")
    if metodo == "meyerhof":
        qp = min(0.4 * PA * N60 * pilote.L / pilote.D, 4 * PA * N60)
    elif metodo == "briaud":
        qp = 19.7 * PA * N60 ** 0.36
    else:
        raise ValueError(f"Método SPT desconocido: {metodo}.")
    return {"qp": qp, "Qp": pilote.Ap * qp}


def friccion_spt(N60: float, pilote: Pilote, metodo: str = "meyerhof") -> dict:
    """Fricción con el SPT. N60: promedio a lo largo del fuste.
    - meyerhof: f = 0.02 pa N60 en pilotes hincados de alto desplazamiento y
      0.01 pa N60 en los de bajo desplazamiento (Das, Ec. 11.45 y 11.46)
    - briaud: f = 0.224 pa N60^0.29 (Das, Ec. 11.47)
    Son correlaciones para pilotes hincados."""
    if N60 <= 0:
        raise ValueError("N60 debe ser mayor que cero.")
    if metodo == "meyerhof":
        f = (0.02 if pilote.tipo == "hincado" else 0.01) * PA * N60
    elif metodo == "briaud":
        f = 0.224 * PA * N60 ** 0.29
    else:
        raise ValueError(f"Método SPT desconocido: {metodo}.")
    return {"f": f, "Qs": pilote.p * pilote.L * f}


# ---------------------------------------------------------------------------
# Resultado
# ---------------------------------------------------------------------------

@dataclass
class ResultadoPilote:
    pilote: Pilote
    metodo_punta: str
    metodo_arcilla: str
    condicion: str
    estrato_punta: str
    sigma_punta: float  # esfuerzo vertical efectivo en la punta [kPa]
    punta: dict  # qp, Qp y factores del método de punta
    tramos: list[dict]  # tramos del fuste con su fricción
    Qs: float  # fricción positiva última [kN]
    Qn: float  # carga de arrastre por fricción negativa [kN]
    FS_punta: float
    FS_fuste: float
    z_critica: Optional[float] = None
    z_neutro: Optional[float] = None
    avisos: list[str] = field(default_factory=list)

    @property
    def Qp(self) -> float:
        return self.punta["Qp"]

    @property
    def Qu(self) -> float:
        """Capacidad última Qp + Qs [kN]."""
        return self.Qp + self.Qs

    @property
    def Q_adm(self) -> float:
        """Capacidad admisible Qp/FS_punta + Qs/FS_fuste [kN]."""
        return self.Qp / self.FS_punta + self.Qs / self.FS_fuste

    @property
    def Q_adm_neta(self) -> float:
        """Capacidad admisible menos la carga de arrastre [kN]."""
        return self.Q_adm - self.Qn

    @property
    def FS_global(self) -> float:
        """Qu / Q_adm: factor de seguridad global equivalente."""
        return self.Qu / self.Q_adm

    def curva_fuste(self) -> list[dict]:
        """Puntos (z, f, Q) para dibujar la fricción unitaria y la
        resistencia acumulada del fuste desde la cabeza. En el tramo de
        fricción negativa f y Q son negativos."""
        filas = []
        Q = 0.0
        for t in self.tramos:
            signo = -1.0 if t["negativa"] else 1.0
            filas.append({"z": t["z_sup"], "f": signo * t["f_sup"], "Q": Q})
            Q += signo * t["Q"]
            filas.append({"z": t["z_inf"], "f": signo * t["f_inf"], "Q": Q})
        return filas

    def resumen(self) -> str:
        pil = self.pilote
        lineas = ["CAPACIDAD AXIAL DE UN PILOTE INDIVIDUAL (NSR-10 H.4.4 y H.4.7)", pil.resumen(), ""]
        lineas.append(f"Punta en {self.estrato_punta}, z = {pil.z_punta:.2f} m, "
                      f"sigma'_v = {self.sigma_punta:.1f} kPa")
        detalle = ", ".join(f"{k} = {_numero(v)}" for k, v in self.punta.items()
                            if k not in ("qp", "Qp", "limitada") and isinstance(v, float))
        lineas.append(f"Método de punta: {METODOS_PUNTA.get(self.metodo_punta, self.metodo_punta)}"
                      + (f" ({detalle})" if detalle else ""))
        lineas.append(f"qp = {self.punta['qp']:.1f} kPa, Qp = {self.Qp:.1f} kN")
        lineas.append("")
        lineas.append(f"Fuste (arcillas: {METODOS_ARCILLA.get(self.metodo_arcilla, self.metodo_arcilla)})")
        if self.z_critica is not None:
            lineas.append(f"Profundidad crítica para la fricción en suelos con fricción: {self.z_critica:.2f} m")
        lineas.append(f"{'z sup':>6} {'z inf':>6}  {'estrato':<16} {'método':<30} "
                      f"{'f sup':>7} {'f inf':>7} {'Q [kN]':>9}")
        for t in self.tramos:
            marca = " (negativa)" if t["negativa"] else ""
            lineas.append(f"{t['z_sup']:6.2f} {t['z_inf']:6.2f}  {t['estrato'][:16]:<16} "
                          f"{t['metodo'][:30]:<30} {t['f_sup']:7.1f} {t['f_inf']:7.1f} "
                          f"{t['Q']:9.1f}{marca}")
        lineas.append(f"Qs = {self.Qs:.1f} kN" + (f", carga de arrastre Qn = {self.Qn:.1f} kN"
                                                  if self.Qn > 0 else ""))
        lineas.append("")
        lineas.append(f"Condición: {CONDICIONES.get(self.condicion, self.condicion)}")
        lineas.append(f"Qu = Qp + Qs = {self.Qu:.1f} kN")
        lineas.append(f"Q_adm = Qp/{self.FS_punta:g} + Qs/{self.FS_fuste:g} = {self.Q_adm:.1f} kN "
                      f"(FS global equivalente {self.FS_global:.2f})")
        if self.Qn > 0:
            lineas.append(f"Q_adm neta = Q_adm - Qn = {self.Q_adm_neta:.1f} kN")
        if self.avisos:
            lineas.append("")
            lineas.extend(f"Aviso: {a}" for a in self.avisos)
        return "\n".join(lineas)


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------

def _profundidades(perfil: PerfilSuelo, pilote: Pilote, extras) -> list[float]:
    """Cabeza, punta y, entre ellas, fronteras de estratos, nivel freático y
    las profundidades extra. Entre dos consecutivas sigma'_v es lineal."""
    zs = [pilote.z_cabeza, pilote.z_punta]
    for z in list(perfil.profundidades_clave()) + [z for z in extras if z is not None]:
        if pilote.z_cabeza + _TOL < z < pilote.z_punta - _TOL:
            zs.append(z)
    zs.sort()
    unicas = [zs[0]]
    for z in zs[1:]:
        if z - unicas[-1] > _TOL:
            unicas.append(z)
    return unicas


def capacidad_pilote(perfil: PerfilSuelo, pilote: Pilote, metodo_punta: str = "meyerhof",
                     metodo_arcilla: str = "alfa_nsr10", K: Optional[float] = None,
                     relacion_delta: Optional[float] = None, phi_R: Optional[float] = None,
                     relacion_critica: Optional[float] = 15.0, z_neutro: Optional[float] = None,
                     condicion: str = "normal", FS_punta: Optional[float] = None,
                     FS_fuste: Optional[float] = None) -> ResultadoPilote:
    """Capacidad axial última y admisible de un pilote individual.

    metodo_punta: "meyerhof" o "vesic".
    metodo_arcilla: "alfa_nsr10", "alfa_das", "beta" o "lambda" (fricción en
        estratos con phi = 0; los estratos con phi > 0 usan K tan(delta')).
    K: coeficiente de presión lateral en suelos con fricción; si no se da,
        sale del tipo de pilote (K0, 1.2 K0 o 1.4 K0).
    relacion_delta: delta'/phi' (Das: 0.5 a 0.8). Si no se da, se usa la
        NSR-10: tan(delta') = 2/3 tan(phi').
    phi_R: ángulo de fricción drenado de la arcilla remoldeada, para beta.
    relacion_critica: la fricción en suelos con fricción deja de crecer a la
        profundidad relacion_critica * D (Das: 15 D). None para no limitarla.
    z_neutro: profundidad hasta la que actúa la fricción negativa (None o
        menor que la cabeza: no hay).
    condicion: "normal", "maxima" o "sismo" (factores de seguridad de la
        NSR-10); FS_punta y FS_fuste los reemplazan si se dan.
    """
    if metodo_punta not in METODOS_PUNTA:
        raise ValueError(f"Método de punta desconocido: {metodo_punta}.")
    if metodo_arcilla not in METODOS_ARCILLA:
        raise ValueError(f"Método para arcillas desconocido: {metodo_arcilla}.")
    if condicion not in CONDICIONES:
        raise ValueError(f"Condición de carga desconocida: {condicion}.")
    if pilote.z_punta > perfil.profundidad_total + _TOL:
        raise ValueError(f"La punta del pilote está a {pilote.z_punta:.2f} m y el perfil solo llega a "
                         f"{perfil.profundidad_total:.2f} m: alargue el último estrato.")
    if K is not None and K <= 0:
        raise ValueError("K debe ser mayor que cero.")
    if relacion_delta is not None and not 0 < relacion_delta <= 1:
        raise ValueError("delta'/phi' debe estar entre 0 y 1.")
    if metodo_arcilla == "beta" and (phi_R is None or not 0 < phi_R < 45):
        raise ValueError("El método beta necesita phi_R (ángulo de fricción drenado de la arcilla "
                         "remoldeada), entre 0° y 45°.")
    if any(fs is not None and fs <= 0 for fs in (FS_punta, FS_fuste)):
        raise ValueError("Los factores de seguridad deben ser mayores que cero.")
    if relacion_critica is not None and relacion_critica <= 0:
        raise ValueError("La relación de profundidad crítica debe ser mayor que cero.")

    avisos: list[str] = []

    # Punta
    z_p = pilote.z_punta
    estrato_p = perfil.estrato_en(z_p)
    q = perfil.esfuerzo_efectivo(z_p)
    punta = (punta_meyerhof if metodo_punta == "meyerhof" else punta_vesic)(estrato_p, q, pilote.Ap)
    if punta.get("limitada"):
        avisos.append(f"La punta quedó limitada por ql = 0.5 pa Nq* tan(phi') = {punta['ql']:.0f} kPa "
                      "(Das, Ec. 11.17).")
    if estrato_p.phi > 0 and estrato_p.c > 0:
        avisos.append("En la punta se suma el aporte de la cohesión c' Nc*, con Nc* = (N* - 1) cot(phi').")
    if metodo_punta == "vesic" and estrato_p.phi > 0 and not 25 <= estrato_p.phi <= 45:
        avisos.append("Las expresiones de mu_s y Delta de Vesić son para phi' entre 25° y 45°; "
                      "se usó el valor del extremo.")
    frontera = 0.0
    for e in perfil.estratos[:-1]:
        frontera += e.espesor
        if z_p + _TOL < frontera < z_p + 4 * pilote.D:
            avisos.append(f"Hay un cambio de estrato a {frontera - z_p:.2f} m debajo de la punta (menos "
                          "de 4 D). Si el estrato de abajo es más débil, la resistencia por punta puede "
                          "ser menor.")
            break

    # Fuste
    z_crit = relacion_critica * pilote.D if relacion_critica is not None else None
    # la profundidad crítica solo parte el fuste si cae en un suelo con fricción
    corte_crit = (z_crit if z_crit is not None and z_crit < perfil.profundidad_total
                  and perfil.estrato_en(z_crit).phi > 0 else None)
    zs = _profundidades(perfil, pilote, [corte_crit, z_neutro])
    lam = None
    if metodo_arcilla == "lambda":
        lam = _lambda_fuste(perfil, pilote, zs)

    def friccion(estrato: Estrato, z: float) -> tuple[float, str]:
        if estrato.phi > 0:
            zc = min(z, z_crit) if z_crit is not None else z
            sigma = perfil.esfuerzo_efectivo(zc)
            K_ = K if K is not None else k_lateral(pilote.tipo, estrato.phi)
            if relacion_delta is not None:
                tan_d = math.tan(math.radians(relacion_delta * estrato.phi))
                desc = f"K = {K_:.2f}, delta = {relacion_delta:g} phi"
            else:
                tan_d = 2 / 3 * math.tan(math.radians(estrato.phi))
                desc = f"K = {K_:.2f}, tan d = 2/3 tan phi"
            return K_ * sigma * tan_d + 2 / 3 * estrato.c, desc
        if estrato.c > 0:
            if lam is not None:
                return lam["f"], f"lambda = {lam['lambda']:.3f}"
            if metodo_arcilla == "alfa_nsr10":
                a = alfa_nsr10(estrato.c)
                return a * estrato.c, f"alfa NSR = {a:.3f}"
            if metodo_arcilla == "alfa_das":
                a = alfa_das(estrato.c)
                return a * estrato.c, f"alfa Das = {a:.3f}"
            b = beta_arcilla(phi_R, estrato.ocr)
            return b * perfil.esfuerzo_efectivo(z), f"beta = {b:.3f}"
        return 0.0, "sin resistencia"

    tramos = []
    hay_c_phi = hay_friccion = False
    for za, zb in zip(zs, zs[1:]):
        estrato = perfil.estrato_en((za + zb) / 2)
        hay_friccion = hay_friccion or estrato.phi > 0
        hay_c_phi = hay_c_phi or (estrato.phi > 0 and estrato.c > 0)
        fa, desc = friccion(estrato, za)
        fb, _ = friccion(estrato, zb)
        tramos.append({
            "z_sup": za, "z_inf": zb, "estrato": _nombre(estrato, perfil), "metodo": desc,
            "f_sup": fa, "f_inf": fb, "Q": pilote.p * (fa + fb) / 2 * (zb - za),
            "negativa": z_neutro is not None and zb <= z_neutro + _TOL,
        })
    Qs = sum(t["Q"] for t in tramos if not t["negativa"])
    Qn = sum(t["Q"] for t in tramos if t["negativa"])

    if hay_c_phi:
        avisos.append("En los estratos con c' y phi' la fricción incluye la adhesión 2/3 c' "
                      "(NSR-10, Ec. H.4.7-2).")
    if Qn > 0:
        avisos.append(f"Fricción negativa hasta z = {min(z_neutro, z_p):.2f} m: ese tramo no aporta "
                      f"resistencia y carga el pilote con Qn = {Qn:.0f} kN.")
    if z_neutro is not None and z_neutro >= z_p - _TOL:
        avisos.append("La fricción negativa cubre todo el fuste: el pilote trabaja solo por punta.")

    return ResultadoPilote(
        pilote=pilote, metodo_punta=metodo_punta, metodo_arcilla=metodo_arcilla, condicion=condicion,
        estrato_punta=_nombre(estrato_p, perfil), sigma_punta=q, punta=punta, tramos=tramos,
        Qs=Qs, Qn=Qn,
        FS_punta=FS_punta if FS_punta is not None else FS_PUNTA_NSR10[condicion],
        FS_fuste=FS_fuste if FS_fuste is not None else FS_FUSTE_NSR10[condicion],
        z_critica=z_crit if z_crit is not None and z_crit < z_p and hay_friccion else None,
        z_neutro=z_neutro, avisos=avisos,
    )


def _lambda_fuste(perfil: PerfilSuelo, pilote: Pilote, zs: list[float]) -> dict:
    """Método lambda: f_prom = lambda (sigma'_prom + 2 cu_prom), con los
    promedios ponderados por espesor a lo largo del fuste (Das, Ec. 11.52)."""
    area_sigma = area_cu = 0.0
    for za, zb in zip(zs, zs[1:]):
        estrato = perfil.estrato_en((za + zb) / 2)
        if estrato.phi > 0 or estrato.c <= 0:
            raise ValueError("El método lambda solo aplica si todo el fuste está en arcilla (phi = 0, "
                             "cu > 0). Use alfa o beta.")
        area_sigma += (perfil.esfuerzo_efectivo(za) + perfil.esfuerzo_efectivo(zb)) / 2 * (zb - za)
        area_cu += estrato.c * (zb - za)
    L = pilote.L
    lam = factor_lambda(L)
    sigma_prom, cu_prom = area_sigma / L, area_cu / L
    return {"lambda": lam, "sigma_prom": sigma_prom, "cu_prom": cu_prom,
            "f": lam * (sigma_prom + 2 * cu_prom)}
