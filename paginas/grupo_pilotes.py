"""Módulo de grupos de pilotes: capacidad del grupo (NSR-10 H.4.4.1), reparto
de la carga con un dado rígido, asentamiento del grupo y diseño estructural del
dado y de los pilotes (NSR-10 C.15)."""

import math

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Circle, Rectangle

from ayuda_app import encabezado
from geotecnia_nsr10.pilotes import (CONDICIONES, CONSTRUCCION, DISIPACION, EFICIENCIAS, SECCIONES, TIPOS,
                                     GrupoPilotes, Pilote, asentamiento_grupo_cpt, asentamiento_grupo_meyerhof,
                                     asentamiento_grupo_vesic, asentamiento_pilote, capacidad_grupo,
                                     cargas_por_pilote, consolidacion_grupo, disenar_dado, disenar_pilote,
                                     repartir_carga)
from geotecnia_nsr10.suelo import PerfilSuelo
from geotecnia_nsr10.superficiales import Cargas, Columna, Materiales
from utilidades_app import (COLORES_ESTRATOS, COLUMNAS, entradas_asentamiento_pilote, entradas_factores_seguridad,
                            entradas_metodos_pilote, estratos_desde_tabla, mostrar_tabla)

encabezado("Grupos de pilotes", "grupos_pilotes", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno", 1.5, 17.0, None, 0.0, 28.0, None, None, None, None, None],
    ["Arcilla media", 7.5, 17.5, 18.0, 50.0, 0.0, None, None, None, None, None],
    ["Arena densa", 12.0, 19.0, 20.0, 0.0, 34.0, 50000.0, None, None, None, None],
    ["Arcilla firme", 6.0, 19.0, 19.0, 120.0, 0.0, None, 0.20, 0.04, 0.70, 2.0],
], columns=list(COLUMNAS))


def nombre_estrato(perfil, e):
    return e.nombre or f"Estrato {perfil.estratos.index(e) + 1}"


def si_no(valor: bool) -> str:
    return "sí" if valor else "no"


def dibujar_seccion(perfil: PerfilSuelo, grupo: GrupoPilotes, dado, columna: Columna, z_cab: float, z0: float):
    """Corte del grupo en la dirección x: estratos, pilotes, dado y reparto
    2:1 de la carga desde 2L/3 (consolidación)."""
    pil = grupo.pilote
    zf = perfil.profundidad_total
    B = dado.B if dado else grupo.ancho_x
    h = dado.h if dado else 0.0
    ancho = grupo.ancho_x
    W = max(B / 2 + 1.0, (ancho + max(zf - z0, 0.0)) / 2 + 0.5, 0.3 * zf)
    fig, ax = plt.subplots(figsize=(6.5, 7))
    z = 0.0
    for i, e in enumerate(perfil.estratos):
        ax.add_patch(Rectangle((-W, z), 2 * W, e.espesor, fc=COLORES_ESTRATOS[i % len(COLORES_ESTRATOS)],
                               ec="0.3", lw=0.6, zorder=0))
        datos = f"cu = {e.c:g} kPa" if e.phi == 0 else f"phi = {e.phi:g}°"
        ax.text(-W + 0.15, z + e.espesor / 2, f"{nombre_estrato(perfil, e)}\n{datos}", fontsize=7.5,
                va="center", zorder=5)
        z += e.espesor
    for x in sorted({x for x, _ in grupo.posiciones}):
        ax.add_patch(Rectangle((x - pil.D / 2, z_cab), pil.D, pil.L, fc="0.55", ec="0.2", zorder=3))
    z_sup = z_cab - h
    if dado:
        ax.add_patch(Rectangle((-B / 2, z_sup), B, h, fc="0.45", ec="0.2", zorder=4))
    tope = min(z_sup, 0.0) - 0.6
    ax.add_patch(Rectangle((-columna.c1 / 2, tope), columna.c1, z_sup - tope, fc="0.3", ec="0.2", zorder=4))
    if z0 < zf:
        ax.plot([-ancho / 2, ancho / 2], [z0, z0], color="tab:red", lw=2, zorder=6)
        for signo in (-1, 1):
            ax.plot([signo * ancho / 2, signo * (ancho + zf - z0) / 2], [z0, zf], color="tab:red", ls="--",
                    lw=1.2, zorder=6)
        ax.text(ancho / 2 + 0.15, z0 - 0.15, "carga a 2L/3", color="tab:red", fontsize=8, va="bottom", zorder=6)
    nf = perfil.nivel_freatico
    if nf is not None and nf <= zf:
        ax.axhline(nf, color="tab:blue", ls="--", lw=1, zorder=2)
        ax.text(W - 0.15, nf - 0.1, "▽ NF", color="tab:blue", fontsize=8, ha="right", va="bottom", zorder=6)
    ax.axhline(0, color="0.2", lw=1)
    ax.set_xlim(-W, W)
    ax.set_ylim(zf, tope - 0.5)
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("Profundidad z [m]")
    ax.set_title("Corte del grupo en x")
    fig.tight_layout()
    return fig


