"""Módulo de muros de contención: estabilidad externa (NSR-10 Tabla H.6.9-1)
y diseño estructural del muro en voladizo."""

import math

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from matplotlib.patches import FancyArrowPatch, Polygon

from ayuda_app import encabezado
from geotecnia_nsr10.muros import (LIMITES_NSR10, MaterialesMuro, MuroGravedad, MuroVoladizo, Relleno,
                                   SueloFundacion, disenar_muro_voladizo, verificar_muro)
from geotecnia_nsr10.muros.estabilidad import plano_empuje
from utilidades_app import mostrar_tabla

encabezado("Muros de contención", "muros", nivel="title")

with st.sidebar:
    st.header("Tipo de muro")
    tipo = st.radio("Tipo", ["voladizo", "gravedad"], label_visibility="collapsed",
                    format_func=lambda t: {"voladizo": "En voladizo (concreto reforzado)",
                                           "gravedad": "De gravedad (concreto simple o ciclópeo)"}[t],
                    help="En voladizo: pantalla y base de concreto reforzado; el suelo sobre el talón "
                         "ayuda a estabilizarlo. De gravedad: se estabiliza con su propio peso.")
    st.caption("Normativa: NSR-10, Título H (estabilidad) y Título C (concreto).")

tabs = st.tabs(["Geometría", "Relleno", "Suelo de fundación", "Cargas y sismo",
                "Materiales" if tipo == "voladizo" else "Factores de seguridad"])

with tabs[0]:
    encabezado("Geometría", "muros", nivel="markdown")
    c1, c2, c3 = st.columns(3)
    if tipo == "voladizo":
        hp = c1.number_input("Altura de la pantalla [m]", 0.5, 15.0, 4.0, 0.1,
                             help="De la cara superior de la base a la corona.")
        tc = c2.number_input("Espesor en la corona [m]", 0.15, 2.0, 0.25, 0.05,
                             help="Espesor de la pantalla arriba. Valor práctico mínimo: 20 a 25 cm.")
        tb = c3.number_input("Espesor en el arranque [m]", 0.15, 3.0, 0.40, 0.05,
                             help="Espesor de la pantalla sobre la base. La cara trasera es vertical y "
                                  "la delantera se inclina si este espesor es mayor que el de la corona.")
        hb = c1.number_input("Espesor de la base [m]", 0.2, 3.0, 0.5, 0.05,
                             help="Espesor de la losa de base (zapata del muro).")
        pt = c2.number_input("Puntera [m]", 0.0, 10.0, 1.0, 0.1,
                             help="Longitud de la base delante de la pantalla (lado excavado).")
        tl = c3.number_input("Talón [m]", 0.1, 15.0, 3.0, 0.1,
                             help="Longitud de la base detrás de la pantalla (lado del relleno). "
                                  "El suelo encima del talón estabiliza el muro.")
        gc = c1.number_input("gamma concreto [kN/m3]", 18.0, 26.0, 24.0, 0.5,
                             help="Peso unitario del concreto reforzado.")
        try:
            muro = MuroVoladizo(hp, hb, tc, tb, pt, tl, gc)
        except ValueError as e:
            st.error(str(e))
            st.stop()
    else:
        hc = c1.number_input("Altura del cuerpo [m]", 0.5, 10.0, 3.5, 0.1,
                             help="De la cara superior de la base (o del terreno de apoyo si no hay "
                                  "base) a la corona.")
        cor = c2.number_input("Ancho de la corona [m]", 0.2, 3.0, 0.5, 0.05,
                              help="Ancho del muro arriba.")
        tf = c3.number_input("Talud frontal [m]", 0.0, 5.0, 0.3, 0.05,
                             help="Proyección horizontal de la cara delantera inclinada.")
        tt = c1.number_input("Talud trasero [m]", 0.0, 6.0, 1.6, 0.05,
                             help="Proyección horizontal de la cara trasera inclinada. Define el ángulo "
                                  "theta de la cara trasera con la vertical para Coulomb.")
        hb = c2.number_input("Espesor de la base [m]", 0.0, 3.0, 0.5, 0.05,
                             help="0 si el cuerpo se apoya directamente sobre el terreno.")
        pt = c3.number_input("Puntera [m]", 0.0, 5.0, 0.6, 0.05,
                             help="Saliente de la base delante del cuerpo (requiere base).")
        tl = c1.number_input("Talón [m]", 0.0, 5.0, 0.3, 0.05,
                             help="Saliente de la base detrás del cuerpo (requiere base). Por "
                                  "simplicidad no se cuenta el suelo encima.")
        gc = c2.number_input("gamma del muro [kN/m3]", 15.0, 26.0, 23.0, 0.5,
                             help="Peso unitario del concreto simple o ciclópeo (verificar con el "
                                  "material real).")
        try:
            muro = MuroGravedad(hc, cor, tf, tt, hb, pt, tl, gc)
        except ValueError as e:
            st.error(str(e))
            st.stop()
    st.caption(f"Ancho de la base B = {muro.B:.2f} m, altura total H = {muro.H:.2f} m "
               f"(B/H = {muro.B / muro.H:.2f}).")

