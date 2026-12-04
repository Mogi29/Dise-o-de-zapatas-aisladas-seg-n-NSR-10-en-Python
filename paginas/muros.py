"""Módulo de muros de contención: estabilidad externa (NSR-10 Tabla H.6.9-1)
y diseño estructural del muro en voladizo.

Marco de cuadros y etapas (flujo_app.py): la geometría, los materiales y
los suelos son comunes; la sobrecarga y el sismo son de cada etapa (por
ejemplo, construcción sin sobrecarga y servicio con sismo)."""

import math

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from matplotlib.patches import FancyArrowPatch, Polygon

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.empujes import SobrecargaFranja
from geotecnia_nsr10.muros import (LIMITES_NSR10, MaterialesMuro, MuroGravedad, MuroVoladizo, Relleno,
                                   SueloFundacion, disenar_muro_voladizo, verificar_muro)
from geotecnia_nsr10.muros.estabilidad import plano_empuje
from utilidades_app import mostrar_tabla

encabezado("Muros de contención", "muros", nivel="title")

TIPOS = {"voladizo": "En voladizo (concreto reforzado)", "gravedad": "De gravedad (concreto simple o ciclópeo)"}
CONDICIONES = ("estático", "sismo")
LIMITES = {"deslizamiento": ("Deslizamiento", 1.0, 3.0, 0.05), "volcamiento": ("Volcamiento", 1.0, 5.0, 0.1),
           "excentricidad": ("e/B máximo", 0.05, 0.5, 0.01), "portante": ("Capacidad portante", 1.0, 5.0, 0.1)}

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("geometria", "Geometría", ":material/architecture:", 1),
    Cuadro("material", "Material", ":material/texture:", 1),
    Cuadro("relleno", "Relleno", ":material/layers:", 2),
    Cuadro("fundacion", "Suelo de fundación", ":material/foundation:", 2),
    Cuadro("sobrecarga", "Sobrecarga", ":material/download:", 3),
    Cuadro("sismo", "Sismo", ":material/earthquake:", 3),
    Cuadro("verificacion", "Verificación", ":material/fact_check:", 4),
    Cuadro("capacidad", "Capacidad portante", ":material/bar_chart:", 4),
    Cuadro("dimensionamiento", "Dimensionamiento", ":material/square_foot:", 4),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 5),
]
CONFIGURACION = [Opcion("tipo", "Tipo de muro", st.selectbox, {
    "format_func": TIPOS.get,
    "help": "En voladizo: pantalla y base de concreto reforzado; el suelo sobre el talón ayuda a "
            "estabilizarlo. De gravedad: se estabiliza con su propio peso."}, (list(TIPOS),))]
for _cond in CONDICIONES:
    for _clave, (_etiqueta, _min, _max, _paso) in LIMITES.items():
        CONFIGURACION.append(Opcion(f"lim_{_cond}_{_clave}", f"{_etiqueta} ({_cond})", st.number_input, {
            "min_value": _min, "max_value": _max, "step": _paso,
            "help": "Mínimo de la NSR-10 por defecto (Tabla H.6.9-1 y, para la capacidad portante, Tabla "
                    "H.4.7-1). Cámbielo, por ejemplo, para una condición de construcción."}))

f = Flujo("muros", CUADROS, comun={
    "tipo": "voladizo",
    **{f"lim_{c}_{k}": round(LIMITES_NSR10[c][k], 4) for c in CONDICIONES for k in LIMITES},
    # voladizo
    "hp": 4.0, "tc": 0.25, "tb": 0.40, "hb": 0.5, "pt": 1.0, "tl": 3.0, "gc": 24.0,
    # gravedad
    "hc": 3.5, "cor": 0.5, "tf": 0.3, "tt": 1.6, "hb_g": 0.5, "pt_g": 0.6, "tl_g": 0.3, "gc_g": 23.0,
    "fc": 21.0, "fy": 420.0,
    "g1": 18.0, "phi1": 32.0, "alfa": 0.0, "delta": None, "imponer_ka": False, "ka": 0.33,
    "g2": 18.0, "phi2": 30.0, "c_2": 20.0, "D": 1.2, "k1": round(2 / 3, 3), "k2": round(2 / 3, 3),
}, etapa={"q": 10.0, "qf": 0.0, "af": 2.0, "bf": 1.0, "sismo": True, "amax": 0.25, "relacion": 0.80, "kv": 0.0})