def dibujar_planta(grupo: GrupoPilotes, dado, columna: Columna, filas: list[dict]):
    """Planta del dado con los pilotes numerados y su carga de servicio."""
    pil = grupo.pilote
    fig, ax = plt.subplots(figsize=(6, 6.4))
    if dado:
        B, L = dado.B, dado.L
        ax.add_patch(Rectangle((-B / 2, -L / 2), B, L, fill=False, lw=2, label="Dado"))
    else:
        B, L = grupo.ancho_x, grupo.ancho_y
    ax.add_patch(Rectangle((-grupo.ancho_x / 2, -grupo.ancho_y / 2), grupo.ancho_x, grupo.ancho_y, fill=False,
                           ls=":", lw=1.5, ec="tab:green", label="Bloque que envuelve los pilotes"))
    for f in filas:
        x, y = f["x"], f["y"]
        if pil.seccion == "circular":
            ax.add_patch(Circle((x, y), pil.D / 2, fc="0.75", ec="0.2", zorder=3))
        else:
            ax.add_patch(Rectangle((x - pil.D / 2, y - pil.D / 2), pil.D, pil.D, fc="0.75", ec="0.2", zorder=3))
        ax.text(x, y, str(f["pilote"]), ha="center", va="center", fontsize=8, zorder=6)
        ax.text(x, y - pil.D / 2 - 0.04, f"{f['servicio']:.0f} kN", ha="center", va="top", fontsize=7,
                color="tab:blue" if f["servicio"] >= 0 else "tab:red", zorder=6)
    c1, c2 = columna.c1, columna.c2
    # semitransparente: deja ver el pilote que quede debajo de la columna
    ax.add_patch(Rectangle((-c1 / 2, -c2 / 2), c1, c2, fc="0.3", ec="0.2", alpha=0.55, zorder=5,
                           label="Columna"))
    if dado and dado.punzonamiento_columna["aplica"]:
        d = dado.d
        ax.add_patch(Rectangle((-(c1 + d) / 2, -(c2 + d) / 2), c1 + d, c2 + d, fill=False, ls="--",
                               ec="tab:red", zorder=5, label="Perímetro crítico de la columna"))
    ax.set_xlim(-B / 2 - 0.3, B / 2 + 0.3)
    ax.set_ylim(-L / 2 - 0.3, L / 2 + 0.3)
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title("Planta: carga de servicio de cada pilote")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8, frameon=False)
    fig.tight_layout()
    return fig


with st.sidebar:
    st.header("Condición de carga")
    condicion = st.radio("Condición", list(CONDICIONES), format_func=CONDICIONES.get,
                         label_visibility="collapsed",
                         help="Fija los factores de seguridad mínimos de la NSR-10: Tabla H.4.7-1 para la "
                              "punta y Tabla H.2.4-1 para la fricción (H.4.7.2).")
    st.caption("Normativa: NSR-10, H.4.4.1, H.4.7, H.4.9 y C.15. Teoría: Das, capítulo de pilotes.")

tabs = st.tabs(["Perfil", "Pilotes y grupo", "Cargas y columna", "Métodos", "Dado y pilote", "Asentamiento",
                "Factores de seguridad"])

with tabs[0]:
    encabezado("Perfil de suelo", "perfil", nivel="markdown")
    nf = None
    c1, _ = st.columns([1, 2])
    if c1.checkbox("Hay nivel freático", value=True, help="Si no se marca, se supone profundo."):
        nf = c1.number_input("Profundidad del nivel freático [m]", 0.0, value=2.0, step=0.1,
                             help="Medida desde la superficie del perfil. Bajo el nivel freático se usa "
                                  "gamma_sat y los esfuerzos efectivos descuentan la presión de poros.")
    st.caption("Estratos de arriba hacia abajo; el perfil debe llegar al menos hasta la punta de los pilotes y, "
               "para la consolidación, por debajo de 2L/3. En arcillas saturadas (análisis no drenado) ponga "
               "phi = 0 y c = cu. E lo usan el método de Vesić y el asentamiento elástico; Cc, Cr, e0 y OCR la "
               "consolidación del grupo (OCR también el método beta).")
    tabla = st.data_editor(
        ESTRATOS_INICIALES, num_rows="dynamic", hide_index=True, width="stretch", key="estratos_grupo",
        column_config={
            "Espesor [m]": st.column_config.NumberColumn(min_value=0.05, step=0.1, format="%.2f"),
            "gamma [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
            "gamma_sat [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
            "c [kPa]": st.column_config.NumberColumn(min_value=0.0, step=5.0,
                                                     help="cu en arcillas con phi = 0; c' en suelos drenados"),
            "phi [°]": st.column_config.NumberColumn(min_value=0.0, max_value=45.0, step=1.0),
            "E [kPa]": st.column_config.NumberColumn(min_value=100.0, step=1000.0, format="%.0f"),
            "Cc": st.column_config.NumberColumn(min_value=0.0, max_value=3.0, step=0.01),
            "Cr": st.column_config.NumberColumn(min_value=0.0, max_value=1.0, step=0.01),
            "e0": st.column_config.NumberColumn(min_value=0.1, max_value=5.0, step=0.05),
            "OCR": st.column_config.NumberColumn(min_value=1.0, step=0.1),
        },
    )
    try:
        perfil = PerfilSuelo(estratos_desde_tabla(tabla), nivel_freatico=nf)
    except ValueError as e:
        st.error(f"Perfil de suelo: {e}")
        st.stop()

