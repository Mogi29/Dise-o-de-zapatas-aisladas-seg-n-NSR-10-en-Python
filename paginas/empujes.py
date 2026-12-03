"""Módulo de empujes de tierras: diagrama de presiones de Rankine sobre un
perfil de suelo y calculadora de coeficientes (Rankine, Coulomb,
Mononobe-Okabe)."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from ayuda_app import encabezado
from geotecnia_nsr10.empujes import (empuje_mononobe_okabe, empuje_rankine, k_reposo, ka_coulomb, ka_rankine,
                                     kae_mononobe_okabe, kp_rankine, presion_lateral)
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import estratos_desde_tabla, mostrar_tabla

encabezado("Empujes de tierras", "empujes", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno granular", 3.0, 18.0, 20.0, 0.0, 32.0],
    ["Arcilla", 4.0, 17.5, 18.5, 15.0, 22.0],
], columns=["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]"])

with st.sidebar:
    st.header("Muro")
    H = st.number_input("Altura del muro H [m]", 0.5, 30.0, 6.0, 0.5,
                        help="Altura sobre la que se integra el diagrama, desde la superficie del "
                             "relleno. El perfil debe llegar al menos hasta H.")
    tipo = st.radio("Estado", ["activo", "pasivo"],
                    help="Activo: el muro se aleja del suelo. Pasivo: el muro empuja el suelo.")
    q = st.number_input("Sobrecarga q [kPa]", 0.0, 200.0, 10.0, 1.0,
                        help="Carga uniforme e infinita sobre la superficie del relleno.")
    st.header("Agua")
    nf = None
    if st.checkbox("Hay nivel freático", value=True, help="Si no se marca, se supone profundo."):
        nf = st.number_input("Profundidad del nivel freático [m]", 0.0, 50.0, 4.0, 0.5,
                             help="Desde la superficie del relleno. Bajo el nivel freático se usa el "
                                  "esfuerzo efectivo y se suma la presión del agua.")

encabezado("Perfil del relleno", "perfil")
st.caption("Estratos horizontales detrás de un muro vertical (Rankine). gamma_sat se usa bajo el "
           "nivel freático; si queda vacío se usa gamma.")
tabla = st.data_editor(
    ESTRATOS_INICIALES, num_rows="dynamic", hide_index=True, width="stretch", key="estratos_empujes",
    column_config={
        "Espesor [m]": st.column_config.NumberColumn(min_value=0.1, step=0.5, format="%.2f"),
        "gamma [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
        "gamma_sat [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
        "c [kPa]": st.column_config.NumberColumn(min_value=0.0, step=5.0),
        "phi [°]": st.column_config.NumberColumn(min_value=0.0, max_value=45.0, step=1.0),
    },
)

try:
    perfil = PerfilSuelo(estratos_desde_tabla(tabla), nivel_freatico=nf)
    r = empuje_rankine(perfil, H, tipo, q)
except ValueError as e:
    st.error(str(e))
    st.stop()

encabezado("Empuje sobre el muro", "empujes")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Empuje total P [kN/m]", f"{r['P']:.1f}")
m2.metric("Del suelo (efectivo) [kN/m]", f"{r['P_suelo']:.1f}")
m3.metric("Del agua [kN/m]", f"{r['P_agua']:.1f}")
m4.metric("Altura de la resultante [m]", f"{r['y']:.2f}", "sobre la base del muro",
          delta_color="off", delta_arrow="off")

# diagrama: puntos a cada lado de las fronteras para mostrar los saltos
cortes, z = {0.0, H}, 0.0
for e in perfil.estratos:
    z += e.espesor
    if z < H:
        cortes.add(z)
if nf is not None and 0 < nf < H:
    cortes.add(nf)
zs = []
for z1, z2 in zip(sorted(cortes)[:-1], sorted(cortes)[1:]):
    zs += [z1 + 1e-6 + (z2 - z1 - 2e-6) * i / 20 for i in range(21)]
filas = [presion_lateral(perfil, z, tipo, q) for z in zs]

izq, der = st.columns([3, 2])
with izq:
    fig, ax = plt.subplots(figsize=(7, 5.5))
    ax.plot([f["sigma_h_ef"] for f in filas], zs, color="tab:red", lw=2, label="sigma'h (suelo)")
    ax.plot([f["u"] for f in filas], zs, color="tab:blue", label="u (agua)")
    ax.plot([f["total"] for f in filas], zs, color="0.2", ls="--", label="total")
    ax.fill_betweenx(zs, 0, [f["total"] for f in filas], color="tab:red", alpha=0.1)
    ax.axhline(H - r["y"], color="0.4", lw=0.8, ls=":")
    ax.text(0, H - r["y"], f"  resultante P = {r['P']:.1f} kN/m", va="bottom", fontsize=8)
    if nf is not None and nf < H:
        ax.axhline(nf, color="tab:blue", lw=0.8, ls="--")
    ax.set_ylim(H, 0)
    ax.set_xlim(left=0)
    ax.set_xlabel("Presión lateral [kPa]")
    ax.set_ylabel("Profundidad z [m]")
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
with der:
    puntos = sorted(cortes)
    mostrar_tabla([{
        "z [m]": z, "K": p["K"], "sigma'h [kPa]": p["sigma_h_ef"], "u [kPa]": p["u"], "Total [kPa]": p["total"],
    } for z in puntos for p in [presion_lateral(perfil, min(max(z, 1e-6), H - 1e-6), tipo, q)]], {"K": 4})
    st.caption("Valores en las fronteras (tomados justo dentro del tramo). En el estado activo "
               "la presión efectiva no baja de cero: no se considera tracción.")

encabezado("Calculadora de coeficientes", "empujes")
c1, c2, c3, c4 = st.columns(4)
phi = c1.number_input("phi [°]", 10.0, 45.0, 30.0, 1.0, key="phi_coef", help="Ángulo de fricción del relleno.")
delta = c2.number_input("delta [°]", 0.0, 45.0, 20.0, 1.0,
                        help="Fricción muro-suelo (Coulomb y Mononobe-Okabe). Usual: 1/2 a 2/3 de phi.")
theta = c3.number_input("theta [°]", -30.0, 45.0, 0.0, 1.0,
                        help="Inclinación de la cara trasera del muro respecto a la vertical; "
                             "positiva si el muro se ensancha hacia abajo del lado del relleno.")
alfa = c4.number_input("alpha [°]", 0.0, 40.0, 0.0, 1.0, help="Inclinación del relleno.")
gam = c1.number_input("gamma [kN/m3]", 10.0, 25.0, 18.0, 0.5, key="gamma_coef")
Hc = c2.number_input("H [m]", 0.5, 30.0, 6.0, 0.5, key="H_coef")
khc = c3.number_input("kh", 0.0, 0.6, 0.20, 0.01, help="Coeficiente sísmico horizontal.")
kvc = c4.number_input("kv", -0.3, 0.3, 0.0, 0.01, help="Coeficiente sísmico vertical.")
try:
    mo = empuje_mononobe_okabe(gam, Hc, phi, khc, kvc, delta, theta, alfa)
    filas = [
        ("K0 (reposo, Jaky)", k_reposo(phi), "Relleno horizontal, normalmente consolidado."),
        ("Ka Rankine", ka_rankine(phi, alfa) if alfa < phi else float("nan"), "Muro vertical sin fricción."),
        ("Kp Rankine", kp_rankine(phi, alfa) if alfa < phi else float("nan"), "Muro vertical sin fricción."),
        ("Ka Coulomb", ka_coulomb(phi, delta, theta, alfa), "Con delta, theta y alpha."),
        ("KAE Mononobe-Okabe", kae_mononobe_okabe(phi, khc, kvc, delta, theta, alfa), "Con sismo kh, kv."),
    ]
    mostrar_tabla([{"Coeficiente": n, "Valor": v, "Nota": t} for n, v, t in filas], {"Valor": 4})
    st.write(f"Con gamma = {gam:g} kN/m³ y H = {Hc:g} m: Pa (Coulomb) = {mo['Pa']:.1f} kN/m a H/3; "
             f"PAE = {mo['PAE']:.1f} kN/m; incremento sísmico dPAE = {mo['dPAE']:.1f} kN/m a 0.6 H.")
except ValueError as e:
    st.error(str(e))
