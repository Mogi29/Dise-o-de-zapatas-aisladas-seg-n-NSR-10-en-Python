"""Diseño estructural del dado (cabezal) de un grupo de pilotes y requisitos
estructurales del pilote, según la NSR-10 Título C.

Dado: es una zapata apoyada sobre pilotes (C.15.1.1).
- Las reacciones de los pilotes se suponen concentradas en su centro
  (C.15.2.3) y salen de las cargas mayoradas de la columna (1.4D y
  1.2D + 1.6L, B.2.4) repartidas con el dado rígido. El peso propio del dado
  no entra: lo que le agrega a cada pilote lo cancela su propio peso en los
  cortantes y momentos. Las reacciones de tracción no se restan (conservador).
- Cortante (C.15.5.4): la reacción de un pilote cuenta completa si su centro
  está a dp/2 o más por fuera de la sección, no cuenta si está a dp/2 o más
  por dentro, y entre esos dos valores se interpola linealmente.
- Punzonamiento alrededor de la columna (C.11.11.2.1, sección a d/2 de sus
  caras, alpha_s = 40) y alrededor de cada pilote: sección a d/2 del
  pilote, recortada por los bordes del dado, con alpha_s = 40, 30 o 20 si
  quedan 4, 3 o 2 lados. El pilote circular se trata como un cuadrado de
  igual área, como permite C.15.3 para las columnas.
- Cortante en una dirección a d de las caras de la columna (C.11.2.1.1).
- C.15.5.3: si algún pilote está a menos de 2 (h - empotramiento) del eje de
  la columna, el dado se puede diseñar con el Apéndice C-A (puntal-tensor) o
  con C.11.11 y C.15.5.4. Aquí se usa siempre la segunda opción.
- Flexión en las caras de la columna (C.15.4.2 a) con el momento de las
  reacciones de los pilotes de ese lado (C.15.4.1); sección controlada por
  tracción, refuerzo mínimo de C.7.12.2.1, separación máxima de C.10.5.4 y
  reparto de C.15.4.3 y C.15.4.4.
- Altura sobre el refuerzo inferior de al menos 300 mm (C.15.7).
- El refuerzo del pilote se ancla en el dado con su longitud de desarrollo
  a tracción (C.15.11.2), medida desde la cabeza del pilote.

Pilote de concreto (C.15.11):
- Esfuerzos axiales máximos (C.15.11.3): D + L <= 0.25 f'c Ag (C.15-2),
  1.2D + 1.6L <= 0.35 f'c Ag (C.15-3); con sismo, D + L + 0.7E <= 0.33 f'c Ag
  (C.15-4) y 1.2D + 1.0L + 1.0E <= 0.35 f'c Ag (C.15-5); tracción por
  levantamiento, -1.0D + E <= 0.9 fy Ast (C.15-6), y entonces el pilote se
  arma en toda su longitud.
- Cuantías mínimas: Tabla C.15.11-1 para pilotes vaciados en sitio (0.0025
  en DMI, 0.0050 en DMO y DES, mínimo 4 barras, f'c >= 17.5 MPa, refuerzo en
  el tercio superior y no menos de 4 m en DMI, en la mitad superior y no
  menos de 6 m en DMO y DES); C.15.11.5.4 para pilotes prefabricados de
  concreto reforzado (0.01 en toda la longitud, f'c >= 21 MPa al hincar).
- Estribos de la misma tabla (o de C.15.11.5.4) y separación libre entre
  barras longitudinales de al menos 1.5 db y 40 mm (C.7.6.3).
- Como referencia, la resistencia axial de diseño de una columna corta con
  estribos, phi Pn,max = 0.75 phi [0.85 f'c (Ag - Ast) + fy Ast] con
  phi = 0.65 (C.10.3.6.2, Ec. C.10-2, y C.9.3.2.2).

Unidades: m, kN, kN·m; f'c y fy en MPa; acero en mm2.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from ..estructural import barras, concreto, despiece
from ..superficiales.diseno import Cargas, Columna, Materiales
from .geometria import Pilote
from .grupo import GrupoPilotes, cargas_en_pilotes

GAMMA_CONCRETO = 24.0  # [kN/m3], peso unitario usual del concreto reforzado
RECUBRIMIENTO_LATERAL = 0.075  # concreto vaciado contra el suelo (C.7.7.1)
ALTURA_MINIMA = 0.30  # sobre el refuerzo inferior en zapatas sobre pilotes (C.15.7)

DISIPACION = {"DMI": "Mínima (DMI)", "DMO": "Moderada (DMO)", "DES": "Especial (DES)"}
CONSTRUCCION = {"vaciado": "Vaciado en sitio (preexcavado)", "prefabricado": "Prefabricado de concreto reforzado"}
DIAMETRO_ESTRIBO = {"#2": 0.0064, "#3": 0.0095, "#4": 0.0127}  # 1/4", 3/8" y 1/2" [m]

_TOL = 1e-9


# ---------------------------------------------------------------------------
# Cargas en los pilotes
# ---------------------------------------------------------------------------

def cargas_por_pilote(grupo: GrupoPilotes, cargas: Cargas, peso_dado: float = 0.0) -> list[dict]:
    """Cargas de servicio de cada pilote con el dado rígido: muerta D (con
    el peso del dado y del suelo sobre él) y viva L, cada una con sus
    momentos. Devuelve una fila por pilote con x, y, D, L y D + L [kN]."""
    D = cargas_en_pilotes(grupo, cargas.PD + peso_dado, cargas.MxD, cargas.MyD)
    Lv = cargas_en_pilotes(grupo, cargas.PL, cargas.MxL, cargas.MyL)
    return [{"pilote": i + 1, "x": x, "y": y, "D": d, "L": l, "servicio": d + l}
            for i, ((x, y), d, l) in enumerate(zip(grupo.posiciones, D, Lv))]


def fraccion_cortante(distancia_fuera: float, dp: float) -> float:
    """C.15.5.4: parte de la reacción de un pilote que produce cortante en
    una sección. distancia_fuera es la distancia del centro del pilote a la
    sección, positiva hacia el lado donde se calcula el cortante: 1 si es
    dp/2 o más, 0 si es -dp/2 o menos, y lineal en medio."""
    return min(1.0, max(0.0, 0.5 + distancia_fuera / dp))


def lado_equivalente(pilote: Pilote) -> float:
    """Lado del cuadrado con la misma área del pilote [m]."""
    return math.sqrt(pilote.Ap)


def distancia_a_rectangulo(x: float, y: float, b1: float, b2: float) -> float:
    """Distancia con signo del punto (x, y) al borde de un rectángulo b1 x b2
    centrado en el origen: positiva afuera (euclidiana, también frente a las
    esquinas) y negativa adentro (hasta el lado más cercano)."""
    dx, dy = abs(x) - b1 / 2, abs(y) - b2 / 2
    if dx > 0 or dy > 0:
        return math.hypot(max(dx, 0.0), max(dy, 0.0))
    return max(dx, dy)


# ---------------------------------------------------------------------------
# Dado
# ---------------------------------------------------------------------------

@dataclass
class ResultadoDado:
    grupo: GrupoPilotes
    columna: Columna
    materiales: Materiales
    B: float  # lado en x [m]
    L: float  # lado en y [m]
    h: float
    d: float
    borde: float
    recubrimiento: float
    empotramiento: float
    reacciones: dict  # combinación -> reacciones mayoradas de los pilotes [kN]
    punzonamiento_columna: dict
    punzonamiento_pilote: Optional[dict]
    cortante_x: dict
    cortante_y: dict
    flexion_x: dict
    flexion_y: dict
    refuerzo_x: dict
    refuerzo_y: dict
    banda: Optional[dict] = None
    anclaje_pilote: Optional[dict] = None
    despiece: list = field(default_factory=list)
    cantidades: Optional[dict] = None
    avisos: list = field(default_factory=list)

    @property
    def peso(self) -> float:
        """Peso propio del dado [kN]."""
        return GAMMA_CONCRETO * self.B * self.L * self.h

    @property
    def cumple(self) -> bool:
        chequeos = [self.punzonamiento_columna, self.cortante_x, self.cortante_y, self.flexion_x,
                    self.flexion_y] + [f["anclaje"] for f in self.despiece]
        if self.punzonamiento_pilote is not None:
            chequeos.append(self.punzonamiento_pilote)
        if self.anclaje_pilote is not None:
            chequeos.append(self.anclaje_pilote)
        return self.d >= ALTURA_MINIMA - _TOL and all(c["cumple"] for c in chequeos)

    def tabla_despiece(self) -> str:
        return despiece.tabla_despiece(self.despiece, self.cantidades)

    def resumen(self) -> str:
        def ref(r):
            return f"{r['n']} barras {r['barra']} cada {r['s'] * 100:.0f} cm (As = {r['As_prov']:.0f} mm2)"

        def cortante(nombre, c):
            return (f"{nombre}: Vu = {c['Vu']:.1f} kN, phiVc = {c['phiVc']:.1f} kN ({c['relacion']:.2f}, "
                    f"{c['combinacion']})")

        pc, pp = self.punzonamiento_columna, self.punzonamiento_pilote
        lineas = [
            "DADO SOBRE PILOTES - NSR-10 C.15",
            self.grupo.resumen(),
            f"Dimensiones: {self.B:.2f} m (x) por {self.L:.2f} m (y), h = {self.h:.2f} m (d = {self.d:.3f} m; "
            f"del centro del pilote al borde {self.borde:.2f} m); peso propio {self.peso:.1f} kN",
            f"Columna de {self.columna.c1:.2f} x {self.columna.c2:.2f} m; f'c = {self.materiales.fc:g} MPa, "
            f"fy = {self.materiales.fy:g} MPa",
        ]
        for nombre, R in self.reacciones.items():
            lineas.append(f"Reacciones mayoradas ({nombre}): máxima {max(R):.1f} kN, mínima {min(R):.1f} kN")
        if pc["aplica"]:
            lineas.append(cortante(f"Punzonamiento alrededor de la columna (b0 = {pc['b0']:.2f} m)", pc))
        else:
            lineas.append("Punzonamiento alrededor de la columna: la sección crítica sale del dado.")
        if pp is not None:
            lineas.append(cortante(f"Punzonamiento del pilote {pp['pilote']} ({pp['posicion']}, "
                                   f"b0 = {pp['b0']:.2f} m)", pp))
        lineas += [
            cortante("Cortante en una dirección, sección paralela a y", self.cortante_x),
            cortante("Cortante en una dirección, sección paralela a x", self.cortante_y),
            f"Flexión, barras paralelas a x: Mu = {self.flexion_x['Mu']:.1f} kN·m, "
            f"As = {self.flexion_x['As']:.0f} mm2 -> {ref(self.refuerzo_x)}",
            f"Flexión, barras paralelas a y: Mu = {self.flexion_y['Mu']:.1f} kN·m, "
            f"As = {self.flexion_y['As']:.0f} mm2 -> {ref(self.refuerzo_y)}",
        ]
        if self.banda:
            b = self.banda
            lineas.append(f"Barras de la luz corta (C.15.4.4.2): {b['fraccion'] * 100:.0f}% en la franja central "
                          f"de {b['ancho_banda']:.2f} m -> {ref(b['refuerzo_banda'])}; en cada franja "
                          f"exterior: {ref(b['refuerzo_exterior'])}")
        if self.anclaje_pilote is not None:
            a = self.anclaje_pilote
            lineas.append(f"Anclaje del refuerzo del pilote ({a['barra']}, C.15.11.2): disponible "
                          f"{a['disponible']:.2f} m, ld = {a['ld']:.2f} m, ldh = {a['ldh']:.2f} m -> {a['tipo']}")
        for f in self.despiece:
            a = f["anclaje"]
            if a["tipo"] == "no requerido":
                lineas.append(f"Anclaje {f['marca']} ({f['barra']}): no requerido, sin tracción calculada (no hay "
                              "pilotes por fuera de la cara de la columna en esa dirección)")
                continue
            lineas.append(f"Anclaje {f['marca']} ({f['barra']}): disponible {a['disponible']:.2f} m, "
                          f"ld = {a['ld']:.2f} m, ldh = {a['ldh']:.2f} m -> {a['tipo']}")
        if self.despiece:
            lineas += ["", "DESPIECE", self.tabla_despiece(), ""]
        lineas.append("CUMPLE" if self.cumple else "NO CUMPLE")
        lineas += [f"Aviso: {a}" for a in self.avisos]
        return "\n".join(lineas)


def disenar_dado(grupo: GrupoPilotes, columna: Columna, cargas: Cargas,
                 materiales: Optional[Materiales] = None, borde: Optional[float] = None,
                 recubrimiento: float = 0.15, empotramiento: float = 0.10,
                 barra_pilote: Optional[str] = None, h_inicial: float = 0.40, h_max: float = 3.0,
                 barra_supuesta: str = "#6") -> ResultadoDado:
    """Diseña el dado: busca la menor altura h (en pasos de 5 cm) que cumple
    los chequeos de C.15 y escoge el refuerzo inferior.

    borde: distancia del centro de los pilotes exteriores al borde del dado
        [m]; por defecto D.
    recubrimiento: del fondo del dado al refuerzo inferior [m]; incluye el
        empotramiento de la cabeza de los pilotes (por defecto 0.15 m).
    empotramiento: cuánto entra la cabeza del pilote en el dado [m].
    barra_pilote: barra longitudinal del pilote, para revisar su anclaje.
    """
    mat = materiales if materiales is not None else Materiales()
    pil = grupo.pilote
    borde = pil.D if borde is None else borde
    if borde < pil.D / 2 + RECUBRIMIENTO_LATERAL - _TOL:
        raise ValueError(f"El borde ({borde:.2f} m) debe dejar al menos {RECUBRIMIENTO_LATERAL * 100:.1f} cm de "
                         f"concreto fuera del pilote: mínimo {pil.D / 2 + RECUBRIMIENTO_LATERAL:.3f} m.")
    if not 0 <= empotramiento < recubrimiento:
        raise ValueError("El empotramiento del pilote debe ser menor que el recubrimiento inferior: el "
                         "refuerzo del dado va encima de la cabeza de los pilotes.")
    B = (grupo.n1 - 1) * grupo.s + 2 * borde
    L = (grupo.n2 - 1) * grupo.s + 2 * borde
    c1, c2 = columna.c1, columna.c2
    if c1 >= B or c2 >= L:
        raise ValueError(f"La columna de {c1:.2f} x {c2:.2f} m no cabe en el dado de {B:.2f} x {L:.2f} m.")
    pos = grupo.posiciones
    dp = pil.D
    cp = lado_equivalente(pil)
    fc, fy, lam = mat.fc, mat.fy, mat.lam

    reacciones = {nombre: cargas_en_pilotes(grupo, Pu, Mux, Muy)
                  for nombre, (Pu, Mux, Muy) in cargas.combinaciones_ultimas().items()}

    def punz_columna(d):
        b1, b2 = c1 + d, c2 + d
        if b1 >= B - _TOL or b2 >= L - _TOL:
            return {"aplica": False, "Vu": 0.0, "Vc": None, "phiVc": None, "b0": None, "relacion": 0.0,
                    "cumple": True, "combinacion": "-"}
        b0 = 2 * (b1 + b2)
        Vc = concreto.resistencia_dos_direcciones(b0, d, fc, max(c1, c2) / min(c1, c2), 40, lam)
        phiVc = concreto.PHI_CORTANTE * Vc
        peor = None
        for nombre, R in reacciones.items():
            Vu = sum(max(r, 0.0) * fraccion_cortante(distancia_a_rectangulo(x, y, b1, b2), dp)
                     for r, (x, y) in zip(R, pos))
            if peor is None or Vu > peor["Vu"]:
                peor = {"aplica": True, "Vu": Vu, "Vc": Vc, "phiVc": phiVc, "b0": b0, "relacion": Vu / phiVc,
                        "cumple": Vu <= phiVc, "combinacion": nombre}
        return peor

    def punz_pilotes(d):
        a = (cp + d) / 2
        peor = None
        for k, (x, y) in enumerate(pos):
            if abs(x) < c1 / 2 + a and abs(y) < c2 / 2 + a:
                continue  # el pilote está debajo de la columna o junto a ella
            izq, der = x - a > -B / 2 + _TOL, x + a < B / 2 - _TOL
            aba, arr = y - a > -L / 2 + _TOL, y + a < L / 2 - _TOL
            if not ((izq or der) and (aba or arr)):
                continue  # el dado es angosto: el pilote trabaja en una dirección
            X1, X2 = max(x - a, -B / 2), min(x + a, B / 2)
            Y1, Y2 = max(y - a, -L / 2), min(y + a, L / 2)
            lados = izq + der + aba + arr
            b0 = (izq + der) * (Y2 - Y1) + (aba + arr) * (X2 - X1)
            alpha_s = {4: 40, 3: 30, 2: 20}[lados]
            Vc = concreto.resistencia_dos_direcciones(b0, d, fc, 1.0, alpha_s, lam)
            phiVc = concreto.PHI_CORTANTE * Vc
            for nombre, R in reacciones.items():
                Vu = max(R[k], 0.0)
                if peor is None or Vu / phiVc > peor["relacion"]:
                    peor = {"pilote": k + 1, "posicion": {4: "interior", 3: "de borde", 2: "de esquina"}[lados],
                            "Vu": Vu, "Vc": Vc, "phiVc": phiVc, "b0": b0, "alpha_s": alpha_s,
                            "relacion": Vu / phiVc, "cumple": Vu <= phiVc, "combinacion": nombre}
        return peor

    def cortante(d, eje):
        coords = [x for x, _ in pos] if eje == "x" else [y for _, y in pos]
        c, ancho = (c1, L) if eje == "x" else (c2, B)
        xs = c / 2 + d
        Vc = concreto.resistencia_una_direccion(ancho, d, fc, lam)
        phiVc = concreto.PHI_CORTANTE * Vc
        peor = None
        for nombre, R in reacciones.items():
            for signo in (1, -1):
                Vu = sum(max(r, 0.0) * fraccion_cortante(signo * u - xs, dp) for r, u in zip(R, coords))
                if peor is None or Vu > peor["Vu"]:
                    peor = {"Vu": Vu, "Vc": Vc, "phiVc": phiVc, "relacion": Vu / phiVc, "cumple": Vu <= phiVc,
                            "combinacion": nombre, "seccion": xs}
        return peor

    def flexion(d, h, eje):
        coords = [x for x, _ in pos] if eje == "x" else [y for _, y in pos]
        c, ancho = (c1, L) if eje == "x" else (c2, B)
        Mu, comb = 0.0, "-"
        for nombre, R in reacciones.items():
            for signo in (1, -1):
                M = sum(max(r, 0.0) * (signo * u - c / 2) for r, u in zip(R, coords) if signo * u > c / 2)
                if M > Mu:
                    Mu, comb = M, nombre
        f = concreto.acero_flexion(Mu, ancho, d, h, fc, fy)
        f.setdefault("Mu", Mu)
        f["combinacion"] = comb
        return f

    def anclaje_pilote(h):
        if barra_pilote is None:
            return None
        return despiece.anclaje(barra_pilote, h - empotramiento - RECUBRIMIENTO_LATERAL, fc, fy, lam)

    db = barras.BARRAS[barra_supuesta][0]
    h = h_inicial
    while h <= h_max + 1e-9:
        d = concreto.peralte_efectivo(h, recubrimiento, db)
        pc, pp = punz_columna(d), punz_pilotes(d)
        vx, vy = cortante(d, "x"), cortante(d, "y")
        fx, fy_ = flexion(d, h, "x"), flexion(d, h, "y")
        anc = anclaje_pilote(h)
        ok = (d >= ALTURA_MINIMA - _TOL and pc["cumple"] and (pp is None or pp["cumple"]) and vx["cumple"]
              and vy["cumple"] and fx["cumple"] and fy_["cumple"] and (anc is None or anc["cumple"]))
        if ok:
            try:
                rx = barras.seleccionar_barras(fx["As"], L, h, RECUBRIMIENTO_LATERAL)
                ry = barras.seleccionar_barras(fy_["As"], B, h, RECUBRIMIENTO_LATERAL)
            except ValueError:
                h = round(h + 0.05, 3)
                continue
            db_real = max(rx["db"], ry["db"])
            if db_real > db + 1e-6:
                db = db_real  # recalcular d con la barra realmente usada
                continue
            break
        h = round(h + 0.05, 3)
    else:
        raise ValueError(f"No se encontró una altura del dado h <= {h_max:.2f} m que cumpla: aumente f'c, la "
                         "separación o el número de pilotes.")

    avisos = []
    if any(r < 0 for R in reacciones.values() for r in R):
        avisos.append("Hay pilotes en tracción con las cargas mayoradas: deben diseñarse para tracción "
                      "(NSR-10 H.4.4.1 y C.15-6); en el dado se ignoraron esas reacciones.")
    if any(math.hypot(x, y) < 2 * (h - empotramiento) for x, y in pos):
        avisos.append("Hay pilotes a menos de 2 (h - empotramiento) del eje de la columna (C.15.5.3): el dado se "
                      "diseñó con C.11.11 y C.15.5.4, que la norma acepta; también se puede diseñar con el "
                      "modelo puntal-tensor del Apéndice C-A.")
    if grupo.s < cp + d:
        avisos.append("Las secciones de punzonamiento de pilotes vecinos se traslapan (s < D + d): el "
                      "punzonamiento combinado de dos pilotes no se revisó.")

    banda = None
    if abs(B - L) > 1e-6:
        corto, largo = min(B, L), max(B, L)
        flex_corta = fx if B < L else fy_  # barras que cubren la luz corta
        frac = concreto.fraccion_banda_central(B, L)
        As_banda = frac * flex_corta["As"]
        As_ext = (flex_corta["As"] - As_banda) / 2
        banda = {
            "fraccion": frac,
            "ancho_banda": corto,
            "refuerzo_banda": barras.seleccionar_barras(As_banda, corto + 2 * RECUBRIMIENTO_LATERAL, h,
                                                        RECUBRIMIENTO_LATERAL),
            "refuerzo_exterior": barras.seleccionar_barras(As_ext, (largo - corto) / 2 + RECUBRIMIENTO_LATERAL,
                                                           h, RECUBRIMIENTO_LATERAL),
        }

    rec = RECUBRIMIENTO_LATERAL

    def filas_direccion(marca, r, lado, c, es_corta, con_momento):
        # sin pilotes por fuera de la cara de la columna (dado de una fila) las barras de esa dirección son de
        # cuantía mínima y no tienen tracción calculada que anclar
        if banda and es_corta:
            rb, re_ = banda["refuerzo_banda"], banda["refuerzo_exterior"]
            return [despiece.fila_despiece(f"{marca}1", rb["n"], rb["barra"], lado, c, rec, fc, fy, lam, con_momento),
                    despiece.fila_despiece(f"{marca}2", 2 * re_["n"], re_["barra"], lado, c, rec, fc, fy, lam,
                                           con_momento)]
        return [despiece.fila_despiece(marca, r["n"], r["barra"], lado, c, rec, fc, fy, lam, con_momento)]

    filas = (filas_direccion("X", rx, B, c1, B < L, fx["Mu"] > _TOL)
             + filas_direccion("Y", ry, L, c2, L < B, fy_["Mu"] > _TOL))
    cant = despiece.cantidades(filas, B, L, h)
    if any(not f["anclaje"]["cumple"] for f in filas):
        avisos.append("Anclaje insuficiente del refuerzo del dado: use barras de menor diámetro o un borde mayor.")
    avisos.append("Pendiente: transferencia de fuerzas en la base de la columna (C.15.8).")

    return ResultadoDado(grupo=grupo, columna=columna, materiales=mat, B=B, L=L, h=h, d=d, borde=borde,
                         recubrimiento=recubrimiento, empotramiento=empotramiento, reacciones=reacciones,
                         punzonamiento_columna=pc, punzonamiento_pilote=pp, cortante_x=vx, cortante_y=vy,
                         flexion_x=fx, flexion_y=fy_, refuerzo_x=rx, refuerzo_y=ry, banda=banda,
                         anclaje_pilote=anc, despiece=filas, cantidades=cant, avisos=avisos)


# ---------------------------------------------------------------------------
# Pilote
# ---------------------------------------------------------------------------

@dataclass
class ResultadoPiloteEstructural:
    pilote: Pilote
    construccion: str
    disipacion: str
    fy: float
    chequeos: list[dict]
    rho_min: float
    As_min: float
    As_traccion: float
    refuerzo: dict
    longitud_refuerzo: float
    estribos: dict
    phiPn_max: float
    avisos: list[str] = field(default_factory=list)

    @property
    def Ag(self) -> float:
        return self.pilote.Ap

    @property
    def cumple(self) -> bool:
        return all(c["cumple"] for c in self.chequeos)

    def resumen(self) -> str:
        p, r, e = self.pilote, self.refuerzo, self.estribos
        lineas = ["DISEÑO ESTRUCTURAL DEL PILOTE (NSR-10 C.15.11)",
                  f"Pilote de sección {p.seccion} de {p.D:.2f} m, {CONSTRUCCION[self.construccion].lower()}, "
                  f"estructura {self.disipacion}; f'c = {p.fc:g} MPa, fy = {self.fy:g} MPa, Ag = {self.Ag:.4f} m2"]
        for c in self.chequeos:
            lineas.append(f"{c['norma']:<8} {c['descripcion']}: {c['valor']:.1f} {c['unidad']} {c['signo']} "
                          f"{c['limite']:.1f} {c['unidad']} -> {'cumple' if c['cumple'] else 'NO CUMPLE'}")
        lineas.append(f"Cuantía mínima {self.rho_min:.4f}: As mínimo = {self.As_min:.0f} mm2"
                      + (f"; por tracción (C.15-6) As = {self.As_traccion:.0f} mm2" if self.As_traccion > 0 else ""))
        lineas.append(f"Refuerzo longitudinal: {r['n']} barras {r['barra']} (As = {r['As_prov']:.0f} mm2, cuantía "
                      f"{r['rho']:.4f}), separación libre {r['libre'] * 1000:.0f} mm, longitud {self.longitud_refuerzo:.2f} m")
        lineas.append(f"Estribos {e['barra']}: cada {e['s_cabeza'] * 1000:.0f} mm en los {e['zona_cabeza']:.2f} m "
                      f"superiores y cada {e['s_resto'] * 1000:.0f} mm (16 db) en el resto de la zona armada")
        lineas.append(f"Referencia, columna corta con estribos (C.10.3.6.2): phi Pn,max = {self.phiPn_max:.1f} kN")
        lineas.append("CUMPLE" if self.cumple else "NO CUMPLE")
        lineas += [f"Aviso: {a}" for a in self.avisos]
        return "\n".join(lineas)


def disenar_pilote(pilote: Pilote, cargas: list[dict], E: float = 0.0, fy: float = 420.0,
                   disipacion: str = "DMO", construccion: str = "vaciado", recubrimiento: float = 0.075,
                   barras_permitidas: tuple[str, ...] = ("#5", "#6", "#7", "#8")) -> ResultadoPiloteEstructural:
    """Chequeos y refuerzo mínimo de un pilote de concreto (NSR-10 C.15.11).

    cargas: una fila por pilote con las cargas de servicio "D" y "L" [kN]
        (por ejemplo, las de cargas_por_pilote).
    E: fuerza axial sísmica en el pilote más exigido [kN], que puede actuar
        en los dos sentidos; 0 si no hay sismo.
    """
    if pilote.material != "concreto":
        raise ValueError("El diseño estructural es para pilotes de concreto.")
    if disipacion not in DISIPACION:
        raise ValueError(f"Capacidad de disipación desconocida: {disipacion}. Use {', '.join(DISIPACION)}.")
    if construccion not in CONSTRUCCION:
        raise ValueError(f"Tipo de construcción desconocido: {construccion}. Use {', '.join(CONSTRUCCION)}.")
    if not cargas:
        raise ValueError("Faltan las cargas de los pilotes.")
    if E < 0:
        raise ValueError("Dé la fuerza sísmica E como valor positivo: se revisa en los dos sentidos.")
    fc, Ag, D = pilote.fc, pilote.Ap, pilote.D
    fcA = fc * 1000 * Ag  # f'c Ag [kN]
    DL = max(c["D"] + c["L"] for c in cargas)
    U = max(1.2 * c["D"] + 1.6 * c["L"] for c in cargas)
    chequeos = [
        {"norma": "C.15-2", "descripcion": "D + L, máximo 0.25 f'c Ag", "valor": DL, "limite": 0.25 * fcA},
        {"norma": "C.15-3", "descripcion": "1.2D + 1.6L, máximo 0.35 f'c Ag", "valor": U, "limite": 0.35 * fcA},
    ]
    As_t = 0.0
    if E > 0:
        chequeos += [
            {"norma": "C.15-4", "descripcion": "D + L + 0.7E, máximo 0.33 f'c Ag", "valor": DL + 0.7 * E,
             "limite": 0.33 * fcA},
            {"norma": "C.15-5", "descripcion": "1.2D + 1.0L + 1.0E, máximo 0.35 f'c Ag",
             "valor": max(1.2 * c["D"] + c["L"] for c in cargas) + E, "limite": 0.35 * fcA},
        ]
        T = E - min(c["D"] for c in cargas)
        if T > 0:
            As_t = T * 1000 / (0.9 * fy)  # C.15-6 [mm2]
    for c in chequeos:
        c.update(unidad="kN", signo="<=", cumple=c["valor"] <= c["limite"] + _TOL)
    fc_min = 17.5 if construccion == "vaciado" else 21.0
    chequeos.append({"norma": "C.15.11", "descripcion": "f'c mínimo del pilote", "valor": fc, "limite": fc_min,
                     "unidad": "MPa", "signo": ">=", "cumple": fc >= fc_min - _TOL})

    if construccion == "vaciado":
        rho_min = 0.0025 if disipacion == "DMI" else 0.0050
    else:
        rho_min = 0.01
    As_min = rho_min * Ag * 1e6
    As_req = max(As_min, As_t)

    # estribos (Tabla C.15.11-1 o C.15.11.5.4)
    if construccion == "vaciado" and disipacion == "DMI":
        barra_e, s_cab, zona = ("#2" if D <= 0.5 + _TOL else "#3"), 0.100, 0.60
    elif construccion == "vaciado":
        barra_e, s_cab, zona = ("#3" if D <= 0.75 + _TOL else "#4"), 0.075, 1.20
    else:
        barra_e, s_cab, zona = "#2", 0.100, 0.60
    de = DIAMETRO_ESTRIBO[barra_e]

    refuerzo = None
    for nombre in barras_permitidas:
        db, Ab = barras.BARRAS[nombre]
        n = max(4, math.ceil(As_req / Ab - 1e-9))
        if pilote.seccion == "cuadrada":
            n = 4 * math.ceil(n / 4)  # simétrico en los cuatro lados
            lado = D - 2 * recubrimiento - 2 * de - db
            libre = 4 * lado / n - db
        else:
            libre = math.pi * (D - 2 * recubrimiento - 2 * de - db) / n - db
        if libre >= max(1.5 * db, 0.040) - _TOL:  # C.7.6.3
            refuerzo = {"barra": nombre, "db": db, "n": n, "As_prov": n * Ab, "rho": n * Ab / (Ag * 1e6),
                        "libre": libre}
            break
    if refuerzo is None:
        raise ValueError("El refuerzo longitudinal no cabe en la sección del pilote: aumente D.")

    L = pilote.L
    if As_t > 0 or construccion == "prefabricado":
        long_ref = L
    elif disipacion == "DMI":
        long_ref = min(L, max(L / 3, 4.0))
    else:
        long_ref = min(L, max(L / 2, 6.0))
    estribos = {"barra": barra_e, "s_cabeza": s_cab, "zona_cabeza": zona, "s_resto": 16 * refuerzo["db"]}

    Ast = refuerzo["As_prov"]
    phiPn = 0.75 * 0.65 * (0.85 * fc * 1000 * (Ag - Ast / 1e6) + fy * Ast / 1000)

    avisos = []
    if As_t > 0:
        avisos.append(f"Hay levantamiento con el sismo (E - D = {E - min(c['D'] for c in cargas):.0f} kN): el "
                      "pilote se arma en toda su longitud (C.15.11.3 c) y no cuenta como apoyo a tracción a menos "
                      "que se diseñe para ello (H.4.4.1).")
    if construccion == "vaciado" and long_ref < L:
        avisos.append("La longitud del refuerzo es la mínima de la Tabla C.15.11-1; el estudio geotécnico puede "
                      "exigir una mayor.")
    if construccion == "prefabricado" and disipacion == "DES":
        avisos.append("En DES el pilote prefabricado lleva una espiral con cuantía de al menos 0.006 en vez de "
                      "estribos (C.15.11.5.4).")
    if construccion == "prefabricado":
        avisos.append("Verificar que el refuerzo resista el hincado (C.15.11.5.4).")
    if disipacion == "DES":
        avisos.append("DES: refuerzo transversal de C.21.6.4.2 en los 5 D superiores y no menos de 1.8 m bajo el "
                      "dado (C.21.12.4.4).")
    avisos.append("La flexión por cargas laterales o sismo se diseña aparte con los momentos del estudio "
                  "geotécnico (C.15.11.4).")

    return ResultadoPiloteEstructural(pilote=pilote, construccion=construccion, disipacion=disipacion, fy=fy,
                                      chequeos=chequeos, rho_min=rho_min, As_min=As_min, As_traccion=As_t,
                                      refuerzo=refuerzo, longitud_refuerzo=long_ref, estribos=estribos,
                                      phiPn_max=phiPn, avisos=avisos)