with tabs[1]:
    encabezado("Pilote", "pilotes", nivel="markdown")
    c1, c2, c3 = st.columns(3)
    seccion = c1.selectbox("Sección", list(SECCIONES), format_func=SECCIONES.get,
                           help="Circular: pilotes vaciados en sitio. Cuadrada: pilotes prefabricados.")
    D = c2.number_input("D: diámetro o lado [m]", 0.20, 2.0, 0.50, 0.05,
                        help="Diámetro de la sección circular o lado de la cuadrada.")
    L = c3.number_input("L: longitud bajo el dado [m]", 2.0, 60.0, 16.0, 0.5,
                        help="De la cara inferior del dado a la punta.")
    tipo = c1.selectbox("Tipo de pilote", list(TIPOS), format_func=TIPOS.get,
                        help="Define el K por defecto de la fricción en suelos con fricción: K0 en "
                             "preexcavados, 1.2 K0 en hincados de bajo desplazamiento y 1.4 K0 en los de "
                             "alto desplazamiento.")
    z_cab = c2.number_input("Profundidad de la cara inferior del dado [m]", 0.0, 10.0, 1.5, 0.1,
                            help="Allí arrancan los pilotes y su fricción. El dado ocupa la altura h por "
                                 "encima; el relleno que quede sobre él también carga los pilotes.")
    fc_p = c3.number_input("f'c del pilote [MPa]", 14.0, 60.0, 21.0, 1.0,
                           help="Da el módulo Ep = 4700 raíz(f'c) (C.8.5.1) y se usa en el diseño estructural "
                                "del pilote (C.15.11).")
    st.caption("Pilotes de concreto. Para perfiles de acero use la página de pilotes individuales.")
    try:
        pilote = Pilote(D, L, seccion, tipo, z_cab, "concreto", fc_p)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    encabezado("Grupo", "grupos_pilotes", nivel="markdown")
    g1, g2, g3 = st.columns(3)
    n1 = g1.number_input("Pilotes en x (n1)", 1, 10, 3, 1,
                         help="Número de pilotes en la dirección x (la de c1 y de Mx).")
    n2 = g2.number_input("Pilotes en y (n2)", 1, 10, 3, 1, help="Número de pilotes en la dirección y.")
    s = g3.number_input("Separación entre centros s [m]", 0.25, 10.0, 1.50, 0.05,
                        help="La misma en las dos direcciones. Das: en la práctica, mínimo 2.5 D y de "
                             "ordinario de 3 a 3.5 D.")
    try:
        grupo = GrupoPilotes(pilote, int(n1), int(n2), s)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    st.caption(grupo.resumen())

with tabs[2]:
    encabezado("Cargas de la columna", "dado_pilotes", nivel="markdown")
    c1, c2, c3 = st.columns(3)
    PD = c1.number_input("Carga muerta PD [kN]", 0.0, value=2400.0, step=50.0,
                         help="De servicio, sin mayorar. El peso del dado y del relleno sobre él se suman "
                              "aparte.")
    PL = c2.number_input("Carga viva PL [kN]", 0.0, value=900.0, step=50.0, help="De servicio, sin mayorar.")
    E_sis = c3.number_input("Fuerza sísmica axial E del pilote más cargado [kN]", 0.0, value=0.0, step=10.0,
                            help="Del análisis sísmico de la estructura: la parte del vuelco que le llega al "
                                 "pilote. Se revisa en compresión (C.15-4 y C.15-5) y en tracción (C.15-6). "
                                 "0 si no hay sismo.")
    with st.expander("Momentos en la base de la columna (opcional)"):
        m1, m2, m3, m4 = st.columns(4)
        MxD = m1.number_input("MxD [kN·m]", value=0.0, step=10.0,
                              help="Momento de carga muerta que produce excentricidad en x: ex = Mx / P.")
        MxL = m2.number_input("MxL [kN·m]", value=0.0, step=10.0, help="Momento de carga viva en la dirección x.")
        MyD = m3.number_input("MyD [kN·m]", value=0.0, step=10.0,
                              help="Momento de carga muerta que produce excentricidad en y: ey = My / P.")
        MyL = m4.number_input("MyL [kN·m]", value=0.0, step=10.0, help="Momento de carga viva en la dirección y.")
    encabezado("Columna", "dado_pilotes", nivel="markdown")
    k1, k2, _ = st.columns(3)
    c1_col = k1.number_input("c1 (dirección x) [m]", 0.15, 3.0, 0.50, 0.05,
                             help="Lado de la columna en la dirección x.")
    c2_col = k2.number_input("c2 (dirección y) [m]", 0.15, 3.0, 0.50, 0.05,
                             help="Lado de la columna en la dirección y.")

with tabs[3]:
    encabezado("Métodos de capacidad axial", "pilotes", nivel="markdown")
    metodos = entradas_metodos_pilote()
    encabezado("Eficiencia del grupo", "grupos_pilotes", nivel="markdown")
    e1, e2 = st.columns(2)
    metodo_ef = e1.selectbox("Método de eficiencia", list(EFICIENCIAS), format_func=EFICIENCIAS.get,
                             help="Reduce la suma de los pilotes en el tercer criterio de H.4.4.1 b). Son "
                                  "fórmulas para pilotes de fricción; sin reducción solo se justifica en "
                                  "pilotes de punta o en arenas sueltas a medias.")
    nc_propio = e2.checkbox("Nc* propio para la base del bloque en arcilla",
                            help="Por defecto, Nc* sale de la Figura 11.41 de Das (de 5.2 a 9) según la "
                                 "profundidad de la base y la forma del bloque.")
    Nc = e2.number_input("Nc*", 5.0, 9.5, 9.0, 0.05, disabled=not nc_propio)