with tabs[1]:
    encabezado("Relleno", "empujes", nivel="markdown")
    c1, c2, c3 = st.columns(3)
    g1 = c1.number_input("gamma del relleno [kN/m3]", 12.0, 24.0, 18.0, 0.5,
                         help="Peso unitario del relleno detrás del muro.")
    phi1 = c2.number_input("phi del relleno [°]", 15.0, 45.0, 32.0, 1.0,
                           help="Ángulo de fricción del relleno, que se supone granular y drenado "
                                "(sin cohesión ni presión de agua, NSR-10 H.6.5).")
    alfa = c3.number_input("Inclinación del relleno alpha [°]", 0.0, 40.0, 0.0, 1.0,
                           help="Ángulo de la superficie del relleno con la horizontal; debe ser "
                                "menor que phi.")
    delta = None
    if tipo == "gravedad":
        delta = c1.number_input("Fricción muro-relleno delta [°]", 0.0, 45.0, round(2 / 3 * phi1, 2), 0.5,
                                help="Para Coulomb sobre la cara trasera. Valor usual: 2/3 de phi.")
    ka_usuario = None
    if c2.checkbox("Imponer Ka", help="Usar el coeficiente activo del estudio de suelos en lugar "
                                      "del calculado con Rankine o Coulomb."):
        ka_usuario = c3.number_input("Ka impuesto", 0.05, 0.95, 0.33, 0.01)
    try:
        relleno = Relleno(g1, phi1, alfa, delta, ka_usuario)
    except ValueError as e:
        st.error(str(e))
        st.stop()

with tabs[2]:
    encabezado("Suelo de fundación", "capacidad", nivel="markdown")
    c1, c2, c3 = st.columns(3)
    g2 = c1.number_input("gamma [kN/m3]", 12.0, 24.0, 18.0, 0.5,
                         help="Peso unitario del suelo bajo la base (use gamma' si el nivel freático "
                              "está en la base).")
    phi2 = c2.number_input("phi [°]", 0.0, 45.0, 30.0, 1.0, help="Ángulo de fricción bajo la base.")
    c_2 = c3.number_input("c [kPa]", 0.0, 300.0, 20.0, 5.0, help="Cohesión del suelo bajo la base.")
    D = c1.number_input("Desplante D [m]", 0.0, 10.0, 1.2, 0.1,
                        help="Profundidad de la cara inferior de la base bajo el terreno frente al "
                             "muro. NSR-10 H.6.7 (a): al menos 1 m.")
    k1 = c2.number_input("k1 (fricción de la base)", 0.3, 1.0, round(2 / 3, 3), 0.05,
                         help="La fricción base-suelo es k1 phi. Valores usuales: 1/2 a 2/3.")
    k2 = c3.number_input("k2 (adhesión de la base)", 0.0, 1.0, round(2 / 3, 3), 0.05,
                         help="La adhesión base-suelo es k2 c. Valores usuales: 1/2 a 2/3.")
    fundacion = SueloFundacion(g2, phi2, c_2, D, k1, k2)

with tabs[3]:
    encabezado("Cargas y sismo", "muros", nivel="markdown")
    c1, c2, c3 = st.columns(3)
    q = c1.number_input("Sobrecarga q [kPa]", 0.0, 100.0, 10.0, 1.0,
                        help="Carga uniforme sobre el relleno (tráfico, acopios). Su empuje siempre "
                             "se cuenta; su peso sobre el talón solo en la capacidad portante.")
    kh = kv = 0.0
    if c2.checkbox("Incluir sismo", value=True,
                   help="Condición seudoestática con Mononobe-Okabe (NSR-10 H.6.8)."):
        amax = c2.number_input("a_max [g]", 0.0, 1.0, 0.25, 0.01,
                               help="Aceleración máxima del terreno: la del espectro de diseño para "
                                    "periodo cero o la de la microzonificación (NSR-10 H.5.2.5).")
        relacion = c3.number_input("k_h / a_max", 0.5, 1.0, 0.80, 0.05,
                                   help="NSR-10 Tabla H.5.2-1: mínimo 0.80 para suelos sin análisis "
                                        "de amplificación.")
        kv = c3.number_input("k_v", -0.3, 0.3, 0.0, 0.01,
                             help="Coeficiente sísmico vertical; usualmente se toma 0. Positivo "
                                  "reduce los pesos.")
        kh = amax * relacion
        c1.metric("k_h", f"{kh:.3f}")