# ---------------------------------------------------------------------------
# Cuadros de entrada
# ---------------------------------------------------------------------------
with f.cuadro:
    tipo = f.valor("tipo")
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "muros")
        f.cuadro_configuracion(CONFIGURACION, "Normativa: NSR-10, Título H (estabilidad) y Título C (concreto). "
                                              "Factores de seguridad mínimos:")

    elif f.activo == "geometria":
        encabezado("Geometría", "muros")
        st.caption(f"Muro {TIPOS[tipo].lower()} (el tipo se cambia en Configuración).")
        c1, c2, c3 = st.columns(3)
        if tipo == "voladizo":
            f.widget(c1.number_input, "hp", "Altura de la pantalla [m]", min_value=0.5, max_value=15.0, step=0.1,
                     help="De la cara superior de la base a la corona.")
            f.widget(c2.number_input, "tc", "Espesor en la corona [m]", min_value=0.15, max_value=2.0, step=0.05,
                     help="Espesor de la pantalla arriba. Valor práctico mínimo: 20 a 25 cm.")
            f.widget(c3.number_input, "tb", "Espesor en el arranque [m]", min_value=0.15, max_value=3.0,
                     step=0.05, help="Espesor de la pantalla sobre la base. La cara trasera es vertical y la "
                                     "delantera se inclina si este espesor es mayor que el de la corona.")
            f.widget(c1.number_input, "hb", "Espesor de la base [m]", min_value=0.2, max_value=3.0, step=0.05,
                     help="Espesor de la losa de base (zapata del muro).")
            f.widget(c2.number_input, "pt", "Puntera [m]", min_value=0.0, max_value=10.0, step=0.1,
                     help="Longitud de la base delante de la pantalla (lado excavado).")
            f.widget(c3.number_input, "tl", "Talón [m]", min_value=0.1, max_value=15.0, step=0.1,
                     help="Longitud de la base detrás de la pantalla (lado del relleno). El suelo encima del "
                          "talón estabiliza el muro.")
        else:
            f.widget(c1.number_input, "hc", "Altura del cuerpo [m]", min_value=0.5, max_value=10.0, step=0.1,
                     help="De la cara superior de la base (o del terreno de apoyo si no hay base) a la corona.")
            f.widget(c2.number_input, "cor", "Ancho de la corona [m]", min_value=0.2, max_value=3.0, step=0.05,
                     help="Ancho del muro arriba.")
            f.widget(c3.number_input, "tf", "Talud frontal [m]", min_value=0.0, max_value=5.0, step=0.05,
                     help="Proyección horizontal de la cara delantera inclinada.")
            f.widget(c1.number_input, "tt", "Talud trasero [m]", min_value=0.0, max_value=6.0, step=0.05,
                     help="Proyección horizontal de la cara trasera inclinada. Define el ángulo theta de la "
                          "cara trasera con la vertical para Coulomb.")
            f.widget(c2.number_input, "hb_g", "Espesor de la base [m]", min_value=0.0, max_value=3.0, step=0.05,
                     help="0 si el cuerpo se apoya directamente sobre el terreno.")
            f.widget(c3.number_input, "pt_g", "Puntera [m]", min_value=0.0, max_value=5.0, step=0.05,
                     help="Saliente de la base delante del cuerpo (requiere base).")
            f.widget(c1.number_input, "tl_g", "Talón [m]", min_value=0.0, max_value=5.0, step=0.05,
                     help="Saliente de la base detrás del cuerpo (requiere base). Por simplicidad no se cuenta "
                          "el suelo encima.")
        f.nota_etapa("hp")

    elif f.activo == "material":
        encabezado("Material", "muros_diseno")
        c1, c2, c3 = st.columns(3)
        if tipo == "voladizo":
            f.widget(c1.number_input, "gc", "gamma concreto [kN/m3]", min_value=18.0, max_value=26.0, step=0.5,
                     help="Peso unitario del concreto reforzado.")
            f.widget(c2.number_input, "fc", "f'c [MPa]", min_value=17.5, max_value=56.0, step=3.5,
                     help="Resistencia especificada a la compresión del concreto.")
            f.widget(c3.number_input, "fy", "fy [MPa]", min_value=240.0, max_value=520.0, step=10.0,
                     help="Resistencia a la fluencia del refuerzo.")
        else:
            f.widget(c1.number_input, "gc_g", "gamma del muro [kN/m3]", min_value=15.0, max_value=26.0, step=0.5,
                     help="Peso unitario del concreto simple o ciclópeo (verificar con el material real).")

    elif f.activo == "relleno":
        encabezado("Relleno", "empujes")
        c1, c2, c3 = st.columns(3)
        f.widget(c1.number_input, "g1", "gamma del relleno [kN/m3]", min_value=12.0, max_value=24.0, step=0.5,
                 help="Peso unitario del relleno detrás del muro.")
        phi1 = f.widget(c2.number_input, "phi1", "phi del relleno [°]", min_value=15.0, max_value=45.0, step=1.0,
                        help="Ángulo de fricción del relleno, que se supone granular y drenado (sin cohesión ni "
                             "presión de agua, NSR-10 H.6.5).")
        f.widget(c3.number_input, "alfa", "Inclinación del relleno alpha [°]", min_value=0.0, max_value=40.0,
                 step=1.0, help="Ángulo de la superficie del relleno con la horizontal; debe ser menor que phi.")
        if tipo == "gravedad":
            f.widget(c1.number_input, "delta", "Fricción muro-relleno delta [°]", min_value=0.0, max_value=45.0,
                     step=0.5, placeholder=f"2/3 phi = {2 / 3 * phi1:.2f}",
                     help="Para Coulomb sobre la cara trasera. Vacío: 2/3 de phi.")
        if f.widget(c2.checkbox, "imponer_ka", "Imponer Ka",
                    help="Usar el coeficiente activo del estudio de suelos en lugar del calculado con Rankine "
                         "o Coulomb."):
            f.widget(c3.number_input, "ka", "Ka impuesto", min_value=0.05, max_value=0.95, step=0.01)

    elif f.activo == "fundacion":
        encabezado("Suelo de fundación", "capacidad")
        c1, c2, c3 = st.columns(3)
        f.widget(c1.number_input, "g2", "gamma [kN/m3]", min_value=12.0, max_value=24.0, step=0.5,
                 help="Peso unitario del suelo bajo la base (use gamma' si el nivel freático está en la base).")
        f.widget(c2.number_input, "phi2", "phi [°]", min_value=0.0, max_value=45.0, step=1.0,
                 help="Ángulo de fricción bajo la base.")
        f.widget(c3.number_input, "c_2", "c [kPa]", min_value=0.0, max_value=300.0, step=5.0,
                 help="Cohesión del suelo bajo la base.")
        f.widget(c1.number_input, "D", "Desplante D [m]", min_value=0.0, max_value=10.0, step=0.1,
                 help="Profundidad de la cara inferior de la base bajo el terreno frente al muro. NSR-10 "
                      "H.6.7 (a): al menos 1 m.")
        f.widget(c2.number_input, "k1", "k1 (fricción de la base)", min_value=0.3, max_value=1.0, step=0.05,
                 help="La fricción base-suelo es k1 phi. Valores usuales: 1/2 a 2/3.")
        f.widget(c3.number_input, "k2", "k2 (adhesión de la base)", min_value=0.0, max_value=1.0, step=0.05,
                 help="La adhesión base-suelo es k2 c. Valores usuales: 1/2 a 2/3.")

    elif f.activo == "sobrecarga":
        encabezado("Sobrecarga", "muros")
        f.widget(st.number_input, "q", "Sobrecarga q [kPa]", min_value=0.0, max_value=100.0, step=1.0,
                 help="Carga uniforme sobre el relleno (tráfico, acopios). Su empuje siempre se cuenta; su peso "
                      "sobre el talón solo en la capacidad portante.")
        st.markdown("**Sobrecarga en franja**")
        c1, c2, c3 = st.columns(3)
        f.widget(c1.number_input, "qf", "q de la franja [kPa]", min_value=0.0, max_value=500.0, step=5.0,
                 help="Carga en una franja paralela al muro (zapata corrida, vía, acopio). Cero si no hay. Su "
                      "empuje se calcula por elasticidad (Das, Ec. 7.33 a 7.39) y se suma al empuje activo.")
        f.widget(c2.number_input, "af", "Ancho a' [m]", min_value=0.1, max_value=50.0, step=0.5,
                 help="Ancho de la franja, perpendicular al muro.")
        f.widget(c3.number_input, "bf", "Distancia b' [m]", min_value=0.0, max_value=50.0, step=0.5,
                 help="Distancia del borde cercano de la franja al plano del empuje (el trasdós virtual en el "
                      "voladizo, la cara trasera en el muro de gravedad).")
        f.nota_etapa("q")

    elif f.activo == "sismo":
        encabezado("Sismo", "muros")
        if f.widget(st.checkbox, "sismo", "Incluir sismo",
                    help="Condición seudoestática con Mononobe-Okabe (NSR-10 H.6.8)."):
            c1, c2, c3 = st.columns(3)
            amax = f.widget(c1.number_input, "amax", "a_max [g]", min_value=0.0, max_value=1.0, step=0.01,
                            help="Aceleración máxima del terreno: la del espectro de diseño para periodo cero o "
                                 "la de la microzonificación (NSR-10 H.5.2.5).")
            relacion = f.widget(c2.number_input, "relacion", "k_h / a_max", min_value=0.5, max_value=1.0,
                                step=0.05, help="NSR-10 Tabla H.5.2-1: mínimo 0.80 para suelos sin análisis de "
                                                "amplificación.")
            f.widget(c3.number_input, "kv", "k_v", min_value=-0.3, max_value=0.3, step=0.01,
                     help="Coeficiente sísmico vertical; usualmente se toma 0. Positivo reduce los pesos.")
            st.metric("k_h", f"{amax * relacion:.3f}")
        f.nota_etapa("sismo")


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def modelo(i: int | None = None):
    """Muro, relleno, fundación, cargas y límites de la etapa i. Lanza ValueError."""
    d = f.datos(i)
    if d.tipo == "voladizo":
        muro = MuroVoladizo(d.hp, d.hb, d.tc, d.tb, d.pt, d.tl, d.gc)
        delta = None
    else:
        muro = MuroGravedad(d.hc, d.cor, d.tf, d.tt, d.hb_g, d.pt_g, d.tl_g, d.gc_g)
        delta = d.delta if d.delta is not None else round(2 / 3 * d.phi1, 2)
    relleno = Relleno(d.g1, d.phi1, d.alfa, delta, d.ka if d.imponer_ka else None)
    fundacion = SueloFundacion(d.g2, d.phi2, d.c_2, d.D, d.k1, d.k2)
    kh, kv = (d.amax * d.relacion, d.kv) if d.sismo else (0.0, 0.0)
    limites = {c: {k: getattr(d, f"lim_{c}_{k}") for k in LIMITES} for c in CONDICIONES}
    franja = SobrecargaFranja(d.qf, d.af, d.bf) if d.qf > 0 else None
    return muro, relleno, fundacion, d.q, kh, kv, limites, franja