with tabs[4]:
    encabezado("Dado", "dado_pilotes", nivel="markdown")
    d1, d2, d3 = st.columns(3)
    fc_d = d1.number_input("f'c del dado [MPa]", 17.5, 50.0, 28.0, 3.5,
                           help="Resistencia especificada a la compresión del concreto del dado.")
    fy = d2.number_input("fy [MPa]", 280.0, 520.0, 420.0, 10.0,
                         help="Resistencia a la fluencia del refuerzo del dado y de los pilotes.")
    borde_min = math.ceil((D / 2 + 0.075) * 100 - 1e-6) / 100
    borde = d3.number_input("Borde: del centro de los pilotes exteriores al borde [m]", borde_min, 3.0,
                            max(D, borde_min), 0.05,
                            help="Debe dejar al menos 7.5 cm de concreto por fuera del pilote (C.7.7.1). Lo "
                                 "usual es D o un poco más.")
    recub = d1.number_input("Del fondo del dado al refuerzo inferior [m]", 0.10, 0.40, 0.15, 0.01,
                            help="Incluye el empotramiento de los pilotes: el refuerzo inferior del dado pasa "
                                 "por encima de sus cabezas.")
    emp = d2.number_input("Empotramiento de los pilotes en el dado [m]", 0.0, 0.30, 0.10, 0.01,
                          help="Cuánto entra la cabeza del pilote en el dado. Debe ser menor que la distancia "
                               "al refuerzo inferior.")
    encabezado("Pilote: datos del diseño estructural", "dado_pilotes", nivel="markdown")
    p1, p2 = st.columns(2)
    disipacion = p1.radio("Capacidad de disipación de energía de la estructura", list(DISIPACION), index=1,
                          format_func=DISIPACION.get, horizontal=True,
                          help="Fija la cuantía, la longitud del refuerzo y los estribos de la Tabla "
                               "C.15.11-1.")
    construccion = p2.radio("Construcción del pilote", list(CONSTRUCCION), index=0 if tipo == "preexcavado" else 1,
                            format_func=CONSTRUCCION.get,
                            help="Vaciado en sitio: Tabla C.15.11-1. Prefabricado de concreto reforzado: "
                                 "C.15.11.5.4 (cuantía de 0.01 en toda la longitud).")

with tabs[5]:
    encabezado("Asentamiento elástico", "grupos_pilotes", nivel="markdown")
    Es, mu_s, xi = entradas_asentamiento_pilote(perfil, pilote)
    a1, a2 = st.columns(2)
    N60 = a1.number_input("N60 promedio bajo la punta (Meyerhof)", 0.0, 100.0, 0.0, 1.0,
                          help="En arenas: promedio en una profundidad Bg bajo la punta. 0: no se calcula.")
    qc = a2.number_input("qc promedio bajo la punta (CPT) [MPa]", 0.0, 80.0, 0.0, 0.5,
                         help="En arenas: promedio en la zona de influencia. 0: no se calcula.")
    encabezado("Consolidación", "grupos_pilotes", nivel="markdown")
    b1, b2 = st.columns(2)
    subcapas = b1.checkbox("Dividir los estratos compresibles en subcapas", value=True,
                           help="Das evalúa cada estrato en su punto medio. Con subcapas el incremento de "
                                "esfuerzo se integra mejor; en estratos gruesos cerca de la carga el "
                                "asentamiento sale mayor.")
    esp = b2.number_input("Espesor de las subcapas [m]", 0.1, 5.0, 0.5, 0.1, disabled=not subcapas)
    s_max = st.number_input("Asentamiento total admisible [mm] (0 = no verificar)", 0.0, 500.0, 50.0, 5.0,
                            help="La NSR-10 (H.4.9.2) limita el asentamiento total calculado a 20 años a 300 mm "
                                 "en construcciones aisladas y a 150 mm entre medianeros; los diferenciales de "
                                 "la Tabla H.4.9-1 suelen exigir valores menores.")

with tabs[6]:
    encabezado("Factores de seguridad", "pilotes", nivel="markdown")
    FS_p, FS_s = entradas_factores_seguridad(condicion)

# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
opciones = dict(metodos["opciones"], condicion=condicion, FS_punta=FS_p, FS_fuste=FS_s)
try:
    rg = capacidad_grupo(perfil, grupo, metodo_ef, Nc=Nc if nc_propio else None,
                         metodo_punta=metodos["metodo_punta"], **opciones)
except ValueError as e:
    st.error(str(e))
    st.stop()
r = rg.individual

cargas = Cargas(PD, PL, MxD, MxL, MyD, MyL)
columna = Columna(c1_col, c2_col)
materiales = Materiales(fc=fc_d, fy=fy)
try:
    cargas_por_pilote(grupo, cargas)  # revisa los momentos con una sola fila de pilotes
except ValueError as e:
    st.error(str(e))
    st.stop()


def peso_sobre_pilotes(dado) -> tuple[float, float]:
    """Peso propio del dado y peso del relleno que queda sobre él [kN]."""
    z_sup = z_cab - dado.h
    relleno = dado.B * dado.L * perfil.esfuerzo_total(z_sup) if z_sup > 0 else 0.0
    return dado.peso, relleno