with tabs[4]:
    if tipo == "voladizo":
        encabezado("Materiales", "muros_diseno", nivel="markdown")
        c1, c2 = st.columns(2)
        fc = c1.number_input("f'c [MPa]", 17.5, 56.0, 21.0, 3.5,
                             help="Resistencia especificada a la compresión del concreto.")
        fy = c2.number_input("fy [MPa]", 240.0, 520.0, 420.0, 10.0,
                             help="Resistencia a la fluencia del refuerzo.")
    with st.expander("Factores de seguridad mínimos", expanded=tipo == "gravedad"):
        st.caption("Por defecto, los de la NSR-10 (Tabla H.6.9-1 y Tabla H.4.7-1). Cámbielos, por "
                   "ejemplo, para una condición de construcción.")
        limites = {}
        for cond in ("estático", "sismo"):
            base = LIMITES_NSR10[cond]
            cols = st.columns(4)
            limites[cond] = {
                "deslizamiento": cols[0].number_input(f"Deslizamiento ({cond})", 1.0, 3.0,
                                                      base["deslizamiento"], 0.05),
                "volcamiento": cols[1].number_input(f"Volcamiento ({cond})", 1.0, 5.0,
                                                    base["volcamiento"], 0.1),
                "excentricidad": cols[2].number_input(f"e/B máximo ({cond})", 0.05, 0.5,
                                                      round(base["excentricidad"], 4), 0.01),
                "portante": cols[3].number_input(f"Capacidad portante ({cond})", 1.0, 5.0,
                                                 base["portante"], 0.1),
            }

try:
    r = verificar_muro(muro, relleno, fundacion, q, kh, kv, limites)
except ValueError as e:
    st.error(f"No se pudo verificar el muro: {e}")
    st.stop()
condiciones = [c for c in ("estático", "sismo") if r[c] is not None]