r = error = None
try:
    muro, relleno, fundacion, q, kh, kv, limites, franja = modelo()
    r = verificar_muro(muro, relleno, fundacion, q, kh, kv, limites, franja)
except ValueError as e:
    error = str(e)
condiciones = [c for c in CONDICIONES if r and r[c] is not None]
RESULTADOS = ("verificacion", "capacidad", "dimensionamiento", "memoria")


def dibujar(muro, relleno, fundacion, q, res=None, figsize=(10, 3.6)):
    """Sección del muro con el relleno; con `res`, también el diagrama de
    empuje, las fuerzas y la presión de contacto."""
    H, B = muro.H, muro.B
    plano = plano_empuje(muro, relleno)
    ta = math.tan(math.radians(relleno.alpha))
    x_izq, x_der = -0.45 * H - 0.5, B + 0.8 * H
    y_fondo = -0.45 * H
    y_tope = max(plano.altura, H) + 0.25 * H
    # ancho que llena la proporción de la figura, repartido a los dos lados
    falta = figsize[0] / figsize[1] * (y_tope - y_fondo) - (x_der - x_izq)
    if falta > 0:
        x_izq, x_der = x_izq - 0.4 * falta, x_der + 0.6 * falta
    fig, ax = plt.subplots(figsize=figsize)
    ax.add_patch(Polygon([(x_izq, y_fondo), (x_der, y_fondo), (x_der, 0), (x_izq, 0)],
                         color="#c2b280", alpha=0.6, lw=0))
    ax.add_patch(Polygon([(x_izq, 0), (muro.B * 0.5, 0), (muro.B * 0.5, fundacion.D), (x_izq, fundacion.D)],
                         color="#c2b280", alpha=0.6, lw=0))
    xt = muro.x_trasdos
    sup = [(x, H + (x - xt) * ta) for x in np.linspace(xt, x_der, 30)]
    ax.add_patch(Polygon([(xt, 0)] + sup + [(x_der, 0)], color="#d9c9a3", lw=0))
    ax.plot([p[0] for p in sup], [p[1] for p in sup], color="0.3", lw=1.2)
    ax.plot([x_izq, 0], [fundacion.D, fundacion.D], color="0.3", lw=1.2)
    ax.add_patch(Polygon(muro.contorno(), facecolor="0.75", edgecolor="0.2", lw=1.5, hatch="//", zorder=3))
    if q > 0:
        for x in np.linspace(xt + 0.1 * H, x_der - 0.1 * H, 8):
            y = H + (x - xt) * ta
            ax.annotate("", (x, y + 0.02 * H), (x, y + 0.14 * H),
                        arrowprops={"arrowstyle": "->", "color": "tab:purple", "lw": 1})
        ax.text((xt + x_der) / 2, H + ((xt + x_der) / 2 - xt) * ta + 0.16 * H, f"q = {q:g} kPa", ha="center",
                fontsize=7, color="tab:purple")
    if res is not None:
        Hp = plano.altura
        K = res.empuje["Ka"]
        p_max = K * relleno.gamma * Hp + K * q
        escala = 0.3 * H / p_max if p_max > 0 else 0
        ys = np.linspace(0, Hp, 30)
        xs_plano = [plano.x(y) for y in ys]
        pres = [K * q + K * relleno.gamma * (Hp - y) for y in ys]
        ax.plot(xs_plano, ys, color="tab:red", ls="--", lw=1, zorder=4)
        ax.fill_betweenx(ys, xs_plano, [x + p * escala for x, p in zip(xs_plano, pres)],
                         color="tab:red", alpha=0.18, zorder=4)
        ax.text(plano.x(Hp) + 0.05, Hp + 0.03 * H, f"{plano.teoria}\nKa = {K:.3f}", fontsize=7,
                color="tab:red", va="bottom")
        F_max = max(math.hypot(x["V"], x["H"]) for x in res.fuerzas)
        for x in res.fuerzas:
            if x["y"] is None or (x["V"] == 0 and x["H"] == 0):
                continue
            mag = math.hypot(x["V"], x["H"])
            largo = max(0.35 * H * mag / F_max, 0.08 * H)
            dx, dy = -x["H"] / mag * largo, -x["V"] / mag * largo
            x1, y1 = x["x"], x["y"]
            if x["tipo"] == "peso":
                ini, fin, color, etiqueta = (x1, y1 - dy), (x1, y1), "0.1", f"W = {x['V']:.0f}"
            else:
                ini, fin = (x1 - dx, y1 - dy), (x1, y1)
                color = "tab:orange" if x["tipo"] == "sismo" else "tab:red"
                etiqueta = f"{mag:.0f}"
            ax.add_patch(FancyArrowPatch(ini, fin, arrowstyle="-|>", mutation_scale=10, color=color, lw=1.2,
                                         zorder=6))
            ax.text(ini[0] + 0.03 * H, ini[1], etiqueta, fontsize=6.5, color=color, zorder=7)
        e = res.capacidad["e"]
        q1, q2, largo = res.q_puntera, res.q_talon, res.contacto
        esc_q = 0.22 * H / max(q1, q2)
        if largo >= B - 1e-9:
            pts = [(0, 0), (B, 0), (B, -q2 * esc_q), (0, -q1 * esc_q)]
        elif e > 0:
            pts = [(0, 0), (largo, 0), (0, -q1 * esc_q)]
        else:
            pts = [(B - largo, 0), (B, 0), (B, -q2 * esc_q)]
        ax.add_patch(Polygon(pts, color="tab:blue", alpha=0.25, zorder=4))
        ax.text(0, -q1 * esc_q - 0.04 * H, f"{q1:.0f} kPa", fontsize=7, color="tab:blue", ha="center", va="top")
        ax.text(B, -q2 * esc_q - 0.04 * H, f"{q2:.0f} kPa", fontsize=7, color="tab:blue", ha="center", va="top")
    ax.annotate("", (0, -0.36 * H), (B, -0.36 * H), arrowprops=dict(arrowstyle="<->", color="0.2"))
    ax.text(B / 2, -0.35 * H, f"B = {B:.2f} m", ha="center", va="bottom", fontsize=7)
    ax.set_xlim(x_izq, x_der)
    ax.set_ylim(y_fondo, y_tope)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout(pad=0.2)
    return fig