# El anclaje del refuerzo del pilote puede subir la altura del dado, y la
# altura cambia las cargas de los pilotes: se repite hasta que la barra del
# pilote no cambie.
dado = est = None
error_dado = error_pilote = None
W_dado = W_relleno = 0.0
barra = None
for _ in range(3):
    try:
        dado = disenar_dado(grupo, columna, cargas, materiales, borde=borde, recubrimiento=recub,
                            empotramiento=emp, barra_pilote=barra)
        W_dado, W_relleno = peso_sobre_pilotes(dado)
    except ValueError as e:
        dado, error_dado = None, str(e)
    filas = cargas_por_pilote(grupo, cargas, peso_dado=W_dado + W_relleno)
    try:
        est = disenar_pilote(pilote, filas, E=E_sis, fy=fy, disipacion=disipacion, construccion=construccion)
    except ValueError as e:
        est, error_pilote = None, str(e)
    if dado is None or est is None or est.refuerzo["barra"] == barra:
        break
    barra = est.refuerzo["barra"]

servicio = [f["servicio"] for f in filas]
Q_max, Q_min = max(servicio), min(servicio)
Q_total = PD + PL + W_dado + W_relleno
cumple_capacidad = Q_max <= rg.Q_adm_pilote and Q_min >= 0

# ---------------------------------------------------------------------------
# Capacidad del grupo
# ---------------------------------------------------------------------------
st.divider()
encabezado("Capacidad del grupo", "grupos_pilotes")
m = st.columns(5)
m[0].metric("Pilote individual, Q adm", f"{r.Q_adm:,.0f} kN",
            help=f"Qp/{r.FS_punta:g} + Qs/{r.FS_fuste:g}, con Qp = {r.Qp:,.0f} kN y Qs = {r.Qs:,.0f} kN")
m[1].metric("Eficiencia", f"{rg.eta:.3f}", help=EFICIENCIAS[metodo_ef])
m[2].metric("Q adm del grupo", f"{rg.Q_adm_neta:,.0f} kN",
            help=f"Gobierna: {rg.gobierna['criterio']}" + (". Descontada la carga de arrastre n Qn."
                                                            if rg.Qn > 0 else "."))
m[3].metric("Q adm por pilote", f"{rg.Q_adm_pilote:,.0f} kN")
m[4].metric("Carga máxima de un pilote", f"{Q_max:,.0f} kN",
            help="D + L con el peso del dado y del relleno, repartida con el dado rígido (H.4.4.1).")
if Q_max <= rg.Q_adm_pilote:
    st.success(f"Carga máxima {Q_max:,.0f} kN <= {rg.Q_adm_pilote:,.0f} kN admisibles por pilote: el grupo "
               f"cumple ({Q_max / rg.Q_adm_pilote:.0%} de la capacidad admisible).")
else:
    st.error(f"Carga máxima {Q_max:,.0f} kN > {rg.Q_adm_pilote:,.0f} kN admisibles por pilote: el grupo no "
             "cumple. Aumente el número de pilotes, su longitud o su diámetro.")
if Q_min < 0:
    st.error(f"Hay pilotes en tracción con las cargas de servicio (mínima {Q_min:,.0f} kN): no cuentan como "
             "apoyo a menos que se diseñen para ello (H.4.4.1). Aumente la separación o el número de pilotes.")
if rg.Qn > 0:
    st.info(f"Fricción negativa: carga de arrastre del grupo n Qn = {rg.Qn:,.0f} kN, ya descontada de la "
            "capacidad admisible (conservador: el peso del suelo encerrado por el grupo la limita).")
for aviso in rg.avisos + [a for a in r.avisos if not a.startswith("Fricción negativa")]:
    st.warning(aviso)

gobierna = rg.gobierna["clave"]
mostrar_tabla([{"Criterio (NSR-10 H.4.4.1 b)": c["criterio"], "Qu [kN]": c["Qu"], "Q adm [kN]": c["Q_adm"],
                "Gobierna": "sí" if c["clave"] == gobierna else ""} for c in rg.criterios],
              {"Qu [kN]": 0, "Q adm [kN]": 0})
st.markdown("**Eficiencias (Das, Tabla 11.17 y Ec. 11.118)**")
mostrar_tabla([{"Método": EFICIENCIAS[k], "eta": v,
                "Nota": "en uso" if k == metodo_ef else ("no aplica" if v is None else "")}
               for k, v in rg.eficiencias.items()], {"eta": 3})
with st.expander("Detalle del bloque de suelo"):
    b = rg.bloque
    st.caption(f"Bloque de {b['Lg']:.2f} x {b['Bg']:.2f} m, perímetro {b['perimetro']:.2f} m. Base en "
               f"{b['estrato_base']}: {b['metodo_base']}, q = {b['q_base']:,.0f} kPa, {b['Q_base']:,.0f} kN; "
               f"fuste {b['Q_fuste']:,.0f} kN.")
    mostrar_tabla([{"z sup [m]": t["z_sup"], "z inf [m]": t["z_inf"], "Estrato": t["estrato"],
                    "Resistencia": t["metodo"], "f sup [kPa]": t["f_sup"], "f inf [kPa]": t["f_inf"],
                    "Q [kN]": t["Q"]} for t in b["tramos"]],
                  {"f sup [kPa]": 1, "f inf [kPa]": 1, "Q [kN]": 0})