def dibujar(muro, relleno, fundacion, res):
    """Sección del muro con el relleno, el diagrama de empuje, las fuerzas y la
    presión de contacto."""
    H, B = muro.H, muro.B
    plano = plano_empuje(muro, relleno)
    ta = math.tan(math.radians(relleno.alpha))
    x_izq, x_der = -0.45 * H - 0.5, B + 0.8 * H
    y_fondo = -0.45 * H
    fig, ax = plt.subplots(figsize=(9, 6.5))
    # suelo de fundación, suelo frente al muro y relleno
    ax.add_patch(Polygon([(x_izq, y_fondo), (x_der, y_fondo), (x_der, 0), (x_izq, 0)],
                         color="#c2b280", alpha=0.6, lw=0))
    ax.add_patch(Polygon([(x_izq, 0), (muro.B * 0.5, 0), (muro.B * 0.5, fundacion.D), (x_izq, fundacion.D)],
                         color="#c2b280", alpha=0.6, lw=0))
    xt = muro.x_trasdos
    sup = [(x, H + (x - xt) * ta) for x in np.linspace(xt, x_der, 30)]
    ax.add_patch(Polygon([(xt, 0)] + sup + [(x_der, 0)], color="#d9c9a3", lw=0))
    ax.plot([p[0] for p in sup], [p[1] for p in sup], color="0.3", lw=1.2)
    ax.plot([x_izq, 0], [fundacion.D, fundacion.D], color="0.3", lw=1.2)
    ax.text(x_izq + 0.1, fundacion.D + 0.05 * H, "terreno", fontsize=8, color="0.3")
    # muro
    ax.add_patch(Polygon(muro.contorno(), facecolor="0.75", edgecolor="0.2", lw=1.5, hatch="//", zorder=3))
    # plano de empuje y diagrama de presiones (horizontal, a escala)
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
    ax.text(plano.x(Hp) + 0.05, Hp + 0.03 * H, f"{plano.teoria}\nKa = {K:.3f}", fontsize=8,
            color="tab:red", va="bottom")
    # fuerzas
    F_max = max(math.hypot(f["V"], f["H"]) for f in res.fuerzas)
    L_max = 0.35 * H
    for f in res.fuerzas:
        if f["y"] is None or (f["V"] == 0 and f["H"] == 0):
            continue
        mag = math.hypot(f["V"], f["H"])
        largo = max(L_max * mag / F_max, 0.08 * H)
        dx, dy = -f["H"] / mag * largo, -f["V"] / mag * largo
        x1, y1 = f["x"], f["y"]
        if f["tipo"] == "peso":
            ini, fin, color = (x1, y1 - dy), (x1, y1), "0.1"
            etiqueta = f"W = {f['V']:.0f}"
        else:
            ini, fin = (x1 - dx, y1 - dy), (x1, y1)
            color = "tab:orange" if f["tipo"] == "sismo" else "tab:red"
            etiqueta = f"{mag:.0f}"
        ax.add_patch(FancyArrowPatch(ini, fin, arrowstyle="-|>", mutation_scale=12, color=color,
                                     lw=1.4, zorder=6))
        ax.text(ini[0] + 0.03 * H, ini[1], etiqueta, fontsize=7, color=color, zorder=7)
    # presión de contacto bajo la base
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
    ax.text(0, -q1 * esc_q - 0.04 * H, f"{q1:.0f} kPa", fontsize=8, color="tab:blue", ha="center", va="top")
    ax.text(B, -q2 * esc_q - 0.04 * H, f"{q2:.0f} kPa", fontsize=8, color="tab:blue", ha="center", va="top")
    xr = B / 2 - e
    ax.plot([xr], [0], marker="^", color="tab:blue", ms=9, zorder=7)
    ax.text(xr, 0.03 * H, "R", color="tab:blue", fontsize=8, ha="center", zorder=7)
    # cotas
    ax.annotate("", (0, -0.36 * H), (B, -0.36 * H), arrowprops=dict(arrowstyle="<->", color="0.2"))
    ax.text(B / 2, -0.35 * H, f"B = {B:.2f} m", ha="center", va="bottom", fontsize=8)
    ax.set_xlim(x_izq, x_der)
    ax.set_ylim(y_fondo, max(Hp, H) + 0.25 * H)
    ax.set_aspect("equal")
    ax.set_xlabel("x [m] (origen en la punta de la puntera)")
    ax.set_ylabel("y [m]")
    fig.tight_layout()
    return fig


def tabla_chequeos(res):
    return [{
        "Verificación": c["verificacion"],
        "Valor": c["valor"],
        "Límite": f"{c['operador']} {c['limite']:.3f}",
        "Estado": "Cumple" if c["cumple"] else "No cumple",
        "Referencia NSR-10": c["referencia"],
    } for c in res.chequeos]


