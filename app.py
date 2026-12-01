"""Interfaz web para el diseño de zapatas aisladas.

Ejecutar:  streamlit run app.py
"""

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import streamlit as st

from geotecnia_nsr10.superficiales import Cargas, Columna, Materiales, Opciones, ParametrosSuelo, disenar_zapata

st.set_page_config(page_title="Zapatas NSR-10", layout="wide")
st.title("Diseño de zapatas aisladas (NSR-10)")

with st.sidebar:
    st.header("Cargas de servicio")
    PD = st.number_input("Carga muerta PD [kN]", 0.0, value=600.0, step=10.0)
    PL = st.number_input("Carga viva PL [kN]", 0.0, value=300.0, step=10.0)
    with st.expander("Momentos (opcional)"):
        MxD = st.number_input("MxD [kN·m] (excentricidad en x)", value=0.0)
        MxL = st.number_input("MxL [kN·m]", value=0.0)
        MyD = st.number_input("MyD [kN·m] (excentricidad en y)", value=0.0)
        MyL = st.number_input("MyL [kN·m]", value=0.0)

    st.header("Columna")
    c1 = st.number_input("c1 (dirección x) [m]", 0.15, value=0.40, step=0.05)
    c2 = st.number_input("c2 (dirección y) [m]", 0.15, value=0.40, step=0.05)

    st.header("Suelo")
    modo = st.radio("Presión admisible", ["Dada por el estudio de suelos", "Calcular con c y phi"])
    if modo.startswith("Dada"):
        q_adm = st.number_input("q_adm [kPa]", 10.0, value=250.0, step=10.0)
        suelo = None
    else:
        q_adm = None
        suelo = ParametrosSuelo(
            c=st.number_input("c [kPa]", 0.0, value=10.0),
            phi=st.number_input("phi [grados]", 0.0, 45.0, value=28.0),
            gamma=st.number_input("gamma [kN/m3]", 10.0, value=18.0),
            FS=st.number_input("Factor de seguridad", 1.5, value=3.0),
        )
    Df = st.number_input("Profundidad de desplante Df [m]", 0.5, value=1.5, step=0.1)
    rel = st.number_input("Relación L/B deseada", 1.0, 3.0, value=1.0, step=0.1)

    st.header("Materiales")
    fc = st.number_input("f'c [MPa]", 17.5, value=21.0, step=3.5)
    fy = st.number_input("fy [MPa]", 280.0, value=420.0, step=10.0)

try:
    r = disenar_zapata(
        Cargas(PD, PL, MxD, MxL, MyD, MyL), Columna(c1, c2),
        q_adm=q_adm, suelo=suelo,
        materiales=Materiales(fc=fc, fy=fy),
        opciones=Opciones(Df=Df, relacion_LB=rel),
    )
except ValueError as e:
    st.error(str(e))
    st.stop()

col_a, col_b, col_c, col_d = st.columns(4)
col_a.metric("B [m]", f"{r.B:.2f}")
col_b.metric("L [m]", f"{r.L:.2f}")
col_c.metric("h [m]", f"{r.h:.2f}")
col_d.metric("Estado", "Cumple" if r.cumple else "No cumple")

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