z0 = z_cab + 2 * L / 3
izq, der = st.columns(2)
with izq:
    st.pyplot(dibujar_seccion(perfil, grupo, dado, columna, z_cab, z0))
with der:
    st.pyplot(dibujar_planta(grupo, dado, columna, filas))
plt.close("all")

# ---------------------------------------------------------------------------
# Cargas en los pilotes
# ---------------------------------------------------------------------------
encabezado("Cargas en los pilotes", "grupos_pilotes")
st.caption(f"Dado rígido: P_i = P/n + Mx x_i / suma(x²) + My y_i / suma(y²) (H.4.4.1). La carga muerta incluye "
           f"el peso del dado ({W_dado:,.0f} kN) y del relleno sobre él ({W_relleno:,.0f} kN). Las reacciones "
           "mayoradas son las del diseño del dado y, como es usual, solo llevan las cargas de la columna.")
tabla_cargas = []
for k, f in enumerate(filas):
    fila = {"Pilote": f["pilote"], "x [m]": f["x"], "y [m]": f["y"], "D [kN]": f["D"], "L [kN]": f["L"],
            "D + L [kN]": f["servicio"]}
    if dado:
        for nombre, R in dado.reacciones.items():
            fila[f"{nombre} [kN]"] = R[k]
    tabla_cargas.append(fila)
mostrar_tabla(tabla_cargas, {"D [kN]": 1, "L [kN]": 1, "D + L [kN]": 1, "1.4D [kN]": 1, "1.2D+1.6L [kN]": 1})

# ---------------------------------------------------------------------------
# Asentamiento del grupo
# ---------------------------------------------------------------------------
encabezado("Asentamiento del grupo", "grupos_pilotes")
Q_pilote = Q_total / grupo.n + r.Qn
Qwp, Qws = repartir_carga(Q_pilote, r.Qp, r.Qs) if r.Qs > 0 else (Q_pilote, 0.0)
a = asentamiento_pilote(pilote, Qwp, Qws, Es=Es, mu_s=mu_s, xi=xi)
elasticos = {"Vesić: raíz(Bg/D) se": asentamiento_grupo_vesic(a.se, grupo.Bg, D)}
meyerhof = asentamiento_grupo_meyerhof(Q_total, grupo.Lg, grupo.Bg, L, N60) if N60 > 0 else None
cpt = asentamiento_grupo_cpt(Q_total, grupo.Lg, grupo.Bg, L, qc * 1000) if qc > 0 else None
if meyerhof:
    elasticos["Meyerhof, con el SPT"] = meyerhof["sg"]
if cpt:
    elasticos["Con el CPT"] = cpt["sg"]
s_elastico = max(elasticos.values())

area_dado = dado.B * dado.L if dado else grupo.ancho_x * grupo.ancho_y
Q_neto = max(Q_total - perfil.esfuerzo_efectivo(z_cab) * area_dado, 0.0)
cons, aviso_cons = None, None
if any(e.Cc is not None for e in perfil.estratos):
    try:
        cons = consolidacion_grupo(perfil, Q_neto, grupo.Lg, grupo.Bg, z_cab, L,
                                   espesor_subcapa=esp if subcapas else None)
    except ValueError as e:
        aviso_cons = str(e)
Sc = cons["Sc"] if cons else 0.0
s_total = s_elastico + Sc
cumple_asentamiento = None if s_max == 0 else s_total * 1000 <= s_max

m = st.columns(4)
m[0].metric("Pilote individual se", f"{a.se * 1000:.1f} mm",
            help=f"Vesić con {Q_pilote:,.0f} kN por pilote: la carga media"
                 + (" más la carga de arrastre." if r.Qn > 0 else "."))
m[1].metric("Elástico del grupo", f"{s_elastico * 1000:.1f} mm", help="El mayor de los métodos calculados.")
m[2].metric("Consolidación", f"{Sc * 1000:.1f} mm" if cons else "—")
estado = "" if cumple_asentamiento is None else (" (cumple)" if cumple_asentamiento else " (no cumple)")
m[3].metric("Total" + estado, f"{s_total * 1000:.1f} mm", help="Elástico más consolidación (NSR-10 H.4.8.4).")
if cumple_asentamiento is False:
    st.error(f"El asentamiento total ({s_total * 1000:.1f} mm) pasa del admisible ({s_max:g} mm).")
filas_s = [{"Asentamiento": k, "s [mm]": v * 1000} for k, v in elasticos.items()]
if cons:
    filas_s.append({"Asentamiento": "Consolidación: carga neta a 2L/3, reparto 2:1", "s [mm]": Sc * 1000})
mostrar_tabla(filas_s, {"s [mm]": 1})
notas = [f"Carga de servicio del grupo Qg = {Q_total:,.0f} kN."]
if meyerhof or cpt:
    q_g = (meyerhof or cpt)["q"]
    I_g = (meyerhof or cpt)["I"]
    notas.append(f"Meyerhof y CPT: q = Qg/(Lg Bg) = {q_g:,.0f} kPa e I = {I_g:.2f}.")
if cons:
    notas.append(f"Consolidación con la carga neta {Q_neto:,.0f} kN (Qg menos el peso efectivo del suelo "
                 f"excavado para el dado), aplicada a z = {cons['z_inicio']:.2f} m.")
