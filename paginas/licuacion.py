"""Módulo de licuación: factor de seguridad contra la licuación en cada
ensayo SPT (Youd et al., 2001), con el marco de cuadros de flujo_app.py
(sin etapas)."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.ensayos import SondeoSPT
from geotecnia_nsr10.licuacion import evaluar_licuacion
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import config_estratos, dibujar_estratos, estratos_desde_tabla, mostrar_tabla

encabezado("Potencial de licuación", "licuacion", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno", 1.5, 17.0, 18.0, 0.0, 28.0],
    ["Arena limosa", 6.0, 18.0, 19.5, 0.0, 30.0],
    ["Arena media", 10.0, 18.5, 20.0, 0.0, 34.0],
], columns=["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]"])
GOLPES_INICIALES = pd.DataFrame({
    "z [m]": [1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5, 12.0],
    "N campo": [8, 14, 16, 18, 22, 24, 27, 30],
    "Finos FC [%]": [15.0, 20.0, 20.0, 18.0, 8.0, 8.0, 5.0, 5.0],
})
ETA_B = {1.0: "60 a 120 mm (1.00)", 1.05: "150 mm (1.05)", 1.15: "200 mm (1.15)"}
ETA_S = {1.0: "Estándar (1.00)", 1.1: "Sin camisa, arena suelta (1.10)", 1.2: "Sin camisa, arena densa (1.20)"}

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("equipo", "Equipo", ":material/construction:", 1),
    Cuadro("perfil", "Perfil y suelos", ":material/layers:", 2),
    Cuadro("agua", "Agua", ":material/water_drop:", 2),
    Cuadro("golpes", "Registro de golpes", ":material/format_list_numbered:", 3),
    Cuadro("sismo", "Sismo", ":material/earthquake:", 3),
    Cuadro("resultados", "Factor de seguridad", ":material/bar_chart:", 4),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 4),
]
CONFIGURACION = [
    Opcion("FS_min", "FS mínimo contra la licuación", st.number_input, {
        "min_value": 1.0, "max_value": 2.0, "step": 0.05,
        "help": "Un ensayo con FS menor que este valor se considera licuable. La NSR-10 no fija el valor; "
                "es común usar entre 1.0 y 1.3 según la importancia de la obra."}),
    Opcion("f_k_sigma", "Exponente f de Ksigma", st.number_input, {
        "min_value": 0.6, "max_value": 0.8, "step": 0.05,
        "help": "Ksigma = (sigma'v / pa)^(f - 1) para sigma'v > 100 kPa (Hynes y Olsen). f = 0.7 a 0.8 con "
                "Dr de 40 a 60 % y 0.6 a 0.7 con Dr de 60 a 80 %."}),
]

f = Flujo("licuacion", CUADROS, comun={
    "FS_min": 1.0, "f_k_sigma": 0.7, "Er": 60.0, "eta_B": 1.0, "eta_S": 1.0, "sobre": 1.0,
    "estratos": ESTRATOS_INICIALES, "golpes": GOLPES_INICIALES, "hay_nf": True, "nf": 2.5,
    "amax": 0.25, "Mw": 7.0,
})

with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "licuacion")
        f.cuadro_configuracion(CONFIGURACION, "Procedimiento simplificado de Seed e Idriss en la versión del NCEER "
                                              "(Youd et al., 2001), como permite la NSR-10 H.7.4.5.")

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
        st.caption("Los estratos con phi = 0 y c > 0 se tratan como cohesivos y no se evalúan con este método "
                   "(la NSR-10 pide revisarlos con el IP, la humedad natural y el límite líquido).")
        f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                column_config=config_estratos(ESTRATOS_INICIALES))

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático",
                    help="Sin nivel freático el suelo no está saturado y no se licúa."):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático [m]", min_value=0.0,
                     max_value=50.0, step=0.5, help="Use el nivel más alto esperado, con las lluvias "
                                                    "(NSR-10 H.10.2.2.2 d).")

    elif f.activo == "golpes":
        encabezado("Registro de golpes", "licuacion")
        f.tabla("golpes", num_rows="dynamic", hide_index=True, width="stretch", column_config={
            "z [m]": st.column_config.NumberColumn(min_value=0.1, step=0.5, format="%.2f"),
            "N campo": st.column_config.NumberColumn(min_value=0, max_value=100, step=1),
            "Finos FC [%]": st.column_config.NumberColumn(
                min_value=0.0, max_value=100.0, step=1.0,
                help="Porcentaje que pasa el tamiz No. 200. Corrige (N1)60 a la arena limpia equivalente."),
        })

    elif f.activo == "sismo":
        encabezado("Sismo", "licuacion")
        c1, c2 = st.columns(2)
        f.widget(c1.number_input, "amax", "amax / g en la superficie", min_value=0.01, max_value=1.5, step=0.01,
                 help="Aceleración máxima del terreno, de la microzonificación sísmica o de un estudio de "
                      "respuesta de sitio (NSR-10 H.7.4.5). Si no los hay, se suele estimar con Aa·Fa (A.2).")
        f.widget(c2.number_input, "Mw", "Magnitud Mw", min_value=5.0, max_value=9.0, step=0.1,
                 help="Magnitud del sismo de diseño del escenario que controla la amenaza del sitio. Cambia "
                      "el número de ciclos con el factor MSF.")

# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
d = f.datos()
nf = d.nf if d.hay_nf else None
error = r = None
try:
    perfil = PerfilSuelo(estratos_desde_tabla(d.estratos), nivel_freatico=nf)
    filas_golpes = sorted((float(z), float(n), 0.0 if pd.isna(fc) else float(fc))
                          for z, n, fc in zip(d.golpes["z [m]"], d.golpes["N campo"], d.golpes["Finos FC [%]"])
                          if pd.notna(z) and pd.notna(n))
    if not filas_golpes:
        raise ValueError("El registro de golpes está vacío.")
    if any(z > perfil.profundidad_total for z, _, _ in filas_golpes):
        raise ValueError("Hay ensayos por debajo del perfil de suelo: alargue el último estrato.")
    sondeo = SondeoSPT(perfil, [(z, n) for z, n, _ in filas_golpes], eficiencia=d.Er, eta_B=d.eta_B,
                       eta_S=d.eta_S, altura_barras=d.sobre)
    r = evaluar_licuacion(sondeo, d.amax, d.Mw, [fc for _, _, fc in filas_golpes], d.f_k_sigma, d.FS_min)
except ValueError as e:
    error = str(e)

# ---------------------------------------------------------------------------
# Dibujo: perforación y factor de seguridad con la profundidad
# ---------------------------------------------------------------------------
with f.dibujo:
    if error is None:
        fondo = perfil.profundidad_total
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [1, 3]})
        dibujar_estratos(a1, perfil.estratos, 0, 1, fondo, nf)
        a1.plot([0.15, 0.15], [0, -fondo], color="0.2", lw=2)
        for x in r.filas:
            a1.plot(0.15, -x["z"], "s", color="tab:red" if x["estado"] == "licúa" else "0.3", ms=4)
        a1.set_xlim(0, 1)
        a1.set_ylim(-fondo, 0)
        a1.set_xticks([])
        a1.set_ylabel("z [m]", fontsize=8)
        a1.tick_params(labelsize=7)
        calculados = [x for x in r.filas if x["FS"] is not None]
        a2.plot([min(x["FS"], 3) for x in calculados], [-x["z"] for x in calculados], "o-", color="tab:blue",
                label="FS (se corta en 3)")
        a2.axvline(r.FS_min, color="tab:red", ls="--", lw=1, label=f"FS mínimo = {r.FS_min:g}")
        if nf is not None:
            a2.axhline(-nf, color="tab:blue", ls=":", lw=0.8)
        a2.set_ylim(-fondo, 0)
        a2.set_xlim(0, 3)
        a2.set_xlabel("Factor de seguridad contra la licuación", fontsize=8)
        a2.tick_params(labelsize=7)
        a2.grid(alpha=0.3)
        a2.legend(fontsize=7, loc="lower right")
        fig.tight_layout(pad=0.3)
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.warning(f"No se puede dibujar el sondeo: {error}")

# ---------------------------------------------------------------------------
# Cuadros de resultados
# ---------------------------------------------------------------------------
if f.activo in ("resultados", "memoria"):
    with f.cuadro:
        if error is not None:
            st.error(error)
            st.stop()
        if f.activo == "resultados":
            encabezado("Factor de seguridad", "licuacion")
            c1, c2, c3 = st.columns(3)
            c1.metric("MSF", f"{r.MSF:.3f}", help="Factor de escala por magnitud de Idriss.")
            minimo = min((x["FS"] for x in r.filas if x["FS"] is not None), default=None)
            c2.metric("FS mínimo calculado", "—" if minimo is None else f"{minimo:.2f}")
            c3.metric("Ensayos que se licúan", len(r.licuables))
            mostrar_tabla([{
                "z [m]": x["z"], "N": x["N"], "sigma'v [kPa]": x["sigma_ef"], "rd": x["rd"], "CSR": x["CSR"],
                "(N1)60": x["N1_60"], "FC [%]": x["FC"], "(N1)60cs": x["N1_60cs"], "CRR7.5": x["CRR75"],
                "Ksigma": x["Ksigma"], "FS": x["FS"], "Estado": x["estado"],
            } for x in r.filas], {"N": 0, "sigma'v [kPa]": 1, "rd": 3, "CSR": 3, "(N1)60": 1, "FC [%]": 0,
                                  "(N1)60cs": 1, "CRR7.5": 3, "Ksigma": 3, "FS": 2})
            if r.cumple:
                st.success(f"Ningún ensayo tiene FS menor que {r.FS_min:g}.")
            else:
                profundidades = ", ".join(format(x["z"], "g") for x in r.licuables)
                st.error(f"Se licúan los ensayos en z = {profundidades} m. "
                         "Evalúe asentamientos, corrimiento lateral y medidas de mitigación (NSR-10 H.7.4.5 "
                         "y H.7.4.6).")
            for a in r.avisos:
                st.warning(a)
        else:
            encabezado("Memoria de cálculo", "licuacion")
            f.memoria(r.resumen(), "Memoria de cálculo de licuación")
