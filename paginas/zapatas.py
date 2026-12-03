"""Módulo de zapatas aisladas: dimensionamiento, capacidad portante,
asentamientos y diseño estructural (NSR-10)."""

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import pandas as pd
import streamlit as st

from geotecnia_nsr10.suelo import PerfilSuelo
from geotecnia_nsr10.superficiales import Cargas, Columna, Materiales, Opciones, ParametrosSuelo, disenar_zapata
from ayuda_app import encabezado
from utilidades_app import COLORES_ESTRATOS, COLUMNAS, estratos_desde_tabla

encabezado("Diseño de zapatas aisladas (NSR-10)", "zapatas", nivel="title")

MODO_Q_ADM = "Dada por el estudio de suelos"
MODO_HOMOGENEO = "Suelo homogéneo (c, phi, gamma)"
MODO_PERFIL = "Perfil de suelo con nivel freático"

ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno", 1.0, 17.0, None, 0.0, 0.0, None, None, None, None, None],
    ["Arena", 9.0, 18.0, 20.0, 0.0, 30.0, 25000.0, None, None, None, None],
], columns=list(COLUMNAS))


def dibujar_perfil(perfil: PerfilSuelo, Df: float, B: float):
    """Columna estratigráfica con la zapata y diagrama de esfuerzos verticales."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 5), sharey=True,
                                   gridspec_kw={"width_ratios": [1, 2]})
    z = 0.0
    for i, e in enumerate(perfil.estratos):
        ax1.add_patch(Rectangle((0, z), 1, e.espesor, color=COLORES_ESTRATOS[i % len(COLORES_ESTRATOS)],
                                ec="0.3"))
        etiqueta = e.nombre or f"Estrato {i + 1}"
        ax1.text(0.5, z + e.espesor / 2, f"{etiqueta}\nc = {e.c:g}, phi = {e.phi:g}°",
                 ha="center", va="center", fontsize=8)
        z += e.espesor
    # zapata a escala vertical (ancho solo indicativo) y zona de falla Df a Df + B
    ax1.add_patch(Rectangle((0.3, Df - 0.15), 0.4, 0.15, color="0.45"))
    ax1.text(0.72, Df - 0.08, "zapata", fontsize=7, va="center")
    nf = perfil.nivel_freatico
    for ax in (ax1, ax2):
        ax.axhspan(Df, Df + B, color="tab:orange", alpha=0.12)
        if nf is not None and nf <= perfil.profundidad_total:
            ax.axhline(nf, color="tab:blue", ls="--", lw=1)
    if nf is not None and nf <= perfil.profundidad_total:
        ax1.text(0.02, nf - 0.05, "▽ NF", color="tab:blue", fontsize=8, va="bottom")
    ax1.set_xlim(0, 1)
    ax1.set_xticks([])
    ax1.set_ylim(perfil.profundidad_total, 0)
    ax1.set_ylabel("Profundidad z [m]")
    ax1.set_title("Perfil")

    zs = sorted(set(perfil.profundidades_clave()) | {Df, min(Df + B, perfil.profundidad_total)})
    filas = perfil.tabla_esfuerzos(zs)
    ax2.plot([f["sigma"] for f in filas], zs, label="sigma (total)", color="0.3")
    ax2.plot([f["u"] for f in filas], zs, label="u (poros)", color="tab:blue")
    ax2.plot([f["sigma_ef"] for f in filas], zs, label="sigma' (efectivo)", color="tab:red", lw=2)
    ax2.set_xlabel("Esfuerzo vertical [kPa]")
    ax2.set_xlim(left=0)
    ax2.grid(alpha=0.3)
    ax2.set_title("Esfuerzos in situ (zona sombreada: Df a Df + B)")
    ax2.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    return fig

with st.sidebar:
    st.header("Cargas de servicio")
    PD = st.number_input("Carga muerta PD [kN]", 0.0, value=600.0, step=10.0,
                         help="Carga muerta de servicio de la columna, sin mayorar. La aplicación "
                              "aplica las combinaciones 1.4D y 1.2D + 1.6L (NSR-10 B.2.4).")
    PL = st.number_input("Carga viva PL [kN]", 0.0, value=300.0, step=10.0,
                         help="Carga viva de servicio de la columna, sin mayorar.")
    with st.expander("Momentos (opcional)"):
        MxD = st.number_input("MxD [kN·m] (excentricidad en x)", value=0.0,
                              help="Momento de carga muerta que produce excentricidad en x: ex = Mx / P.")
        MxL = st.number_input("MxL [kN·m]", value=0.0, help="Momento de carga viva en la dirección x.")
        MyD = st.number_input("MyD [kN·m] (excentricidad en y)", value=0.0,
                              help="Momento de carga muerta que produce excentricidad en y: ey = My / P.")
        MyL = st.number_input("MyL [kN·m]", value=0.0, help="Momento de carga viva en la dirección y.")

    st.header("Columna")
    c1 = st.number_input("c1 (dirección x) [m]", 0.15, value=0.40, step=0.05,
                         help="Lado de la columna paralelo a B (dirección x).")
    c2 = st.number_input("c2 (dirección y) [m]", 0.15, value=0.40, step=0.05,
                         help="Lado de la columna paralelo a L (dirección y).")

    st.header("Suelo")
    modo = st.radio("Presión admisible", [MODO_Q_ADM, MODO_HOMOGENEO, MODO_PERFIL],
                    help="Darla directamente (del estudio de suelos), o calcularla con la ecuación "
                         "general de capacidad portante para un suelo homogéneo o para un perfil "
                         "de estratos con nivel freático.")
    q_adm, suelo, nf, FS, s_max_mm = None, None, None, 3.0, 0.0
    if modo == MODO_Q_ADM:
        q_adm = st.number_input("q_adm [kPa]", 10.0, value=250.0, step=10.0,
                                help="Presión admisible bruta recomendada por el estudio de suelos.")
    elif modo == MODO_HOMOGENEO:
        suelo = ParametrosSuelo(
            c=st.number_input("c [kPa]", 0.0, value=10.0,
                             help="Cohesión del suelo de apoyo: c' en análisis drenado o su (con phi = 0) "
                                  "en arcillas a corto plazo."),
            phi=st.number_input("phi [grados]", 0.0, 45.0, value=28.0,
                               help="Ángulo de fricción interna del suelo de apoyo."),
            gamma=st.number_input("gamma [kN/m3]", 10.0, value=18.0, help="Peso unitario del suelo."),
            FS=st.number_input("Factor de seguridad", 1.5, value=3.0,
                              help="Sobre la capacidad última. NSR-10 Tabla H.4.7-1: 3.0 para carga "
                                   "muerta + carga viva normal."),
        )
    else:
        st.caption("Los estratos se editan en la tabla de la página principal.")
        if st.checkbox("Hay nivel freático", value=True, help="Si no se marca, se supone profundo."):
            nf = st.number_input("Profundidad del nivel freático [m]", 0.0, value=2.5, step=0.1,
                                 help="Desde la superficie del terreno.")
        FS = st.number_input("Factor de seguridad", 1.5, value=3.0,
                             help="Sobre la capacidad última. NSR-10 Tabla H.4.7-1: 3.0 para carga "
                                  "muerta + carga viva normal.")
        s_max_mm = st.number_input("Asentamiento máximo [mm] (0 = no verificar)", 0.0, value=25.0,
                                   step=5.0, help="Asentamiento total admisible de la zapata.")
    Df = st.number_input("Profundidad de desplante Df [m]", 0.5, value=1.5, step=0.1,
                         help="De la superficie del terreno a la base de la zapata.")
    rel = st.number_input("Relación L/B deseada", 1.0, 3.0, value=1.0, step=0.1,
                          help="Proporción de la planta: 1 es una zapata cuadrada.")

    st.header("Materiales")
    fc = st.number_input("f'c [MPa]", 17.5, value=21.0, step=3.5,
                         help="Resistencia especificada a la compresión del concreto.")
    fy = st.number_input("fy [MPa]", 280.0, value=420.0, step=10.0,
                         help="Resistencia a la fluencia del acero de refuerzo.")

perfil = None
if modo == MODO_PERFIL:
    encabezado("Perfil de suelo", "perfil")
    st.caption("Estratos de arriba hacia abajo. gamma se usa sobre el nivel freático y gamma_sat "
               "debajo de él; si gamma_sat queda vacío se usa gamma. Agregue filas al final de la tabla. "
               "El perfil debe llegar al menos hasta Df + B. Para asentamientos: E en los estratos "
               "dentro de 2B a 4B bajo la base (inmediato) y Cc, e0 (y Cr, OCR si es "
               "sobreconsolidado) en los estratos compresibles.")
    tabla = st.data_editor(
        ESTRATOS_INICIALES, num_rows="dynamic", hide_index=True, width="stretch", key="estratos",
        column_config={
            "Espesor [m]": st.column_config.NumberColumn(min_value=0.05, step=0.1, format="%.2f"),
            "gamma [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
            "gamma_sat [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
            "c [kPa]": st.column_config.NumberColumn(min_value=0.0, step=5.0),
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

try:
    r = disenar_zapata(
        Cargas(PD, PL, MxD, MxL, MyD, MyL), Columna(c1, c2),
        q_adm=q_adm, suelo=suelo, perfil=perfil, FS=FS,
        materiales=Materiales(fc=fc, fy=fy),
        opciones=Opciones(Df=Df, relacion_LB=rel,
                          asentamiento_max=s_max_mm / 1000 if s_max_mm > 0 else None),
    )
except ValueError as e:
    st.error(str(e))
    st.stop()

col_a, col_b, col_c, col_d = st.columns(4)
col_a.metric("B [m]", f"{r.B:.2f}")
col_b.metric("L [m]", f"{r.L:.2f}")
col_c.metric("h [m]", f"{r.h:.2f}")
col_d.metric("Estado", "Cumple" if r.cumple else "No cumple")

if r.geotecnia:
    g = r.geotecnia
    encabezado("Capacidad portante", "capacidad")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Sobrecarga q [kPa]", f"{g['q']:.1f}")
    m2.metric("gamma_eq [kN/m³]", f"{g['gamma_eq']:.2f}")
    m3.metric("q_ult [kPa]", f"{g['qu']:.1f}")
    m4.metric(f"q_adm [kPa] (FS = {g['FS']:g})", f"{g['q_adm']:.1f}")
    if "caso_nf" in g:
        st.info(f"Estrato de apoyo: {g['estrato'] or 'sin nombre'}. Nivel freático: {g['caso_nf']}.")
    for aviso in g.get("avisos", []):
        st.warning(aviso)
    if r.asentamientos:
        a = r.asentamientos
        encabezado("Asentamientos", "asentamientos")
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Presión de servicio [kPa]", f"{a['q']:.1f}")
        s2.metric("Inmediato [mm]", f"{a['Se']*1000:.1f}" if a["Se"] is not None else "-")
        s3.metric("Consolidación [mm]", f"{a['Sc']*1000:.1f}" if a["Sc"] is not None else "-")
        estado = "" if a["cumple"] is None else (" (cumple)" if a["cumple"] else " (no cumple)")
        s4.metric("Total [mm]" + estado, f"{a['total']*1000:.1f}")
    for aviso in r.avisos:
        if aviso.startswith(("Asentamiento", "El asentamiento")):
            st.warning(aviso)
    if perfil is not None:
        st.pyplot(dibujar_perfil(perfil, Df, min(r.B, r.L)))

izq, der = st.columns([1, 1])
with izq:
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.add_patch(Rectangle((-r.B / 2, -r.L / 2), r.B, r.L, fill=False, lw=2))
    b1, b2 = c1 + r.d, c2 + r.d
    ax.add_patch(Rectangle((-b1 / 2, -b2 / 2), b1, b2, fill=False, ls="--", color="tab:red",
                           label="Perímetro crítico de punzonamiento"))
    ax.add_patch(Rectangle((-c1 / 2, -c2 / 2), c1, c2, color="0.4", label="Columna"))
    ax.set_xlim(-r.B / 2 - 0.2, r.B / 2 + 0.2)
    ax.set_ylim(-r.L / 2 - 0.2, r.L / 2 + 0.2)
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title("Vista en planta")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8, frameon=False)
    st.pyplot(fig)

with der:
    st.subheader("Chequeos")
    filas = [
        ("Punzonamiento", r.punzonamiento),
        ("Cortante en x", r.cortante_x),
        ("Cortante en y", r.cortante_y),
    ]
    st.table({
        "Chequeo": [f[0] for f in filas],
        "Vu [kN]": [f"{f[1]['Vu']:.1f}" for f in filas],
        "phiVc [kN]": [f"{f[1]['phiVc']:.1f}" for f in filas],
        "Vu/phiVc": [f"{f[1]['relacion']:.2f}" for f in filas],
    })
    st.subheader("Refuerzo")
    for nombre, rf in (("Paralelo a B (x)", r.refuerzo_x), ("Paralelo a L (y)", r.refuerzo_y)):
        st.write(f"**{nombre}:** {rf['n']} barras {rf['barra']} cada {rf['s']*100:.0f} cm")

st.subheader("Despiece y cantidades")
st.table({
    "Marca": [f["marca"] for f in r.despiece],
    "Cantidad": [f["cantidad"] for f in r.despiece],
    "Barra": [f["barra"] for f in r.despiece],
    "Longitud [m]": [f"{f['longitud']:.2f}" for f in r.despiece],
    "Forma": [f["forma"] for f in r.despiece],
    "Peso [kg]": [f"{f['peso']:.1f}" for f in r.despiece],
})
k1, k2, k3 = st.columns(3)
k1.metric("Acero [kg]", f"{r.cantidades['acero_kg']:.1f}")
k2.metric("Concreto [m³]", f"{r.cantidades['concreto_m3']:.2f}")
k3.metric("Cuantía [kg/m³]", f"{r.cantidades['cuantia_kg_m3']:.1f}")

st.subheader("Memoria de cálculo")
st.code(r.resumen(), language=None)