st.caption(" ".join(notas))
if aviso_cons:
    st.warning(aviso_cons)
elif cons and not cons["filas"]:
    st.caption("Ningún estrato con Cc queda por debajo de 2L/3: no hay asentamiento por consolidación.")
elif not cons:
    st.caption("No hay estratos con Cc en el perfil: no se calcula la consolidación.")
if cons and cons["filas"]:
    with st.expander("Consolidación por capas"):
        mostrar_tabla([{"z [m]": f["z"], "H [m]": f["H"], "Estrato": f["estrato"], "sigma'0 [kPa]": f["sigma0"],
                        "Delta sigma [kPa]": f["dsigma"], "sigma'p [kPa]": f["sigma_p"], "S [mm]": f["S"] * 1000}
                       for f in cons["filas"]],
                      {"sigma'0 [kPa]": 1, "Delta sigma [kPa]": 1, "sigma'p [kPa]": 1, "S [mm]": 2})

# ---------------------------------------------------------------------------
# Dado
# ---------------------------------------------------------------------------
encabezado("Diseño del dado", "dado_pilotes")
if dado is None:
    st.error(f"Dado: {error_dado}")
else:
    m = st.columns(5)
    m[0].metric("B (x)", f"{dado.B:.2f} m")
    m[1].metric("L (y)", f"{dado.L:.2f} m")
    m[2].metric("h", f"{dado.h:.2f} m", help=f"d = {dado.d:.3f} m")
    m[3].metric("Peso propio", f"{dado.peso:,.0f} kN")
    m[4].metric("Estado", "Cumple" if dado.cumple else "No cumple")

    def fila_cortante(nombre, c):
        return {"Chequeo": nombre, "Vu [kN]": c["Vu"], "phiVc [kN]": c["phiVc"], "Vu/phiVc": c["relacion"],
                "Combinación": c["combinacion"], "Cumple": si_no(c["cumple"])}

    pc, pp = dado.punzonamiento_columna, dado.punzonamiento_pilote
    filas_v = []
    if pc["aplica"]:
        filas_v.append(fila_cortante(f"Punzonamiento de la columna (b0 = {pc['b0']:.2f} m)", pc))
    if pp is not None:
        filas_v.append(fila_cortante(f"Punzonamiento del pilote {pp['pilote']}, {pp['posicion']} "
                                     f"(b0 = {pp['b0']:.2f} m)", pp))
    filas_v.append(fila_cortante("Cortante en una dirección, sección paralela a y", dado.cortante_x))
    filas_v.append(fila_cortante("Cortante en una dirección, sección paralela a x", dado.cortante_y))
    mostrar_tabla(filas_v, {"Vu [kN]": 1, "phiVc [kN]": 1, "Vu/phiVc": 2})
    if not pc["aplica"]:
        st.caption("El perímetro crítico de la columna sale del dado: no hay punzonamiento de la columna.")
    st.caption("Cada pilote cuenta según la posición de su centro respecto a la sección crítica: completo si "
               "está a dp/2 o más por fuera, nada si está a dp/2 o más por dentro y lineal en medio (C.15.5.4).")

    filas_f = []
    for nombre, f, rf in (("Barras paralelas a x", dado.flexion_x, dado.refuerzo_x),
                          ("Barras paralelas a y", dado.flexion_y, dado.refuerzo_y)):
        filas_f.append({"Refuerzo inferior": nombre, "Mu [kN·m]": f["Mu"], "As de diseño [mm²]": f["As"],
                        "Barras": f"{rf['n']} barras {rf['barra']} cada {rf['s'] * 100:.0f} cm",
                        "As colocado [mm²]": rf["As_prov"]})
    mostrar_tabla(filas_f, {"Mu [kN·m]": 1, "As de diseño [mm²]": 0, "As colocado [mm²]": 0})
    if dado.banda:
        bd = dado.banda
        st.caption(f"Dado rectangular: {bd['fraccion']:.0%} de las barras de la luz corta en la franja central de "
                   f"{bd['ancho_banda']:.2f} m (C.15.4.4.2).")
    if dado.anclaje_pilote:
        an = dado.anclaje_pilote
        st.caption(f"Anclaje del refuerzo del pilote ({an['barra']}) en el dado (C.15.11.2): disponible "
                   f"{an['disponible']:.2f} m, ld = {an['ld']:.2f} m, ldh = {an['ldh']:.2f} m: {an['tipo']}.")
    st.markdown("**Despiece y cantidades**")
    mostrar_tabla([{"Marca": f["marca"], "Cantidad": f["cantidad"], "Barra": f["barra"],
                    "Longitud [m]": f["longitud"], "Forma": f["forma"], "Peso [kg]": f["peso"]}
                   for f in dado.despiece], {"Longitud [m]": 2, "Peso [kg]": 1})
    k = st.columns(3)
    k[0].metric("Acero [kg]", f"{dado.cantidades['acero_kg']:.1f}")
    k[1].metric("Concreto [m³]", f"{dado.cantidades['concreto_m3']:.2f}")
    k[2].metric("Cuantía [kg/m³]", f"{dado.cantidades['cuantia_kg_m3']:.1f}")
    for aviso in dado.avisos:
        if aviso.startswith(("Pendiente", "Hay pilotes a menos")):
            st.info(aviso)
        else:
            st.warning(aviso)

