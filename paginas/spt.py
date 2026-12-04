"""Módulo de ensayo SPT: corrección del número de golpes y correlaciones
sobre un perfil de suelo, con el marco de cuadros de flujo_app.py (sin
etapas: es un ensayo)."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.ensayos import SondeoSPT, modulo_arena
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import (config_estratos, dibujar_estratos, estratos_desde_tabla, mostrar_perfil_interpretado,
                            mostrar_tabla)

encabezado("Ensayo de penetración estándar (SPT)", "spt", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Arcilla limosa", 3.0, 17.0, 18.0, 25.0, 0.0],
    ["Arena media", 9.0, 18.0, 19.5, 0.0, 32.0],
], columns=["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]"])
GOLPES_INICIALES = pd.DataFrame({
    "z [m]": [1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5],
    "N campo": [6, 8, 12, 15, 18, 22, 25],
})
ARENAS = {"limpia_nc": "Limpia, normalmente consolidada", "limpia_oc": "Limpia, sobreconsolidada",
          "finos": "Con finos"}
ETA_B = {1.0: "60 a 120 mm (1.00)", 1.05: "150 mm (1.05)", 1.15: "200 mm (1.15)"}
ETA_S = {1.0: "Estándar (1.00)", 1.1: "Sin camisa, arena suelta (1.10)", 1.2: "Sin camisa, arena densa (1.20)"}

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("equipo", "Equipo", ":material/construction:", 1),
    Cuadro("perfil", "Perfil y suelos", ":material/layers:", 2),
    Cuadro("agua", "Agua", ":material/water_drop:", 2),
    Cuadro("golpes", "Registro de golpes", ":material/format_list_numbered:", 3),
    Cuadro("resultados", "Resultados", ":material/bar_chart:", 4),
    Cuadro("diseno", "Perfil de diseño", ":material/stacked_line_chart:", 4),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 4),
]
CONFIGURACION = [
    Opcion("tipo_arena", "Arena para el módulo E", st.selectbox, {
        "format_func": ARENAS.get, "help": "Factor alpha de Kulhawy y Mayne: 10, 15 o 5."}, (list(ARENAS),)),
]

f = Flujo("spt", CUADROS, comun={
    "tipo_arena": "limpia_nc", "Er": 60.0, "eta_B": 1.0, "eta_S": 1.0, "sobre": 1.0,
    "estratos": ESTRATOS_INICIALES, "golpes": GOLPES_INICIALES, "hay_nf": True, "nf": 2.0,
})

with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "spt")
        f.cuadro_configuracion(CONFIGURACION, "Correcciones de Skempton (1986) y correlaciones de Hatanaka y "
                                              "Uchida, Skempton, Stroud y Kulhawy y Mayne.")

    elif f.activo == "equipo":
        encabezado("Equipo", "spt")
        c1, c2 = st.columns(2)
        f.widget(c1.number_input, "Er", "Eficiencia del martillo Er [%]", min_value=30.0, max_value=100.0,
                 step=5.0, help="Energía que llega a las barras como porcentaje de la teórica. 60 % es la "
                                "referencia; si no se midió, use la del equipo del estudio.")
        f.widget(c2.number_input, "sobre", "Barra sobre la boca [m]", min_value=0.0, max_value=3.0, step=0.5,
                 help="Longitud de barra que sobresale de la perforación; la longitud de barras es la "
                      "profundidad del ensayo más este valor (factor eta_R).")
        f.widget(c1.selectbox, "eta_B", "Diámetro de la perforación", list(ETA_B), format_func=ETA_B.get,
                 help="Factor eta_B de Skempton (1986).")
        f.widget(c2.selectbox, "eta_S", "Muestreador", list(ETA_S), format_func=ETA_S.get,
                 help="Factor eta_S de Skempton (1986).")

    elif f.activo == "perfil":
        encabezado("Perfil y suelos", "perfil")
        st.caption("Los estratos con phi > 0 y c = 0 se tratan como granulares (phi y Dr); los demás como "
                   "cohesivos (su).")
        f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                column_config=config_estratos(ESTRATOS_INICIALES))

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático", help="Si no se marca, se supone profundo."):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático [m]", min_value=0.0,
                     max_value=50.0, step=0.5, help="Afecta el esfuerzo efectivo y con él la corrección CN.")

    elif f.activo == "golpes":
        encabezado("Registro de golpes", "spt")
        f.tabla("golpes", num_rows="dynamic", hide_index=True, width="stretch", column_config={
            "z [m]": st.column_config.NumberColumn(min_value=0.1, step=0.5, format="%.2f"),
            "N campo": st.column_config.NumberColumn(min_value=0, max_value=100, step=1),
        })

# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
d = f.datos()
nf = d.nf if d.hay_nf else None
error = sondeo = None
try:
    estratos = estratos_desde_tabla(d.estratos)
    perfil = PerfilSuelo(estratos, nivel_freatico=nf)
    ensayos = [(float(z), float(n)) for z, n in zip(d.golpes["z [m]"], d.golpes["N campo"])
               if pd.notna(z) and pd.notna(n)]
    if any(z > perfil.profundidad_total for z, _ in ensayos):
        raise ValueError("Hay ensayos por debajo del perfil de suelo: alargue el último estrato.")
    sondeo = SondeoSPT(perfil, ensayos, eficiencia=d.Er, eta_B=d.eta_B, eta_S=d.eta_S, altura_barras=d.sobre)
    filas = sondeo.tabla()
    for fila in filas:
        fila["E"] = modulo_arena(fila["N60"], d.tipo_arena) / 1000 if fila["phi"] is not None else None
except ValueError as e:
    error = str(e)

# ---------------------------------------------------------------------------
# Dibujo: perforación con los estratos y los golpes medidos
# ---------------------------------------------------------------------------
with f.dibujo:
    if error is None:
        fondo = perfil.profundidad_total
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [1, 3]})
        dibujar_estratos(a1, perfil.estratos, 0, 1, fondo, nf)
        a1.plot([0.15, 0.15], [0, -fondo], color="0.2", lw=2)
        for z, n in ensayos:
            a1.plot(0.15, -z, "s", color="tab:red", ms=4)
        a1.set_xlim(0, 1)
        a1.set_ylim(-fondo, 0)
        a1.set_xticks([])
        a1.set_ylabel("z [m]", fontsize=8)
        a1.tick_params(labelsize=7)
        a2.plot([n for _, n in ensayos], [-z for z, _ in ensayos], "o-", color="0.5", label="N campo")
        a2.plot([x["N60"] for x in filas], [-x["z"] for x in filas], "s-", color="tab:blue", label="N60")
        a2.plot([x["N1_60"] for x in filas], [-x["z"] for x in filas], "^-", color="tab:red", label="(N1)60")
        if nf is not None:
            a2.axhline(-nf, color="tab:blue", ls="--", lw=0.8)
        a2.set_ylim(-fondo, 0)
        a2.set_xlim(left=0)
        a2.set_xlabel("Golpes", fontsize=8)
        a2.tick_params(labelsize=7)
        a2.grid(alpha=0.3)
        a2.legend(fontsize=7, loc="lower left")
        fig.tight_layout(pad=0.3)
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.warning(f"No se puede dibujar el sondeo: {error}")

# ---------------------------------------------------------------------------
# Cuadros de resultados
# ---------------------------------------------------------------------------
if f.activo in ("resultados", "diseno", "memoria"):
    with f.cuadro:
        if error is not None:
            st.error(error)
            st.stop()
        if f.activo == "resultados":
            encabezado("Resultados", "spt")
            mostrar_tabla([{
                "z [m]": x["z"], "Estrato": x["estrato"], "N": x["N"], "sigma'v [kPa]": x["sigma_ef"],
                "eta_R": x["eta_R"], "N60": x["N60"], "CN": x["CN"], "(N1)60": x["N1_60"], "phi [°]": x["phi"],
                "Dr [%]": None if x["Dr"] is None else 100 * x["Dr"], "su [kPa]": x["su"], "E [MPa]": x["E"],
            } for x in filas], {"N": 0, "sigma'v [kPa]": 1, "N60": 1, "(N1)60": 1, "phi [°]": 1, "Dr [%]": 0,
                                "su [kPa]": 1, "E [MPa]": 1})
            granular = [x for x in filas if x["phi"] is not None]
            cohesivo = [x for x in filas if x["su"] is not None]
            fig, (a2, a3) = plt.subplots(1, 2, figsize=(9, 4.5), sharey=True)
            a2.plot([x["phi"] for x in granular], [x["z"] for x in granular], "o", color="tab:red")
            a2.set_xlabel("phi [°] (arenas)")
            a3.plot([x["su"] for x in cohesivo], [x["z"] for x in cohesivo], "o", color="tab:green")
            a3.set_xlabel("su [kPa] (arcillas)")
            for ax in (a2, a3):
                ax.grid(alpha=0.3)
                if nf is not None:
                    ax.axhline(nf, color="tab:blue", ls="--", lw=0.8)
            a2.set_ylim(perfil.profundidad_total, 0)
            a2.set_ylabel("Profundidad z [m]")
            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)
            st.caption("Las correlaciones son aproximadas: sirven para prediseño y para contrastar con ensayos "
                       "de laboratorio, no para reemplazarlos.")
        elif f.activo == "diseno":
            encabezado("Perfil de diseño", "spt")
            mostrar_perfil_interpretado(sondeo)
        else:
            encabezado("Memoria de cálculo", "spt")
            f.memoria(sondeo.resumen(), "Memoria de cálculo del ensayo SPT")
