"""Módulo de ensayo SPT: corrección del número de golpes y correlaciones
sobre un perfil de suelo."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from ayuda_app import encabezado
from geotecnia_nsr10.ensayos import SondeoSPT, modulo_arena
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import estratos_desde_tabla, mostrar_tabla

encabezado("Ensayo de penetración estándar (SPT)", "spt", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Arcilla limosa", 3.0, 17.0, 18.0, 25.0, 0.0],
    ["Arena media", 9.0, 18.0, 19.5, 0.0, 32.0],
], columns=["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]"])
GOLPES_INICIALES = pd.DataFrame({
    "z [m]": [1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5],
    "N campo": [6, 8, 12, 15, 18, 22, 25],
})

with st.sidebar:
    st.header("Equipo")
    Er = st.number_input("Eficiencia del martillo Er [%]", 30.0, 100.0, 60.0, 5.0,
                         help="Energía que llega a las barras como porcentaje de la teórica. 60 % es "
                              "la referencia; si no se midió, use la del equipo del estudio.")
    eta_B = st.selectbox("Diámetro de la perforación", [1.0, 1.05, 1.15],
                         format_func=lambda v: {1.0: "60 a 120 mm (1.00)", 1.05: "150 mm (1.05)",
                                                1.15: "200 mm (1.15)"}[v],
                         help="Factor eta_B de Skempton (1986).")
    eta_S = st.selectbox("Muestreador", [1.0, 1.1, 1.2],
                         format_func=lambda v: {1.0: "Estándar (1.00)", 1.1: "Sin camisa, arena suelta (1.10)",
                                                1.2: "Sin camisa, arena densa (1.20)"}[v],
                         help="Factor eta_S de Skempton (1986).")
    sobre = st.number_input("Barra sobre la boca [m]", 0.0, 3.0, 1.0, 0.5,
                            help="Longitud de barra que sobresale de la perforación; la longitud de "
                                 "barras es la profundidad del ensayo más este valor (factor eta_R).")
    st.header("Agua")
    nf = None
    if st.checkbox("Hay nivel freático", value=True, help="Si no se marca, se supone profundo."):
        nf = st.number_input("Profundidad del nivel freático [m]", 0.0, 50.0, 2.0, 0.5,
                             help="Afecta el esfuerzo efectivo y con él la corrección CN.")
    tipo_arena = st.selectbox("Arena para el módulo E", ["limpia_nc", "limpia_oc", "finos"],
                              format_func=lambda t: {"limpia_nc": "Limpia, normalmente consolidada",
                                                     "limpia_oc": "Limpia, sobreconsolidada",
                                                     "finos": "Con finos"}[t],
                              help="Factor alpha de Kulhawy y Mayne: 10, 15 o 5.")

izq, der = st.columns([3, 2])
with izq:
    encabezado("Perfil de suelo", "perfil")
    st.caption("Los estratos con phi > 0 y c = 0 se tratan como granulares (phi y Dr); los demás "
               "como cohesivos (su).")
    tabla = st.data_editor(
        ESTRATOS_INICIALES, num_rows="dynamic", hide_index=True, width="stretch", key="estratos_spt",
        column_config={
            "Espesor [m]": st.column_config.NumberColumn(min_value=0.1, step=0.5, format="%.2f"),
            "gamma [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
            "gamma_sat [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
            "c [kPa]": st.column_config.NumberColumn(min_value=0.0, step=5.0),
            "phi [°]": st.column_config.NumberColumn(min_value=0.0, max_value=45.0, step=1.0),
        },
    )
with der:
    encabezado("Registro de golpes", "spt")
    golpes = st.data_editor(
        GOLPES_INICIALES, num_rows="dynamic", hide_index=True, width="stretch", key="golpes_spt",
        column_config={
            "z [m]": st.column_config.NumberColumn(min_value=0.1, step=0.5, format="%.2f"),
            "N campo": st.column_config.NumberColumn(min_value=0, max_value=100, step=1),
        },
    )

try:
    perfil = PerfilSuelo(estratos_desde_tabla(tabla), nivel_freatico=nf)
    datos = [(float(z), float(n)) for z, n in zip(golpes["z [m]"], golpes["N campo"])
             if pd.notna(z) and pd.notna(n)]
    if any(z > perfil.profundidad_total for z, _ in datos):
        raise ValueError("Hay ensayos por debajo del perfil de suelo: alargue el último estrato.")
    sondeo = SondeoSPT(perfil, datos, eficiencia=Er, eta_B=eta_B, eta_S=eta_S, altura_barras=sobre)
except ValueError as e:
    st.error(str(e))
    st.stop()

filas = sondeo.tabla()
for f in filas:
    f["E"] = modulo_arena(f["N60"], tipo_arena) / 1000 if f["phi"] is not None else None

encabezado("Resultados", "spt")
mostrar_tabla([{
    "z [m]": f["z"], "Estrato": f["estrato"], "N": f["N"], "sigma'v [kPa]": f["sigma_ef"],
    "eta_R": f["eta_R"], "N60": f["N60"], "CN": f["CN"], "(N1)60": f["N1_60"], "phi [°]": f["phi"],
    "Dr [%]": None if f["Dr"] is None else 100 * f["Dr"], "su [kPa]": f["su"], "E [MPa]": f["E"],
} for f in filas], {"N": 0, "sigma'v [kPa]": 1, "N60": 1, "(N1)60": 1, "phi [°]": 1, "Dr [%]": 0,
                    "su [kPa]": 1, "E [MPa]": 1})

zs = [f["z"] for f in filas]
fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(10, 5), sharey=True)
a1.plot([f["N"] for f in filas], zs, "o-", color="0.5", label="N campo")
a1.plot([f["N60"] for f in filas], zs, "s-", color="tab:blue", label="N60")
a1.plot([f["N1_60"] for f in filas], zs, "^-", color="tab:red", label="(N1)60")
a1.set_xlabel("Golpes")
a1.legend(fontsize=8)
granular = [f for f in filas if f["phi"] is not None]
cohesivo = [f for f in filas if f["su"] is not None]
a2.plot([f["phi"] for f in granular], [f["z"] for f in granular], "o", color="tab:red")
a2.set_xlabel("phi [°] (arenas)")
a3.plot([f["su"] for f in cohesivo], [f["z"] for f in cohesivo], "o", color="tab:green")
a3.set_xlabel("su [kPa] (arcillas)")
for ax in (a1, a2, a3):
    ax.grid(alpha=0.3)
    if nf is not None:
        ax.axhline(nf, color="tab:blue", ls="--", lw=0.8)
a1.set_ylim(max(zs + [perfil.profundidad_total]) , 0)
a1.set_ylabel("Profundidad z [m]")
fig.tight_layout()
st.pyplot(fig)
plt.close(fig)
st.caption("Las correlaciones son aproximadas: sirven para prediseño y para contrastar con ensayos "
           "de laboratorio, no para reemplazarlos.")

encabezado("Memoria de cálculo", "spt")
st.code(sondeo.resumen(), language=None)