encabezado("Verificación", "muros")
pestanas = st.tabs(["Condición estática"] + (["Condición sísmica"] if r["sismo"] else []))
for pestana, cond in zip(pestanas, condiciones):
    res = r[cond]
    with pestana:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("FS volcamiento", f"{res.FS_volcamiento:.2f}",
                  f"mínimo {limites[cond]['volcamiento']:.2f}", delta_color="off", delta_arrow="off")
        m2.metric("FS deslizamiento", f"{res.FS_deslizamiento:.2f}",
                  f"mínimo {limites[cond]['deslizamiento']:.2f}", delta_color="off", delta_arrow="off")
        m3.metric("e/B", f"{abs(res.e) / muro.B:.3f}",
                  f"máximo {limites[cond]['excentricidad']:.3f}", delta_color="off", delta_arrow="off")
        m4.metric("FS capacidad portante", f"{res.FS_portante:.2f}",
                  f"mínimo {limites[cond]['portante']:.2f}", delta_color="off", delta_arrow="off")
        if res.cumple:
            st.success(f"El muro cumple todas las verificaciones de la condición {cond}.")
        else:
            st.error(f"El muro no cumple en la condición {cond}: "
                     + ", ".join(c["verificacion"][0].lower() + c["verificacion"][1:]
                               for c in res.chequeos if not c["cumple"]) + ".")
        mostrar_tabla(tabla_chequeos(res), {"Valor": 3})
        izq, der = st.columns([3, 2])
        with izq:
            fig = dibujar(muro, relleno, fundacion, res)
            st.pyplot(fig)
            plt.close(fig)
        with der:
            cap = res.capacidad
            st.markdown("**Resultantes por metro de muro**")
            st.markdown(
                f"- Fuerza vertical: ΣV = {res.V:.1f} kN\n"
                f"- Fuerza horizontal: ΣH = {res.Fh:.1f} kN\n"
                f"- Momento resistente: ΣMR = {res.MR:.1f} kN·m\n"
                f"- Momento de volcamiento: ΣMo = {res.Mo:.1f} kN·m\n"
                f"- Excentricidad: e = {abs(res.e):.3f} m hacia "
                f"{'la puntera' if res.e >= 0 else 'el talón'} (B/6 = {muro.B / 6:.3f} m)\n"
                f"- Presión de contacto: {res.q_puntera:.1f} kPa en la puntera y {res.q_talon:.1f} kPa "
                f"en el talón, con {res.contacto:.2f} m de {muro.B:.2f} m comprimidos\n"
                f"- Capacidad portante: qu = {cap['qu']:.0f} kPa con B' = {cap['B_ef']:.2f} m y la "
                f"carga inclinada {cap['psi']:.1f}°")
            st.caption("Las presiones de contacto y la capacidad portante incluyen la sobrecarga sobre "
                       "el talón; las sumas de fuerzas y momentos no (no se cuenta como estabilizante).")
            st.caption(f"Con el empuje pasivo frente a la puntera (Pp = {res.Pp:.1f} kN/m), el FS al "
                       f"deslizamiento sería {res.FS_deslizamiento_pasivo:.2f}; la NSR-10 (H.6.7 b) "
                       f"exige cumplir sin él.")
            for aviso in res.avisos:
                st.warning(aviso)
        st.markdown("**Fuerzas por metro de muro** (momentos respecto a la punta de la puntera)")
        mostrar_tabla([{
            "Fuerza": f["nombre"],
            "V [kN]": f["V"],
            "H [kN]": f["H"],
            "x [m]": f["x"],
            "y [m]": f["y"],
            "MR [kN·m]": f["M_estabilizante"],
            "Mo [kN·m]": f["M_volcante"],
            "Nota": "solo capacidad portante" if f["solo_portante"] else "",
        } for f in res.fuerzas], {"x [m]": 3, "y [m]": 3})

memorias = [r[c].resumen() for c in condiciones]
if tipo == "voladizo":
    encabezado("Diseño estructural", "muros_diseno")
    try:
        d = disenar_muro_voladizo(muro, relleno, fundacion, q, kh, kv, MaterialesMuro(fc=fc, fy=fy))
    except ValueError as e:
        st.error(f"No se pudo diseñar el refuerzo: {e}")
        d = None
    if d is not None:
        filas = []
        for nombre, p in (("Pantalla", d.pantalla), ("Puntera", d.puntera), ("Talón", d.talon)):
            if p is None:
                continue
            if "barra" not in p:
                filas.append({"Elemento": nombre, "Refuerzo": p["motivo"], "Estado": "No cumple"})
                continue
            filas.append({
                "Elemento": nombre,
                "Mu [kN·m/m]": p["Mu"],
                "Vu [kN/m]": p["Vu"],
                "phiVc [kN/m]": p["phiVc"],
                "d [cm]": p["d"] * 100,
                "As [mm²/m]": p["As"],
                "Refuerzo": f"{p['barra']} c/{p['s'] * 100:.1f} cm",
                "Combinación": p["combinacion"],
                "Estado": "Cumple" if p["cumple"] else "No cumple",
            })
        decimales = {"Mu [kN·m/m]": 1, "Vu [kN/m]": 1, "phiVc [kN/m]": 1, "d [cm]": 1, "As [mm²/m]": 0}
        mostrar_tabla(filas, decimales)
        h = d.horizontal
        st.write(f"**Refuerzo horizontal de la pantalla** (C.14.3.3, cuantía {h['rho']:.4f}): "
                 f"{h['barra']} c/{h['s'] * 100:.1f} cm {h['caras']}.  "
                 f"**Repartición en la base** (C.7.12.2.1): {d.reparticion_base['barra']} c/"
                 f"{d.reparticion_base['s'] * 100:.1f} cm.")
        for aviso in d.avisos:
            st.warning(aviso)
        st.caption("Refuerzo principal: pantalla en la cara del relleno, puntera en la cara inferior "
                   "y talón en la cara superior. Faltan longitudes de desarrollo, traslapos y despiece.")
        memorias.append(d.resumen())

encabezado("Memoria de cálculo", "muros")
st.code("\n\n".join(memorias), language=None)