with f.dibujo:
    try:
        muro_d, relleno_d, fundacion_d, q_d, *_ = modelo()
        res_d = r["estático"] if r is not None and f.activo in RESULTADOS else None
        fig = dibujar(muro_d, relleno_d, fundacion_d, q_d, res_d)
        st.pyplot(fig)
        plt.close(fig)
        st.caption(f"Etapa {f.etapa + 1} de {f.n_etapas}. B = {muro_d.B:.2f} m, H = {muro_d.H:.2f} m "
                   f"(B/H = {muro_d.B / muro_d.H:.2f})." + (" Fuerzas de la condición estática." if res_d else ""))
    except ValueError as e:
        st.warning(f"No se puede dibujar el muro: {e}")


def tabla_chequeos(res, filtro):
    return [{
        "Verificación": c["verificacion"], "Valor": c["valor"], "Límite": f"{c['operador']} {c['limite']:.3f}",
        "Estado": "Cumple" if c["cumple"] else "No cumple", "Referencia NSR-10": c["referencia"],
    } for c in res.chequeos if filtro(c)]


def es_portante(c) -> bool:
    return "portante" in c["verificacion"].lower()


# ---------------------------------------------------------------------------
# Cuadros de resultados
# ---------------------------------------------------------------------------
if f.activo in RESULTADOS:
    with f.cuadro:
        if error is not None:
            st.error(f"No se pudo verificar el muro: {error}")
            st.stop()

        if f.activo == "verificacion":
            encabezado(f"Verificación de la etapa {f.etapa + 1}", "muros")
            pestanas = st.tabs(["Condición estática"] + (["Condición sísmica"] if r["sismo"] else []))
            for pestana, cond in zip(pestanas, condiciones):
                res = r[cond]
                with pestana:
                    m1, m2, m3 = st.columns(3)
                    m1.metric("FS volcamiento", f"{res.FS_volcamiento:.2f}",
                              f"mínimo {limites[cond]['volcamiento']:.2f}", delta_color="off", delta_arrow="off")
                    m2.metric("FS deslizamiento", f"{res.FS_deslizamiento:.2f}",
                              f"mínimo {limites[cond]['deslizamiento']:.2f}", delta_color="off", delta_arrow="off")
                    m3.metric("e/B", f"{abs(res.e) / muro.B:.3f}", f"máximo {limites[cond]['excentricidad']:.3f}",
                              delta_color="off", delta_arrow="off")
                    if res.cumple:
                        st.success(f"El muro cumple todas las verificaciones de la condición {cond}.")
                    else:
                        st.error(f"El muro no cumple en la condición {cond}: "
                                 + ", ".join(c["verificacion"][0].lower() + c["verificacion"][1:]
                                             for c in res.chequeos if not c["cumple"]) + ".")
                    mostrar_tabla(tabla_chequeos(res, lambda c: not es_portante(c)), {"Valor": 3})
                    st.markdown(
                        f"ΣV = {res.V:.1f} kN, ΣH = {res.Fh:.1f} kN, ΣMR = {res.MR:.1f} kN·m, ΣMo = {res.Mo:.1f} "
                        f"kN·m; e = {abs(res.e):.3f} m hacia {'la puntera' if res.e >= 0 else 'el talón'} "
                        f"(B/6 = {muro.B / 6:.3f} m).")
                    st.caption(f"Con el empuje pasivo frente a la puntera (Pp = {res.Pp:.1f} kN/m), el FS al "
                               f"deslizamiento sería {res.FS_deslizamiento_pasivo:.2f}; la NSR-10 (H.6.7 b) exige "
                               "cumplir sin él.")
                    for aviso in res.avisos:
                        st.warning(aviso)
                    st.markdown("**Fuerzas por metro de muro** (momentos respecto a la punta de la puntera)")
                    mostrar_tabla([{
                        "Fuerza": x["nombre"], "V [kN]": x["V"], "H [kN]": x["H"], "x [m]": x["x"], "y [m]": x["y"],
                        "MR [kN·m]": x["M_estabilizante"], "Mo [kN·m]": x["M_volcante"],
                        "Nota": "solo capacidad portante" if x["solo_portante"] else "",
                    } for x in res.fuerzas], {"x [m]": 3, "y [m]": 3})

        elif f.activo == "capacidad":
            encabezado(f"Capacidad portante de la etapa {f.etapa + 1}", "capacidad")
            pestanas = st.tabs(["Condición estática"] + (["Condición sísmica"] if r["sismo"] else []))
            for pestana, cond in zip(pestanas, condiciones):
                res = r[cond]
                cap = res.capacidad
                with pestana:
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("FS capacidad portante", f"{res.FS_portante:.2f}",
                              f"mínimo {limites[cond]['portante']:.2f}", delta_color="off", delta_arrow="off")
                    m2.metric("qu [kPa]", f"{cap['qu']:.0f}")
                    m3.metric("Presión en la puntera [kPa]", f"{res.q_puntera:.1f}")
                    m4.metric("Presión en el talón [kPa]", f"{res.q_talon:.1f}")
                    mostrar_tabla(tabla_chequeos(res, es_portante), {"Valor": 3})
                    st.markdown(f"Ancho efectivo B' = {cap['B_ef']:.2f} m, carga inclinada {cap['psi']:.1f}°; "
                                f"{res.contacto:.2f} m de {muro.B:.2f} m de la base comprimidos.")
                    st.caption("Las presiones de contacto y la capacidad portante incluyen la sobrecarga sobre el "
                               "talón; las sumas de fuerzas y momentos no (no se cuenta como estabilizante).")

        elif f.activo == "dimensionamiento":
            encabezado("Diseño estructural", "muros_diseno")
            if f.valor("tipo") != "voladizo":
                st.info("El diseño estructural está disponible para el muro en voladizo. El de gravedad se "
                        "verifica solo por estabilidad.")
            else:
                dd = f.datos()
                try:
                    dm = disenar_muro_voladizo(muro, relleno, fundacion, q, kh, kv,
                                               MaterialesMuro(fc=dd.fc, fy=dd.fy), franja)
                except ValueError as e:
                    st.error(f"No se pudo diseñar el refuerzo: {e}")
                    st.stop()
                filas = []
                for nombre, p in (("Pantalla", dm.pantalla), ("Puntera", dm.puntera), ("Talón", dm.talon)):
                    if p is None:
                        continue
                    if "barra" not in p:
                        filas.append({"Elemento": nombre, "Refuerzo": p["motivo"], "Estado": "No cumple"})
                        continue
                    filas.append({
                        "Elemento": nombre, "Mu [kN·m/m]": p["Mu"], "Vu [kN/m]": p["Vu"], "phiVc [kN/m]": p["phiVc"],
                        "d [cm]": p["d"] * 100, "As [mm²/m]": p["As"],
                        "Refuerzo": f"{p['barra']} c/{p['s'] * 100:.1f} cm", "Combinación": p["combinacion"],
                        "Estado": "Cumple" if p["cumple"] else "No cumple",
                    })
                mostrar_tabla(filas, {"Mu [kN·m/m]": 1, "Vu [kN/m]": 1, "phiVc [kN/m]": 1, "d [cm]": 1,
                                      "As [mm²/m]": 0})
                h = dm.horizontal
                st.write(f"**Refuerzo horizontal de la pantalla** (C.14.3.3, cuantía {h['rho']:.4f}): "
                         f"{h['barra']} c/{h['s'] * 100:.1f} cm {h['caras']}.  **Repartición en la base** "
                         f"(C.7.12.2.1): {dm.reparticion_base['barra']} c/{dm.reparticion_base['s'] * 100:.1f} cm.")
                for aviso in dm.avisos:
                    st.warning(aviso)
                st.caption("Refuerzo principal: pantalla en la cara del relleno, puntera en la cara inferior y "
                           "talón en la cara superior. Faltan longitudes de desarrollo, traslapos y despiece.")

        else:
            encabezado(f"Memoria de cálculo de la etapa {f.etapa + 1}", "muros")
            memorias = [r[c].resumen() for c in condiciones]
            if f.valor("tipo") == "voladizo":
                dd = f.datos()
                try:
                    memorias.append(disenar_muro_voladizo(muro, relleno, fundacion, q, kh, kv,
                                                          MaterialesMuro(fc=dd.fc, fy=dd.fy), franja).resumen())
                except ValueError as e:
                    memorias.append(f"Diseño estructural: {e}")
            f.memoria("\n\n".join(memorias), f"Memoria de cálculo del muro, etapa {f.etapa + 1}")