# ---------------------------------------------------------------------------
# Pilote
# ---------------------------------------------------------------------------
encabezado("Diseño estructural del pilote", "dado_pilotes")
if est is None:
    st.error(f"Pilote: {error_pilote}")
else:
    rf, e = est.refuerzo, est.estribos
    m = st.columns(4)
    m[0].metric("Refuerzo longitudinal", f"{rf['n']} barras {rf['barra']}",
                help=f"As = {rf['As_prov']:.0f} mm², cuantía {rf['rho']:.4f} (mínima {est.rho_min:.4f})")
    m[1].metric("Longitud armada", f"{est.longitud_refuerzo:.2f} m", help="Desde la cabeza del pilote.")
    m[2].metric("Estribos en la cabeza", f"{e['barra']} c/ {e['s_cabeza'] * 1000:.0f} mm",
                help=f"En los {e['zona_cabeza']:.2f} m superiores; cada {e['s_resto'] * 1000:.0f} mm (16 db) en "
                     "el resto de la zona armada.")
    m[3].metric("Estado", "Cumple" if est.cumple else "No cumple")
    mostrar_tabla([{"Norma": c["norma"], "Chequeo": c["descripcion"], "Valor": c["valor"], "Límite": c["limite"],
                    "Unidad": c["unidad"], "Cumple": si_no(c["cumple"])} for c in est.chequeos],
                  {"Valor": 1, "Límite": 1})
    st.caption(f"Con las cargas del pilote más exigido de la tabla de cargas. Referencia: phi Pn,max = "
               f"{est.phiPn_max:,.0f} kN como columna corta con estribos (C.10.3.6.2).")
    for aviso in est.avisos:
        if aviso.startswith("Hay levantamiento"):
            st.warning(aviso)
        else:
            st.info(aviso)

# ---------------------------------------------------------------------------
# Memoria
# ---------------------------------------------------------------------------
lineas_cargas = ["CARGAS EN LOS PILOTES (dado rígido, NSR-10 H.4.4.1)",
                 f"Columna: PD = {PD:.1f} kN, PL = {PL:.1f} kN, MxD = {MxD:.1f}, MxL = {MxL:.1f}, "
                 f"MyD = {MyD:.1f}, MyL = {MyL:.1f} kN·m",
                 f"Peso del dado {W_dado:.1f} kN y del relleno sobre él {W_relleno:.1f} kN (en la carga muerta)",
                 f"{'Pilote':>6} {'x [m]':>7} {'y [m]':>7} {'D [kN]':>9} {'L [kN]':>9} {'D+L [kN]':>9}"]
lineas_cargas += [f"{f['pilote']:>6} {f['x']:7.2f} {f['y']:7.2f} {f['D']:9.1f} {f['L']:9.1f} {f['servicio']:9.1f}"
                  for f in filas]
lineas_cargas.append(f"Carga máxima {Q_max:.1f} kN, mínima {Q_min:.1f} kN; admisible por pilote "
                     f"{rg.Q_adm_pilote:.1f} kN -> {'cumple' if cumple_capacidad else 'NO CUMPLE'}")

lineas_s = ["ASENTAMIENTO DEL GRUPO", f"Carga de servicio del grupo Qg = {Q_total:.1f} kN; "
            f"pilote individual con {Q_pilote:.1f} kN", a.resumen(),
            f"Vesić (grupo): sg = raíz(Bg/D) se = raíz({grupo.Bg:.3f}/{D:.3f}) x {a.se * 1000:.2f} = "
            f"{elasticos['Vesić: raíz(Bg/D) se'] * 1000:.2f} mm"]
if meyerhof:
    lineas_s.append(f"Meyerhof (SPT, N60 = {N60:g}): q = {meyerhof['q']:.1f} kPa, I = {meyerhof['I']:.3f}, "
                    f"sg = {meyerhof['sg'] * 1000:.2f} mm")
if cpt:
    lineas_s.append(f"CPT (qc = {qc:g} MPa): q = {cpt['q']:.1f} kPa, I = {cpt['I']:.3f}, sg = {cpt['sg'] * 1000:.2f} mm")
if cons:
    lineas_s.append(f"Consolidación: carga neta {Q_neto:.1f} kN a z = {cons['z_inicio']:.2f} m, reparto 2:1")
    lineas_s += [f"  z = {f['z']:.2f} m, H = {f['H']:.2f} m, {f['estrato']}: sigma'0 = {f['sigma0']:.1f} kPa, "
                 f"Delta sigma = {f['dsigma']:.1f} kPa -> {f['S'] * 1000:.2f} mm" for f in cons["filas"]]
    lineas_s.append(f"Sc = {Sc * 1000:.2f} mm")
lineas_s.append(f"Total (elástico mayor + consolidación) = {s_total * 1000:.1f} mm"
                + ("" if cumple_asentamiento is None else
                   f"; admisible {s_max:g} mm -> {'cumple' if cumple_asentamiento else 'NO CUMPLE'}"))

st.subheader("Memoria de cálculo")
memorias = [rg.resumen(), "\n".join(lineas_cargas), "\n".join(lineas_s)]
memorias += [dado.resumen()] if dado else []
memorias += [est.resumen()] if est else []
st.code("\n\n".join(memorias), language=None)
