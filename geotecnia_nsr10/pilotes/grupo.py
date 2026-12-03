"""Grupos de pilotes: eficiencia, capacidad del grupo según la NSR-10
(H.4.4.1), reparto de la carga entre los pilotes y asentamiento del grupo.

Geometría (Das, Figura 11.37): n1 x n2 pilotes iguales con separación s
entre centros. El bloque que los envuelve mide (n1 - 1) s + D por
(n2 - 1) s + D; Lg es el lado mayor y Bg el menor. Das: la separación
mínima en la práctica es 2.5 D, y lo usual es de 3 a 3.5 D.

Capacidad (NSR-10 H.4.4.1 b): la carga de falla del sistema suelo-pilotes es
la menor de
1) la suma de las capacidades de los pilotes individuales;
2) la capacidad de un bloque de terreno con la forma de la envolvente de
   los pilotes;
3) la suma de las capacidades de los grupos en que pueda subdividirse la
   cimentación, con la posible reducción por eficiencia. Aquí se aplica al
   grupo completo: eta n Q_individual, con eta <= 1 (Das, Ec. 11.117).

Eficiencia de pilotes de fricción (Das, Tabla 11.17 y Ec. 11.118):
Converse-Labarre, Los Angeles, Seiler y Keeney, y la del bloque
simplificado. Das advierte que son expresiones simplistas: en arenas
sueltas a medias la eficiencia real puede pasar de 1 (Figura 11.39, Kishida
y Meyerhof) y para pilotes de punta sobre roca se toma la suma de los
pilotes si la separación es al menos D + 300 mm (Das, 11.24). Por eso se
puede escoger "ninguna".

Bloque (Das, 11.21 y Ec. 11.118). Perímetro 2 (Lg + Bg):
- en arcilla (phi = 0) la falla es de suelo contra suelo y se usa la
  resistencia no drenada completa cu (Ec. 11.121);
- en suelos con fricción se usa la misma fricción unitaria del pilote, como
  en el bloque simplificado de Das.
Base, Lg Bg:
- en arcilla, cu Nc* con Nc* de la Figura 11.41 de Das, en función de L/Bg
  (aquí, profundidad de la base bajo la superficie sobre Bg) y de Lg/Bg;
- en suelos con fricción, la misma resistencia unitaria de punta del pilote.
Se usan los factores de seguridad de H.4.7 también en el bloque: la base con
el de la punta y el perímetro con el del fuste.

Fricción negativa: la carga de arrastre del grupo se toma como n Qn, la
suma de los pilotes. Es conservador, porque en realidad la limita el peso
del suelo encerrado por el grupo.

Reparto de la carga con un dado rígido (NSR-10 H.4.4.1, teoría de la
elasticidad): P_i = P/n + Mx x_i / suma(x^2) + My y_i / suma(y^2). Un pilote
en tracción no se cuenta como apoyo a menos que se diseñe para ello.

Asentamiento del grupo:
- elástico de Vesić (Das, Ec. 11.122): sg = raíz(Bg / D) se;
- elástico en arenas con el SPT, Meyerhof (Ec. 11.123 a 11.125):
  sg [mm] = 0.96 q raíz(Bg) I / N60, con q = Qg/(Lg Bg) en kPa e
  I = 1 - L/(8 Bg) >= 0.5;
- con el CPT (Ec. 11.126): sg = q Bg I / (2 qc);
- consolidación (Das, 11.23): la carga actúa a 2L/3 bajo la cabeza y se
  reparte 2:1, Delta sigma' = Qg / ((Bg + z)(Lg + z)).

Unidades: m, kN, kPa. x e y se miden desde el centro del grupo.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from ..asentamientos.consolidacion import asentamiento_capa
from ..suelo.perfil import PerfilSuelo
from .capacidad import ResultadoPilote, _interpolar, _nombre, capacidad_pilote
from .geometria import Pilote

EFICIENCIAS = {
    "converse_labarre": "Converse-Labarre",
    "los_angeles": "Los Angeles",
    "seiler_keeney": "Seiler y Keeney",
    "bloque": "Bloque simplificado (Das, Ec. 11.118)",
    "ninguna": "Sin reducción (eta = 1)",
}

PIE = 0.3048  # [m]

# Figura 11.41 de Das: Nc* de la base del bloque en arcilla. Valores leídos
# (digitalizados) de las curvas de Lg/Bg = 1, 2, 3 e infinito, cada 0.25 de
# L/Bg entre 0 y 5. Para L/Bg > 5 las curvas ya son planas.
_NC_X = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0, 3.25, 3.5, 3.75,
         4.0, 4.25, 4.5, 4.75, 5.0]
_NC_BLOQUE = {
    1: [6.26, 6.65, 7.04, 7.39, 7.70, 7.96, 8.18, 8.36, 8.50, 8.62, 8.71, 8.78, 8.84, 8.88, 8.92, 8.95,
        8.97, 8.98, 9.00, 9.00, 9.00],
    2: [5.74, 6.13, 6.51, 6.86, 7.16, 7.42, 7.62, 7.79, 7.92, 8.02, 8.11, 8.17, 8.22, 8.26, 8.29, 8.32,
        8.33, 8.35, 8.35, 8.36, 8.36],
    3: [5.52, 5.89, 6.26, 6.59, 6.89, 7.14, 7.35, 7.51, 7.65, 7.75, 7.84, 7.90, 7.95, 7.99, 8.01, 8.04,
        8.05, 8.06, 8.07, 8.08, 8.08],
    math.inf: [5.22, 5.54, 5.85, 6.15, 6.41, 6.63, 6.82, 6.98, 7.11, 7.22, 7.32, 7.39, 7.46, 7.51, 7.55,
               7.58, 7.60, 7.62, 7.63, 7.64, 7.65],
}

_TOL = 1e-9


# ---------------------------------------------------------------------------
# Geometría
# ---------------------------------------------------------------------------

@dataclass
class GrupoPilotes:
    """Grupo rectangular de n1 x n2 pilotes iguales.

    n1: número de pilotes en la dirección x; n2: en la dirección y.
    s: separación entre centros [m], la misma en las dos direcciones.
    """

    pilote: Pilote
    n1: int
    n2: int
    s: float

    def __post_init__(self):
        if int(self.n1) != self.n1 or int(self.n2) != self.n2 or self.n1 < 1 or self.n2 < 1:
            raise ValueError("El número de pilotes en cada dirección debe ser un entero mayor o igual a 1.")
        self.n1, self.n2 = int(self.n1), int(self.n2)
        if self.n < 2:
            raise ValueError("Un grupo necesita al menos dos pilotes.")
        if self.s <= self.pilote.D:
            raise ValueError(f"La separación entre centros ({self.s:.2f} m) debe ser mayor que D "
                             f"({self.pilote.D:.2f} m): los pilotes se tocarían.")

    @property
    def n(self) -> int:
        return self.n1 * self.n2

    @property
    def D(self) -> float:
        return self.pilote.D

    @property
    def ancho_x(self) -> float:
        """Lado del bloque en x: (n1 - 1) s + D [m]."""
        return (self.n1 - 1) * self.s + self.D

    @property
    def ancho_y(self) -> float:
        """Lado del bloque en y: (n2 - 1) s + D [m]."""
        return (self.n2 - 1) * self.s + self.D

    @property
    def Lg(self) -> float:
        """Lado mayor del bloque [m]."""
        return max(self.ancho_x, self.ancho_y)

    @property
    def Bg(self) -> float:
        """Lado menor (ancho) del bloque [m]."""
        return min(self.ancho_x, self.ancho_y)

    @property
    def perimetro_bloque(self) -> float:
        """2 (Lg + Bg) = 2 (n1 + n2 - 2) s + 4 D [m]."""
        return 2 * (self.Lg + self.Bg)

    @property
    def posiciones(self) -> list[tuple[float, float]]:
        """Coordenadas (x, y) de los centros desde el centro del grupo; x
        varía primero (pilote 1 en la esquina de x e y mínimos)."""
        return [((i - (self.n1 - 1) / 2) * self.s, (j - (self.n2 - 1) / 2) * self.s)
                for j in range(self.n2) for i in range(self.n1)]

    def resumen(self) -> str:
        return (f"Grupo de {self.n1} x {self.n2} = {self.n} pilotes, s = {self.s:.3f} m "
                f"(s/D = {self.s / self.D:.2f}); bloque de {self.ancho_x:.3f} m (x) por "
                f"{self.ancho_y:.3f} m (y)")


# ---------------------------------------------------------------------------
# Eficiencia (Das, Tabla 11.17 y Ec. 11.118)
# ---------------------------------------------------------------------------

def eficiencia_converse_labarre(n1: int, n2: int, D: float, s: float) -> float:
    """eta = 1 - [((n1 - 1) n2 + (n2 - 1) n1) / (90 n1 n2)] theta, con
    theta = arctan(D/s) en grados."""
    theta = math.degrees(math.atan(D / s))
    return 1 - ((n1 - 1) * n2 + (n2 - 1) * n1) / (90 * n1 * n2) * theta


def eficiencia_los_angeles(n1: int, n2: int, D: float, s: float) -> float:
    """eta = 1 - D/(pi s n1 n2) [n1 (n2 - 1) + n2 (n1 - 1) + raíz(2) (n1 - 1)(n2 - 1)]."""
    return 1 - D / (math.pi * s * n1 * n2) * (n1 * (n2 - 1) + n2 * (n1 - 1)
                                              + math.sqrt(2) * (n1 - 1) * (n2 - 1))


def eficiencia_seiler_keeney(n1: int, n2: int, s: float) -> float:
    """eta = 1 - [11 s / (7 (s^2 - 1))] [(n1 + n2 - 2)/(n1 + n2 - 1)] + 0.3/(n1 + n2),
    con s en pies (la fórmula es dimensional). s se da en metros."""
    s_pie = s / PIE
    if s_pie <= 1:
        raise ValueError("Seiler y Keeney necesita una separación mayor que 1 pie (0.305 m).")
    return (1 - 11 * s_pie / (7 * (s_pie ** 2 - 1)) * (n1 + n2 - 2) / (n1 + n2 - 1)
            + 0.3 / (n1 + n2))


def eficiencia_bloque(n1: int, n2: int, D: float, s: float, p: float) -> float:
    """Das, Ec. 11.118: eta = [2 (n1 + n2 - 2) s + 4 D] / (p n1 n2): fricción
    del perímetro del bloque sobre la suma de la de los pilotes (p es el
    perímetro de cada pilote)."""
    return (2 * (n1 + n2 - 2) * s + 4 * D) / (p * n1 * n2)


def eficiencias(grupo: GrupoPilotes) -> dict[str, Optional[float]]:
    """Eficiencia del grupo con cada método (sin limitarla a 1). None si el
    método no aplica a esa separación."""
    g = grupo
    try:
        sk = eficiencia_seiler_keeney(g.n1, g.n2, g.s)
    except ValueError:
        sk = None
    return {
        "converse_labarre": eficiencia_converse_labarre(g.n1, g.n2, g.D, g.s),
        "los_angeles": eficiencia_los_angeles(g.n1, g.n2, g.D, g.s),
        "seiler_keeney": sk,
        "bloque": eficiencia_bloque(g.n1, g.n2, g.D, g.s, g.pilote.p),
    }


# ---------------------------------------------------------------------------
# Bloque
# ---------------------------------------------------------------------------

def nc_bloque(relacion_profundidad: float, relacion_lados: float) -> float:
    """Nc* de la base del bloque en arcilla (Figura 11.41 de Das).

    relacion_profundidad: L/Bg, profundidad de la base sobre el ancho del
        bloque. Por encima de 5 se usa el valor en 5 (curvas planas).
    relacion_lados: Lg/Bg >= 1. Entre las curvas de 1, 2 y 3 se interpola
        linealmente en Lg/Bg, como al leer la figura; entre 3 e infinito, en
        Bg/Lg.
    """
    if relacion_profundidad < 0:
        raise ValueError("L/Bg no puede ser negativa.")
    if relacion_lados <= 0:
        raise ValueError("Lg/Bg debe ser mayor que cero.")
    r = max(relacion_lados, 1 / relacion_lados)
    x = min(relacion_profundidad, _NC_X[-1])

    def curva(clave) -> float:
        return _interpolar(list(zip(_NC_X, _NC_BLOQUE[clave])), x)

    if r <= 2:
        return curva(1) + (curva(2) - curva(1)) * (r - 1)
    if r <= 3:
        return curva(2) + (curva(3) - curva(2)) * (r - 2)
    return curva(math.inf) + (curva(3) - curva(math.inf)) * 3 / r


def capacidad_bloque(perfil: PerfilSuelo, grupo: GrupoPilotes, individual: ResultadoPilote,
                     Nc: Optional[float] = None) -> dict:
    """Capacidad del bloque de suelo que encierra los pilotes (H.4.4.1 b-2).

    individual: resultado de capacidad_pilote para el pilote del grupo (da
        la fricción por tramos, la resistencia unitaria de punta, la zona de
        fricción negativa y los factores de seguridad).
    Nc: si se da, reemplaza el Nc* de la Figura 11.41 en una base de arcilla.
    """
    pil = grupo.pilote
    Lg, Bg, pg = grupo.Lg, grupo.Bg, grupo.perimetro_bloque
    tramos = []
    for t in individual.tramos:
        if t["negativa"]:
            continue
        e = perfil.estrato_en((t["z_sup"] + t["z_inf"]) / 2)
        if e.phi == 0 and e.c > 0:
            fa = fb = e.c
            metodo = "cu (suelo contra suelo)"
        else:
            fa, fb = t["f_sup"], t["f_inf"]
            metodo = "f del pilote"
        tramos.append({"z_sup": t["z_sup"], "z_inf": t["z_inf"], "estrato": t["estrato"], "metodo": metodo,
                       "f_sup": fa, "f_inf": fb,
                       "Q": pg * (fa + fb) / 2 * (t["z_inf"] - t["z_sup"])})
    Q_fuste = sum(t["Q"] for t in tramos)

    e_p = perfil.estrato_en(pil.z_punta)
    if e_p.phi == 0 and e_p.c > 0:
        if Nc is None:
            Nc = nc_bloque(pil.z_punta / Bg, Lg / Bg)
        q_base = e_p.c * Nc
        metodo_base = f"cu Nc* = {e_p.c:g} x {Nc:.2f}"
    else:
        Nc = None
        q_base = individual.punta["qp"]
        metodo_base = "qp del pilote individual"
    Q_base = Lg * Bg * q_base
    Qu = Q_base + Q_fuste
    Q_adm = Q_base / individual.FS_punta + Q_fuste / individual.FS_fuste
    return {"Lg": Lg, "Bg": Bg, "perimetro": pg, "tramos": tramos, "Q_fuste": Q_fuste,
            "estrato_base": _nombre(e_p, perfil), "Nc": Nc, "q_base": q_base, "metodo_base": metodo_base,
            "Q_base": Q_base, "Qu": Qu, "Q_adm": Q_adm}


# ---------------------------------------------------------------------------
# Capacidad del grupo
# ---------------------------------------------------------------------------

@dataclass
class ResultadoGrupo:
    grupo: GrupoPilotes
    individual: ResultadoPilote
    metodo_eficiencia: str
    eficiencias: dict
    bloque: dict
    avisos: list[str] = field(default_factory=list)

    @property
    def eta(self) -> float:
        """Eficiencia usada, limitada a 1 (Das: si eta >= 1, Qg = suma de Qu)."""
        if self.metodo_eficiencia == "ninguna":
            return 1.0
        return min(1.0, self.eficiencias[self.metodo_eficiencia])

    @property
    def criterios(self) -> list[dict]:
        """Los criterios de H.4.4.1 b), con su capacidad última y admisible [kN]."""
        n, r = self.grupo.n, self.individual
        filas = [
            {"clave": "suma", "criterio": "Suma de los pilotes individuales", "Qu": n * r.Qu,
             "Q_adm": n * r.Q_adm},
            {"clave": "bloque", "criterio": "Bloque de suelo que envuelve los pilotes", "Qu": self.bloque["Qu"],
             "Q_adm": self.bloque["Q_adm"]},
        ]
        if self.metodo_eficiencia != "ninguna":
            filas.append({"clave": "eficiencia",
                          "criterio": f"Eficiencia de grupo, {EFICIENCIAS[self.metodo_eficiencia]} "
                                      f"(eta = {self.eta:.3f})",
                          "Qu": self.eta * n * r.Qu, "Q_adm": self.eta * n * r.Q_adm})
        return filas

    @property
    def gobierna(self) -> dict:
        return min(self.criterios, key=lambda c: c["Q_adm"])

    @property
    def Qu(self) -> float:
        """Capacidad última del grupo: la menor de los criterios [kN]."""
        return min(c["Qu"] for c in self.criterios)

    @property
    def Q_adm(self) -> float:
        """Capacidad admisible del grupo, sin descontar la fricción negativa [kN]."""
        return self.gobierna["Q_adm"]

    @property
    def Qn(self) -> float:
        """Carga de arrastre del grupo: n Qn (conservador) [kN]."""
        return self.grupo.n * self.individual.Qn

    @property
    def Q_adm_neta(self) -> float:
        return self.Q_adm - self.Qn

    @property
    def Q_adm_pilote(self) -> float:
        """Carga admisible por pilote dentro del grupo [kN]."""
        return self.Q_adm_neta / self.grupo.n

    def resumen(self) -> str:
        g, r, b = self.grupo, self.individual, self.bloque
        lineas = ["CAPACIDAD DEL GRUPO DE PILOTES (NSR-10 H.4.4.1)", g.resumen(),
                  f"Pilote individual: Qp = {r.Qp:.1f} kN, Qs = {r.Qs:.1f} kN, Qu = {r.Qu:.1f} kN, "
                  f"Q_adm = {r.Q_adm:.1f} kN (FS punta {r.FS_punta:g}, fuste {r.FS_fuste:g})", ""]
        partes = [f"{EFICIENCIAS[k]} {v:.3f}" for k, v in self.eficiencias.items() if v is not None]
        lineas.append("Eficiencias: " + "; ".join(partes))
        lineas.append(f"Bloque de {b['Lg']:.3f} x {b['Bg']:.3f} m: perímetro {b['perimetro']:.3f} m, "
                      f"fuste {b['Q_fuste']:.1f} kN; base en {b['estrato_base']} con {b['metodo_base']}, "
                      f"q = {b['q_base']:.1f} kPa, {b['Q_base']:.1f} kN")
        lineas.append("")
        lineas.append(f"{'Criterio':<62} {'Qu [kN]':>10} {'Q_adm [kN]':>11}")
        for c in self.criterios:
            lineas.append(f"{c['criterio'][:62]:<62} {c['Qu']:10.1f} {c['Q_adm']:11.1f}")
        lineas.append(f"Gobierna: {self.gobierna['criterio']}")
        lineas.append(f"Q_adm del grupo = {self.Q_adm:.1f} kN")
        if self.Qn > 0:
            lineas.append(f"Carga de arrastre del grupo n Qn = {self.Qn:.1f} kN; "
                          f"Q_adm neta = {self.Q_adm_neta:.1f} kN")
        lineas.append(f"Carga admisible por pilote = {self.Q_adm_pilote:.1f} kN")
        if self.avisos:
            lineas.append("")
            lineas.extend(f"Aviso: {a}" for a in self.avisos)
        return "\n".join(lineas)


def capacidad_grupo(perfil: PerfilSuelo, grupo: GrupoPilotes, metodo_eficiencia: str = "converse_labarre",
                    individual: Optional[ResultadoPilote] = None, Nc: Optional[float] = None,
                    **opciones) -> ResultadoGrupo:
    """Capacidad axial del grupo según la NSR-10 H.4.4.1 b).

    metodo_eficiencia: "converse_labarre", "los_angeles", "seiler_keeney",
        "bloque" o "ninguna".
    individual: resultado de capacidad_pilote del pilote del grupo; si no se
        da, se calcula con `opciones` (las mismas de capacidad_pilote:
        métodos, K, delta, fricción negativa, condición y FS).
    Nc: Nc* propio para la base del bloque en arcilla.
    """
    if metodo_eficiencia not in EFICIENCIAS:
        raise ValueError(f"Método de eficiencia desconocido: {metodo_eficiencia}. "
                         f"Use {', '.join(EFICIENCIAS)}.")
    r = individual if individual is not None else capacidad_pilote(perfil, grupo.pilote, **opciones)
    etas = eficiencias(grupo)
    if metodo_eficiencia not in ("ninguna",) and etas[metodo_eficiencia] is None:
        raise ValueError(f"El método {EFICIENCIAS[metodo_eficiencia]} no aplica con s = {grupo.s:.2f} m.")
    bloque = capacidad_bloque(perfil, grupo, r, Nc=Nc)
    avisos = []
    if grupo.s / grupo.D < 2.49:  # con tolerancia: Das usa 889 mm para 2.5 x 356 mm
        avisos.append(f"La separación es de {grupo.s / grupo.D:.2f} D, menor que 2.5 D, el mínimo usual en la "
                      "práctica (Das).")
    if metodo_eficiencia == "ninguna":
        avisos.append("Sin reducción por eficiencia: solo se justifica en pilotes de punta (sobre roca, con "
                      "s >= D + 300 mm, Das 11.24) o en arenas sueltas a medias, donde la eficiencia real "
                      "puede ser mayor que 1.")
    elif etas[metodo_eficiencia] > 1:
        avisos.append(f"La eficiencia de {EFICIENCIAS[metodo_eficiencia]} dio "
                      f"{etas[metodo_eficiencia]:.3f}; se limitó a 1.")
    return ResultadoGrupo(grupo=grupo, individual=r, metodo_eficiencia=metodo_eficiencia, eficiencias=etas,
                          bloque=bloque, avisos=avisos)


# ---------------------------------------------------------------------------
# Reparto de la carga entre los pilotes
# ---------------------------------------------------------------------------

def cargas_en_pilotes(grupo: GrupoPilotes, P: float, Mx: float = 0.0, My: float = 0.0) -> list[float]:
    """Carga axial de cada pilote con un dado rígido [kN]:
    P_i = P/n + Mx x_i / suma(x^2) + My y_i / suma(y^2).

    Mx produce excentricidad en x (ex = Mx/P) y My en y, como en las
    zapatas. El orden es el de grupo.posiciones. Positivo es compresión.
    """
    pos = grupo.posiciones
    sx2 = sum(x * x for x, _ in pos)
    sy2 = sum(y * y for _, y in pos)
    if Mx and sx2 < _TOL:
        raise ValueError("Con una sola fila de pilotes en x el dado no resiste Mx con cargas axiales.")
    if My and sy2 < _TOL:
        raise ValueError("Con una sola fila de pilotes en y el dado no resiste My con cargas axiales.")
    n = grupo.n
    return [P / n + (Mx * x / sx2 if sx2 > _TOL else 0.0) + (My * y / sy2 if sy2 > _TOL else 0.0)
            for x, y in pos]


# ---------------------------------------------------------------------------
# Asentamiento del grupo
# ---------------------------------------------------------------------------

def asentamiento_grupo_vesic(se: float, Bg: float, D: float) -> float:
    """Das, Ec. 11.122: sg = raíz(Bg / D) se, con se el asentamiento de un
    pilote con una carga comparable (la de servicio por pilote) [m]."""
    if Bg <= 0 or D <= 0:
        raise ValueError("Bg y D deben ser mayores que cero.")
    return math.sqrt(Bg / D) * se


def _factor_influencia(L: float, Bg: float) -> float:
    """Das, Ec. 11.125: I = 1 - L/(8 Bg) >= 0.5."""
    return max(1 - L / (8 * Bg), 0.5)


def asentamiento_grupo_meyerhof(Qg: float, Lg: float, Bg: float, L: float, N60: float) -> dict:
    """Asentamiento elástico de un grupo en arena y grava con el SPT (Das,
    Ec. 11.123 a 11.125): sg [mm] = 0.96 q raíz(Bg) I / N60.

    N60: número de golpes promedio en la zona de influencia, hasta unos Bg
    bajo la punta. Devuelve q [kPa], I y sg [m]."""
    if N60 <= 0:
        raise ValueError("N60 debe ser mayor que cero.")
    q = Qg / (Lg * Bg)
    I = _factor_influencia(L, Bg)
    return {"q": q, "I": I, "sg": 0.96 * q * math.sqrt(Bg) * I / N60 / 1000}


def asentamiento_grupo_cpt(Qg: float, Lg: float, Bg: float, L: float, qc: float) -> dict:
    """Con el CPT (Das, Ec. 11.126): sg = q Bg I / (2 qc), qc en kPa
    (promedio en la zona de influencia). Devuelve q, I y sg [m]."""
    if qc <= 0:
        raise ValueError("qc debe ser mayor que cero.")
    q = Qg / (Lg * Bg)
    I = _factor_influencia(L, Bg)
    return {"q": q, "I": I, "sg": q * Bg * I / (2 * qc)}


def consolidacion_grupo(perfil: PerfilSuelo, Qg: float, Lg: float, Bg: float, z_cabeza: float, L: float,
                        espesor_subcapa: Optional[float] = None) -> dict:
    """Asentamiento por consolidación de un grupo en arcilla (Das, 11.23).

    La carga neta Qg (carga de servicio menos el peso efectivo del suelo
    excavado para el dado) se aplica a z_inicio = z_cabeza + 2L/3 y se
    reparte 2:1: Delta sigma' = Qg / ((Bg + z)(Lg + z)), con z medido desde
    z_inicio. Arriba de z_inicio no hay incremento. Cada estrato compresible
    (con Cc) se evalúa en su punto medio, como Das, o en subcapas de
    espesor_subcapa. Sobreconsolidado si OCR > 1 (sigma'_p = OCR sigma'_0).
    Devuelve Sc [m], z_inicio y las filas por capa.
    """
    if Qg < 0:
        raise ValueError("La carga del grupo no puede ser negativa.")
    if espesor_subcapa is not None and espesor_subcapa <= 0:
        raise ValueError("El espesor de subcapa debe ser mayor que cero.")
    z0 = z_cabeza + 2 * L / 3
    if z0 >= perfil.profundidad_total:
        raise ValueError("El perfil no llega por debajo de 2L/3 del pilote: alargue el último estrato.")
    filas, total = [], 0.0
    techo = 0.0
    for e in perfil.estratos:
        fondo = techo + e.espesor
        if e.Cc is not None and fondo > z0 + 1e-6:
            z1 = max(techo, z0)
            espesor = fondo - z1
            n = 1 if espesor_subcapa is None else max(1, math.ceil(espesor / espesor_subcapa - 1e-9))
            H = espesor / n
            for i in range(n):
                zm = z1 + (i + 0.5) * H
                s0 = perfil.esfuerzo_efectivo(zm)
                ds = Qg / ((Bg + zm - z0) * (Lg + zm - z0))
                sp = e.ocr * s0
                S = asentamiento_capa(H, e.Cc, e.e0, s0, ds, e.Cr, sp if e.ocr > 1 else None)
                total += S
                filas.append({"z": zm, "H": H, "estrato": _nombre(e, perfil), "sigma0": s0, "dsigma": ds,
                              "sigma_p": sp, "S": S})
        techo = fondo
    return {"Sc": total, "z_inicio": z0, "filas": filas}
