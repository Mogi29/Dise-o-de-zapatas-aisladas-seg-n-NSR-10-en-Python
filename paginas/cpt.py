"""Módulo de ensayo CPT: clasificación del suelo por el índice Ic (Robertson)
y correlaciones de parámetros, con el marco de cuadros de flujo_app.py (sin
etapas: es un ensayo)."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.ensayos import SondeoCPT
from geotecnia_nsr10.ensayos.cpt import IC_FINOS, ZONAS_SBT
from geotecnia_nsr10.licuacion import evaluar_licuacion_cpt
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import (config_estratos, dibujar_estratos, estratos_desde_tabla, mostrar_perfil_interpretado,
                            mostrar_tabla)

encabezado("Ensayo de penetración de cono (CPT)", "cpt", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Arcilla media", 4.0, 16.5, 17.0],
    ["Arena limosa", 3.0, 18.0, 19.0],
    ["Arena densa", 8.0, 19.0, 20.0],
], columns=["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]"])
_Z = [0.5 * i for i in range(1, 29)]
LECTURAS_INICIALES = pd.DataFrame({
    "z [m]": _Z,
    "qc [MPa]": [0.30 + 0.03 * i for i in range(8)] + [3.0, 3.6, 4.2, 4.8, 5.4, 6.0]
                + [9.0 + 0.5 * i for i in range(14)],
    "fs [kPa]": [9.0 + 1.0 * i for i in range(8)] + [55.0, 60.0, 64.0, 68.0, 72.0, 75.0]
                + [70.0 + 3 * i for i in range(14)],
    "u2 [kPa]": [60.0 + 30 * i for i in range(8)] + [60.0, 65.0, 70.0, 75.0, 80.0, 85.0]
                + [70.0 + 5 * i for i in range(14)],
})

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("perfil", "Perfil y suelos", ":material/layers:", 1),
    Cuadro("agua", "Agua", ":material/water_drop:", 1),
    Cuadro("lecturas", "Registro del cono", ":material/format_list_numbered:", 2),
    Cuadro("clasificacion", "Clasificación", ":material/category:", 3),
    Cuadro("parametros", "Parámetros", ":material/bar_chart:", 3),
    Cuadro("diseno", "Perfil de diseño", ":material/stacked_line_chart:", 3),
    Cuadro("licuacion", "Licuación", ":material/waves:", 3),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 4),
]
CONFIGURACION = [
    Opcion("a", "Relación de áreas del cono a", st.number_input, {
        "min_value": 0.5, "max_value": 1.0, "step": 0.01,
        "help": "Corrige qc por la presión de poros detrás de la punta: qt = qc + u2 (1 - a). La da el "
                "fabricante del cono (0.70 a 0.85). Sin u2 medida no influye."}),
    Opcion("Nkt", "Factor de cono Nkt", st.number_input, {
        "min_value": 6.0, "max_value": 30.0, "step": 1.0,
        "help": "su = (qt - sigma_v) / Nkt. Varía de 10 a 20 (14 en promedio); conviene calibrarlo con "
                "ensayos de veleta o triaxiales UU del sitio."}),
    Opcion("k_ocr", "Factor k de la presión de preconsolidación", st.number_input, {
        "min_value": 0.1, "max_value": 0.6, "step": 0.01,
        "help": "sigma'_p = k (qt - sigma_v), con k de 0.2 a 0.5 (0.33 en promedio)."}),
]

f = Flujo("cpt", CUADROS, comun={
    "a": 0.8, "Nkt": 14.0, "k_ocr": 0.33, "amax": 0.20, "Mw": 7.0, "FS_min": 1.0,
    "estratos": ESTRATOS_INICIALES, "lecturas": LECTURAS_INICIALES, "hay_nf": True, "nf": 1.5,
})

with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "cpt")
        f.cuadro_configuracion(CONFIGURACION, "Normalización de Robertson (2009) con el exponente n iterado, "
                                              "clasificación SBTn por Ic y correlaciones de Robertson y Cabal "
                                              "y de Kulhawy y Mayne.")

    elif f.activo == "perfil":
        encabezado("Perfil y suelos", "perfil")
        st.caption("Del perfil solo se usan los pesos unitarios, para los esfuerzos sigma_v y sigma'_v. El tipo "
                   "de suelo lo da el propio ensayo.")
        f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                column_config=config_estratos(ESTRATOS_INICIALES))

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático", help="Si no se marca, se supone profundo."):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático [m]", min_value=0.0,
                     max_value=50.0, step=0.5, help="Da u0, la presión hidrostática de referencia.")

    elif f.activo == "lecturas":
        encabezado("Registro del cono", "cpt")
        st.caption("Una fila por profundidad (por ejemplo, el promedio de cada 0.5 m). u2 es opcional: déjela "
                   "vacía en un CPT sin piezocono.")
        f.tabla("lecturas", num_rows="dynamic", hide_index=True, width="stretch", column_config={
            "z [m]": st.column_config.NumberColumn(min_value=0.05, step=0.5, format="%.2f"),
            "qc [MPa]": st.column_config.NumberColumn(min_value=0.01, step=0.1, format="%.2f",
                                                      help="Resistencia de punta medida."),
            "fs [kPa]": st.column_config.NumberColumn(min_value=0.1, step=5.0, format="%.1f",
                                                      help="Fricción en el manguito."),
            "u2 [kPa]": st.column_config.NumberColumn(step=10.0, format="%.0f",
                                                      help="Presión de poros detrás de la punta (CPTu)."),
        })

# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
d = f.datos()
nf = d.nf if d.hay_nf else None
error = sondeo = None
try:
    perfil = PerfilSuelo(estratos_desde_tabla(d.estratos), nivel_freatico=nf)
    lecturas = [(float(z), float(qc) * 1000, float(fs), 0.0 if pd.isna(u2) else float(u2))
                for z, qc, fs, u2 in zip(d.lecturas["z [m]"], d.lecturas["qc [MPa]"], d.lecturas["fs [kPa]"],
                                         d.lecturas["u2 [kPa]"])
                if pd.notna(z) and pd.notna(qc) and pd.notna(fs)]
    if any(z > perfil.profundidad_total for z, *_ in lecturas):
        raise ValueError("Hay lecturas por debajo del perfil de suelo: alargue el último estrato.")
    sondeo = SondeoCPT(perfil, lecturas, a=d.a, Nkt=d.Nkt, k_ocr=d.k_ocr)
    filas = sondeo.tabla()
except ValueError as e:
    error = str(e)

# ---------------------------------------------------------------------------
# Dibujo: estratos, qt, Fr e Ic con la profundidad
# ---------------------------------------------------------------------------
with f.dibujo:
    if error is None:
        fondo = perfil.profundidad_total
        fig, ejes = plt.subplots(1, 4, figsize=(10, 3.4), sharey=True, gridspec_kw={"width_ratios": [1, 2, 2, 2]})
        a0, a1, a2, a3 = ejes
        dibujar_estratos(a0, perfil.estratos, 0, 1, fondo, nf)
        a0.set_xlim(0, 1)
        a0.set_xticks([])
        a0.set_ylabel("z [m]", fontsize=8)
        zs = [-x["z"] for x in filas]
        a1.plot([x["qt"] / 1000 for x in filas], zs, color="tab:blue")
        a1.set_xlabel("qt [MPa]", fontsize=8)
        a2.plot([x["Fr"] for x in filas], zs, color="tab:green")
        a2.set_xlabel("Fr [%]", fontsize=8)
        a3.plot([x["Ic"] for x in filas], zs, color="tab:red")
        a3.axvline(IC_FINOS, color="0.4", ls="--", lw=0.8)
        a3.set_xlabel("Ic", fontsize=8)
        a3.set_xlim(1, 4)
        for ax in ejes:
            ax.tick_params(labelsize=7)
            ax.set_ylim(-fondo, 0)
        for ax in ejes[1:]:
            ax.grid(alpha=0.3)
            if nf is not None:
                ax.axhline(-nf, color="tab:blue", ls=":", lw=0.8)
        fig.tight_layout(pad=0.3)
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.warning(f"No se puede dibujar el sondeo: {error}")

# ---------------------------------------------------------------------------
# Cuadros de resultados
# ---------------------------------------------------------------------------
if f.activo in ("clasificacion", "parametros", "diseno", "licuacion", "memoria"):
    with f.cuadro:
        if error is not None:
            st.error(error)
            st.stop()
        if f.activo == "clasificacion":
            encabezado("Clasificación", "cpt")
            mostrar_tabla([{
                "z [m]": x["z"], "qt [MPa]": x["qt"] / 1000, "fs [kPa]": x["fs"], "sigma'v [kPa]": x["sigma_ef"],
                "Bq": x["Bq"], "n": x["n"], "Qtn": x["Qtn"], "Fr [%]": x["Fr"], "Ic": x["Ic"], "Zona": x["zona"],
                "Comportamiento": x["suelo"],
            } for x in filas], {"fs [kPa]": 1, "sigma'v [kPa]": 1, "Bq": 3, "n": 3, "Qtn": 1, "Zona": 0})
            st.caption("Zonas SBTn por Ic: " + "; ".join(
                f"{z}: {t.lower()}" for _, z, t in ZONAS_SBT) + f". Ic >= {IC_FINOS:g}: comportamiento fino.")

        elif f.activo == "parametros":
            encabezado("Parámetros", "cpt")
            mostrar_tabla([{
                "z [m]": x["z"], "Zona": x["zona"], "phi [°]": x["phi"],
                "Dr [%]": None if x["Dr"] is None else 100 * x["Dr"],
                "E [MPa]": None if x["E"] is None else x["E"] / 1000, "su [kPa]": x["su"], "OCR": x["OCR"],
            } for x in filas], {"Zona": 0, "phi [°]": 1, "Dr [%]": 0, "E [MPa]": 1, "su [kPa]": 1})
            granular = [x for x in filas if x["phi"] is not None]
            fino = [x for x in filas if x["su"] is not None]
            fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 4.5), sharey=True)
            a1.plot([x["phi"] for x in granular], [x["z"] for x in granular], "o", color="tab:red")
            a1.set_xlabel("phi' [°] (Ic < 2.6)")
            a2.plot([x["su"] for x in fino], [x["z"] for x in fino], "o", color="tab:green")
            a2.set_xlabel("su [kPa] (Ic >= 2.6)")
            for ax in (a1, a2):
                ax.grid(alpha=0.3)
            a1.set_ylim(perfil.profundidad_total, 0)
            a1.set_ylabel("Profundidad z [m]")
            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)
            st.caption("Las correlaciones son aproximadas: sirven para prediseño y para contrastar con ensayos "
                       "de laboratorio, no para reemplazarlos.")
        elif f.activo == "licuacion":
            encabezado("Licuación con el CPT", "licuacion")
            c1, c2, c3 = st.columns(3)
            f.widget(c1.number_input, "amax", "amax / g en la superficie", min_value=0.01, max_value=1.5,
                     step=0.01, help="De la microzonificación sísmica o de un estudio de respuesta de sitio "
                                     "(NSR-10 H.7.4.5); si no los hay, se suele estimar con Aa·Fa.")
            f.widget(c2.number_input, "Mw", "Magnitud Mw", min_value=5.0, max_value=9.0, step=0.1,
                     help="Magnitud del sismo de diseño; cambia el factor MSF.")
            f.widget(c3.number_input, "FS_min", "FS mínimo", min_value=1.0, max_value=2.0, step=0.05,
                     help="La NSR-10 no lo fija; es común usar entre 1.0 y 1.3.")
            r = evaluar_licuacion_cpt(sondeo, d.amax, d.Mw, FS_min=d.FS_min)
            calculadas = [x for x in r.filas if x["FS"] is not None]
            if calculadas:
                fig, ax = plt.subplots(figsize=(7, 3.2))
                ax.plot([min(x["FS"], 3) for x in calculadas], [x["z"] for x in calculadas], "o-",
                        color="tab:blue", ms=3, label="FS (se corta en 3)")
                ax.axvline(r.FS_min, color="tab:red", ls="--", lw=1, label=f"FS mínimo = {r.FS_min:g}")
                ax.set_ylim(perfil.profundidad_total, 0)
                ax.set_xlim(0, 3)
                ax.set_xlabel("Factor de seguridad contra la licuación", fontsize=8)
                ax.set_ylabel("z [m]", fontsize=8)
                ax.tick_params(labelsize=7)
                ax.grid(alpha=0.3)
                ax.legend(fontsize=7)
                fig.tight_layout()
                st.pyplot(fig)
                plt.close(fig)
            mostrar_tabla([{
                "z [m]": x["z"], "sigma'v [kPa]": x["sigma_ef"], "Qtn": x["Qtn"], "Ic": x["Ic"], "Kc": x["Kc"],
                "Qtn,cs": x["Qtn_cs"], "CSR": x["CSR"], "CRR7.5": x["CRR75"], "Ksigma": x["Ksigma"],
                "FS": x["FS"], "Estado": x["estado"],
            } for x in r.filas], {"sigma'v [kPa]": 1, "Qtn": 1, "Qtn,cs": 1, "CSR": 3, "CRR7.5": 3,
                                  "Ksigma": 3})
            if r.cumple:
                st.success(f"Ninguna lectura tiene FS menor que {r.FS_min:g}.")
            else:
                st.error(f"Se licúan {len(r.licuables)} lecturas, entre z = {r.licuables[0]['z']:g} y "
                         f"{r.licuables[-1]['z']:g} m. Evalúe asentamientos, corrimiento lateral y medidas de "
                         "mitigación (NSR-10 H.7.4.5 y H.7.4.6).")
            for a in r.avisos:
                st.warning(a)
            st.caption("Robertson y Wride (1998) en la versión del NCEER (Youd et al., 2001), con CSR, MSF y "
                       "Ksigma iguales a los del método con el SPT.")
        elif f.activo == "diseno":
            encabezado("Perfil de diseño", "cpt")
            mostrar_perfil_interpretado(sondeo)
        else:
            encabezado("Memoria de cálculo", "cpt")
            f.memoria(sondeo.resumen(), "Memoria de cálculo del ensayo CPT")
