"""Diseño estructural del muro en voladizo (NSR-10 Título C), por metro de muro.

Combinaciones de carga (NSR-10 B.2.4.2):
- B.2.4-2:  1.2 D + 1.6 H + 1.6 L
- B.2.4-7:  0.9 D + 1.0 E + 1.6 H   (solo si hay sismo)
D: peso del concreto. H: peso y empuje del suelo (B.2.4.2.5 incluye en H
las cargas debidas al peso y presión del suelo). L: sobrecarga sobre el
relleno, vertical y su empuje. E: incremento sísmico del empuje e inercia
del muro y del suelo sobre el talón.

Pantalla: voladizo empotrado en la base; C.14.1.2 indica diseñarla a
flexión con el Capítulo C.10 y con refuerzo horizontal mínimo de C.14.3.3.
Empuje de Rankine sobre su cara trasera con el relleno a nivel de la corona
(componente horizontal si el relleno es inclinado), incremento sísmico a
0.6 de su altura e inercia propia. Momento y cortante en el arranque (el
cortante en el arranque es conservador frente a tomarlo a d).

Puntera y talón: voladizos desde las caras de la pantalla con la presión de
contacto de las cargas mayoradas (lineal, o triangular si la resultante
sale del tercio central). En la puntera se desprecian su peso y el del
suelo encima (conservador) y el cortante se toma a d de la cara
(C.11.1.3.1). En el talón actúan hacia abajo su peso, el suelo y la
sobrecarga encima y la componente vertical de los empujes en el trasdós
virtual, contra la presión de contacto; el cortante se toma en la cara de
la pantalla, porque allí el apoyo no comprime el talón.

Flexión con acero_flexion (phi = 0.90, cuantía mínima 0.0018 b h de
C.7.12.2.1 y C.10.5.4); cortante phi Vc = 0.75 * 0.17 sqrt(f'c) b d
(C.11.2.1.1). Recubrimientos de C.7.7.1: 75 mm en la cara inferior de la
base (concreto contra el suelo) y 50 mm en las caras en contacto con el
relleno. Unidades: m, kN, kN·m, MPa; acero en mm2 por metro.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..empujes import SobrecargaFranja
from ..estructural.barras import BARRAS, barra_por_metro, separacion_maxima
from ..estructural.concreto import MPA_A_KPA, PHI_CORTANTE, acero_flexion, cuantia_minima
from .estabilidad import Relleno, SueloFundacion, coeficientes, fuerzas_muro, presiones_contacto, secciones_suelo
from .geometria import MuroVoladizo

COMBINACIONES = {
    "1.2D + 1.6H + 1.6L (B.2.4-2)": {"D": 1.2, "H": 1.6, "L": 1.6, "E": 0.0},
    "0.9D + 1.0E + 1.6H (B.2.4-7)": {"D": 0.9, "H": 1.6, "L": 0.0, "E": 1.0},
}


@dataclass
class MaterialesMuro:
    fc: float = 21.0  # [MPa]
    fy: float = 420.0  # [MPa]
    rec_pantalla: float = 0.05  # C.7.7.1 (b), cara contra el relleno [m]
    rec_base_inferior: float = 0.075  # C.7.7.1 (a), concreto contra el suelo [m]
    rec_base_superior: float = 0.05  # C.7.7.1 (b) [m]


def _phi_vc(fc: float, d: float) -> float:
    return PHI_CORTANTE * 0.17 * math.sqrt(fc) * MPA_A_KPA * 1.0 * d


def disenar_franja(Mu: float, Vu: float, h: float, rec: float, fc: float, fy: float,
                   cortante_a_d: float | None = None) -> dict:
    """Refuerzo a flexión de una franja de 1 m de ancho y espesor h, y chequeo
    de cortante. Prueba las barras de menor a mayor: d = h - rec - db/2.
    cortante_a_d, si se da, es una función d -> Vu en la sección crítica."""
    ultimo = None
    for nombre, (db, Ab) in BARRAS.items():
        d = h - rec - db / 2
        af = acero_flexion(abs(Mu), 1.0, d, h, fc, fy)
        if "As" not in af:
            ultimo = {"cumple": False, "motivo": af["motivo"], "Mu": Mu, "Vu": Vu, "d": d}
            continue
        s = math.floor(round(Ab / af["As"] / 0.025, 9)) * 0.025
        s = min(s, math.floor(round(separacion_maxima(h) / 0.025, 9)) * 0.025)
        if s < 0.10 - 1e-9:
            continue
        Vd = cortante_a_d(d) if cortante_a_d else Vu
        phiVc = _phi_vc(fc, d)
        return {"Mu": Mu, "Vu": Vd, "d": d, "As_req": af["As_req"], "As_min": af["As_min"],
                "As": af["As"], "barra": nombre, "db": db, "s": s, "As_prov": Ab / s,
                "phiVc": phiVc, "cumple_flexion": af["cumple"], "cumple_cortante": Vd <= phiVc,
                "cumple": af["cumple"] and Vd <= phiVc, "motivo": af["motivo"]}
    return ultimo or {"cumple": False, "motivo": "Ninguna barra cumple: aumente el espesor",
                      "Mu": Mu, "Vu": Vu, "d": h - rec}


def _integrales(q, a: float, b: float, x0: float, n: int = 400) -> tuple[float, float]:
    """(integral de q entre a y b, integral de q (x - x0) entre a y b)."""
    if b <= a:
        return 0.0, 0.0
    dx = (b - a) / n
    F = M = 0.0
    for i in range(n):
        x = a + (i + 0.5) * dx
        F += q(x) * dx
        M += q(x) * (x - x0) * dx
    return F, M


def _presion_mayorada(fuerzas: list[dict], f: dict, B: float):
    """Distribución de presión de contacto con las cargas mayoradas."""
    V = sum(f[c["carga"]] * c["V"] for c in fuerzas)
    M = sum(f[c["carga"]] * (c["M_estabilizante"] - c["M_volcante"]) for c in fuerzas)
    e = B / 2 - M / V
    q1, q2, largo = presiones_contacto(V, e, B)

    def q(x):
        if largo >= B - 1e-9:
            return q1 + (q2 - q1) * x / B
        if e > 0:
            return q1 * (1 - x / largo) if x < largo else 0.0
        return q2 * (1 - (B - x) / largo) if x > B - largo else 0.0

    return q, {"V": V, "e": e, "q_puntera": q1, "q_talon": q2, "contacto": largo}


@dataclass
class DisenoMuro:
    muro: MuroVoladizo
    materiales: MaterialesMuro
    pantalla: dict
    horizontal: dict
    puntera: dict | None
    talon: dict
    reparticion_base: dict
    presiones: dict
    avisos: list[str] = field(default_factory=list)

    @property
    def cumple(self) -> bool:
        partes = [self.pantalla, self.talon] + ([self.puntera] if self.puntera else [])
        return all(p.get("cumple", False) for p in partes)

    def resumen(self) -> str:
        m, mat = self.muro, self.materiales
        lineas = [f"DISEÑO ESTRUCTURAL DEL MURO EN VOLADIZO (f'c = {mat.fc:g} MPa, fy = {mat.fy:g} MPa)"]
        for nombre, p in (("Pantalla (cara trasera)", self.pantalla), ("Puntera (cara inferior)", self.puntera),
                          ("Talón (cara superior)", self.talon)):
            if p is None:
                continue
            if "barra" not in p:
                lineas.append(f"{nombre}: {p['motivo']}")
                continue
            lineas.append(
                f"{nombre}: Mu = {p['Mu']:.1f} kN·m/m, Vu = {p['Vu']:.1f} kN/m (phiVc = {p['phiVc']:.1f}), "
                f"d = {p['d'] * 100:.1f} cm, As = {p['As']:.0f} mm2/m -> {p['barra']} c/{p['s'] * 100:.1f} cm"
                f" ({p['combinacion']})" + ("" if p["cumple"] else "  NO CUMPLE: " + (p["motivo"] or "cortante")))
        h = self.horizontal
        lineas.append(f"Pantalla, refuerzo horizontal (C.14.3.3, cuantía {h['rho']:.4f}): "
                      f"{h['As']:.0f} mm2/m -> {h['barra']} c/{h['s'] * 100:.1f} cm {h['caras']}")
        r = self.reparticion_base
        lineas.append(f"Base, refuerzo de repartición (C.7.12.2.1): {r['As']:.0f} mm2/m -> "
                      f"{r['barra']} c/{r['s'] * 100:.1f} cm")
        for a in self.avisos:
            lineas.append(f"Aviso: {a}")
        return "\n".join(lineas)


def _maximo(resultados: list[tuple[str, float, float]]):
    """(combinación, Mu, Vu) con el mayor |Mu|; también devuelve el mayor Vu."""
    nombre, Mu, _ = max(resultados, key=lambda r: abs(r[1]))
    return nombre, Mu, max(r[2] for r in resultados)


def disenar_muro_voladizo(muro: MuroVoladizo, relleno: Relleno, fundacion: SueloFundacion,
                          sobrecarga: float = 0.0, kh: float = 0.0, kv: float = 0.0,
                          materiales: MaterialesMuro | None = None,
                          franja: SobrecargaFranja | None = None) -> DisenoMuro:
    mat = materiales or MaterialesMuro()
    combos = {n: f for n, f in COMBINACIONES.items() if f["E"] == 0 or kh > 0}
    B, hb, xt = muro.B, muro.espesor_base, muro.x_trasdos
    avisos = []

    # ---------------- pantalla
    Hp, g = muro.altura_pantalla, relleno.gamma
    k = coeficientes(muro, relleno, kh, kv)
    ca = math.cos(math.radians(relleno.alpha))
    P_H = 0.5 * g * k["Ka"] * Hp ** 2 * ca
    P_L = k["Ka"] * sobrecarga * Hp * ca
    M_L = P_L * Hp / 2
    if franja is not None and franja.q > 0:
        # la franja vista desde la pantalla: b' se mide desde su cara trasera, no desde el trasdós virtual
        Pf, yf = SobrecargaFranja(franja.q, franja.ancho, franja.distancia + B - xt).empuje(Hp)
        P_L, M_L = P_L + Pf, M_L + Pf * yf
    acciones = {"H": (P_H * Hp / 3, P_H), "L": (M_L, P_L), "E": (0.0, 0.0)}
    if k["KAE"] is not None:
        dP = 0.5 * g * Hp ** 2 * ((1 - kv) * k["KAE"] - k["Ka_MO"]) * ca
        pantalla = muro.secciones_concreto()[0]
        W, yc = pantalla.peso, pantalla.centroide[1]
        acciones["E"] = (dP * 0.6 * Hp + kh * W * (yc - hb), dP + kh * W)
    res = []
    for nombre, f in combos.items():
        Mu = sum(f[c] * acciones[c][0] for c in acciones)
        Vu = sum(f[c] * acciones[c][1] for c in acciones)
        res.append((nombre, Mu, Vu))
    combo_p, Mu_p, Vu_p = _maximo(res)
    d_pantalla = disenar_franja(Mu_p, Vu_p, muro.espesor_pantalla, mat.rec_pantalla, mat.fc, mat.fy)
    d_pantalla["combinacion"] = combo_p

    # refuerzo horizontal de la pantalla (C.14.3.3) con barras No. 4 o No. 5
    t_medio = (muro.corona + muro.espesor_pantalla) / 2
    rho = 0.0020 if mat.fy >= 420 else 0.0025
    As_h = rho * t_medio * 1e6
    dos_caras = t_medio > 0.25
    sel = barra_por_metro(As_h / 2 if dos_caras else As_h, t_medio, barras=("#4", "#5"))
    horizontal = {"rho": rho, "As": As_h, **sel,
                  "caras": "en cada cara" if dos_caras else "en una capa"}

    # ---------------- base: presión de contacto mayorada
    presiones, cargas_combo = {}, {}
    for nombre, f in combos.items():
        fuerzas, _ = fuerzas_muro(muro, relleno, sobrecarga, kh if f["E"] else 0.0, kv if f["E"] else 0.0,
                                  franja)
        q, datos = _presion_mayorada(fuerzas, f, B)
        presiones[nombre] = datos
        cargas_combo[nombre] = (q, f, fuerzas)

    # puntera
    d_puntera = None
    p = muro.puntera
    if p > 0:
        res = []
        for nombre, (q, f, _) in cargas_combo.items():
            F, Mq = _integrales(q, 0.0, p, p)
            res.append((nombre, -Mq, F))
        combo_pt, Mu_pt, Vu_pt = _maximo(res)
        q_g = cargas_combo[combo_pt][0]
        d_puntera = disenar_franja(Mu_pt, Vu_pt, hb, mat.rec_base_inferior, mat.fc, mat.fy,
                                   cortante_a_d=lambda d: _integrales(q_g, 0.0, max(p - d, 0.0), p)[0])
        d_puntera["combinacion"] = combo_pt

    # talón
    Lt = B - xt
    suelo = secciones_suelo(muro, relleno)[0]
    res = []
    for nombre, (q, f, fuerzas) in cargas_combo.items():
        reduccion = 1 - (kv if f["E"] else 0.0)  # los pesos se multiplican por (1 - kv) con sismo
        abajo = [(f["D"] * muro.gamma_concreto * hb * Lt * reduccion, xt + Lt / 2)]
        abajo.append((f["H"] * suelo.peso * reduccion, suelo.centroide[0]))
        abajo.append((f["L"] * sobrecarga * Lt, xt + Lt / 2))
        for c in fuerzas:  # componentes verticales de los empujes en el trasdós virtual
            if c["tipo"] in ("empuje", "sobrecarga", "sismo") and c["V"] > 0 and c["H"] > 0:
                abajo.append((f[c["carga"]] * c["V"], B))
        F_arriba, M_arriba = _integrales(q, xt, B, xt)
        Mu = sum(P * (x - xt) for P, x in abajo) - M_arriba
        Vu = sum(P for P, _ in abajo) - F_arriba
        res.append((nombre, Mu, abs(Vu)))
    combo_t, Mu_t, Vu_t = _maximo(res)
    rec_t = mat.rec_base_superior if Mu_t >= 0 else mat.rec_base_inferior
    d_talon = disenar_franja(Mu_t, Vu_t, hb, rec_t, mat.fc, mat.fy)
    d_talon["combinacion"] = combo_t
    d_talon["cara"] = "superior" if Mu_t >= 0 else "inferior"
    if Mu_t < 0:
        avisos.append("El talón queda con tracción en la cara inferior (la presión de contacto supera "
                      "las cargas encima): revise las proporciones.")

    # repartición en la base (dirección longitudinal), C.7.12.2.1
    rho_t = cuantia_minima(mat.fy)
    As_r = rho_t * hb * 1e6
    reparticion = {"rho": rho_t, "As": As_r, **barra_por_metro(As_r, hb, barras=("#4", "#5", "#6"))}

    return DisenoMuro(muro, mat, d_pantalla, horizontal, d_puntera, d_talon, reparticion, presiones,
                      avisos)
