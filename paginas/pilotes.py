"""Módulo de pilotes: capacidad axial de un pilote individual por punta y
fricción (NSR-10 H.4.4 y H.4.7), fricción negativa, asentamiento elástico y
carga lateral con resortes de Winkler."""

import re

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Rectangle

from ayuda_app import encabezado
from geotecnia_nsr10.pilotes import (CABEZAS, CONDICIONES, FS_FUSTE_NSR10, FS_PUNTA_NSR10, MATERIALES,
                                     METODOS_ARCILLA, METODOS_PUNTA, NH_DAS, SECCIONES, TIPOS, Pilote,
                                     analisis_lateral, asentamiento_pilote, capacidad_pilote, friccion_spt,
                                     k_lateral, punta_spt, repartir_carga)
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import COLORES_ESTRATOS, estratos_desde_tabla, mostrar_tabla

encabezado("Pilotes", "pilotes", nivel="title")

COLUMNAS_PERFIL = ["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]",
                   "E [kPa]", "OCR"]
ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno", 1.5, 17.0, None, 0.0, 28.0, None, None],
    ["Arcilla blanda", 6.0, 16.0, 16.5, 25.0, 0.0, None, 1.0],
    ["Arena densa", 15.0, 19.0, 20.0, 0.0, 34.0, 50000.0, None],
], columns=COLUMNAS_PERFIL)


def motivo(error: ValueError) -> str:
    """Primera frase del mensaje de error, sin paréntesis, para una tabla."""
    return re.sub(r"\s*\([^)]*\)", "", str(error).split(". ")[0]).rstrip(".")


def nombre_estrato(perfil, e):
    return e.nombre or f"Estrato {perfil.estratos.index(e) + 1}"


def dibujar_capacidad(perfil: PerfilSuelo, pilote: Pilote, r):
    """Perfil con el pilote, fricción unitaria y resistencia acumulada del fuste."""
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(11, 5.5), sharey=True,
                                        gridspec_kw={"width_ratios": [1.1, 1.4, 1.4]})
    z = 0.0
    for i, e in enumerate(perfil.estratos):
        ax1.add_patch(Rectangle((0, z), 1, e.espesor, color=COLORES_ESTRATOS[i % len(COLORES_ESTRATOS)],
                                ec="0.3"))
        datos = f"cu = {e.c:g} kPa" if e.phi == 0 else f"phi = {e.phi:g}°" + (f", c = {e.c:g}" if e.c else "")
        ax1.text(0.04, z + e.espesor / 2, f"{nombre_estrato(perfil, e)}\n{datos}", fontsize=7.5, va="center")
        z += e.espesor
    ax1.add_patch(Rectangle((0.66, pilote.z_cabeza), 0.14, pilote.L, color="0.55", ec="0.2", zorder=3))
    ax1.plot([0.6, 0.86], [pilote.z_cabeza] * 2, color="0.2", lw=3, zorder=4)
    nf = perfil.nivel_freatico
    for ax in (ax1, ax2, ax3):
        if nf is not None and nf <= perfil.profundidad_total:
            ax.axhline(nf, color="tab:blue", ls="--", lw=1)
        if r.z_neutro is not None and r.Qn > 0:
            ax.axhspan(pilote.z_cabeza, min(r.z_neutro, pilote.z_punta), color="tab:red", alpha=0.08)
        if r.z_critica is not None:
            ax.axhline(r.z_critica, color="0.4", ls=":", lw=1)
    if nf is not None and nf <= perfil.profundidad_total:
        ax1.text(0.02, nf - 0.1, "▽ NF", color="tab:blue", fontsize=8, va="bottom")
    if r.z_critica is not None:
        ax2.text(0.02, r.z_critica - 0.1, "profundidad crítica", fontsize=7, color="0.3",
                 transform=ax2.get_yaxis_transform(), va="bottom")
    ax1.set_xlim(0, 1)
    ax1.set_xticks([])
    ax1.set_ylim(perfil.profundidad_total, 0)
    ax1.set_ylabel("Profundidad z [m]")
    ax1.set_title("Perfil y pilote")

    curva = r.curva_fuste()
    zs = [c["z"] for c in curva]
    ax2.plot([c["f"] for c in curva], zs, color="tab:red", lw=2)
    ax2.fill_betweenx(zs, 0, [c["f"] for c in curva], color="tab:red", alpha=0.15)
    ax2.axvline(0, color="0.4", lw=0.8)
    ax2.set_xlabel("Fricción unitaria f [kPa]")
    ax2.set_title("Fricción en el fuste")
    ax3.plot([c["Q"] for c in curva], zs, color="tab:blue", lw=2)
    ax3.axvline(0, color="0.4", lw=0.8)
    ax3.set_xlabel("Resistencia acumulada [kN]")
    ax3.set_title("Fuste acumulado desde la cabeza")
    for ax in (ax2, ax3):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def dibujar_lateral(lat):
    fig, ejes = plt.subplots(1, 4, figsize=(11, 5), sharey=True)
    series = [([y * 1000 for y in lat.y], "Desplazamiento y [mm]", "tab:blue"),
              (lat.momento, "Momento M [kN·m]", "tab:red"),
              (lat.cortante, "Cortante V [kN]", "tab:green"),
              (lat.reaccion, "Reacción del suelo p [kN/m]", "tab:brown")]
    for ax, (valores, titulo, color) in zip(ejes, series):
        ax.plot(valores, lat.z, color=color, lw=2)
        ax.fill_betweenx(lat.z, 0, valores, color=color, alpha=0.12)
        ax.axvline(0, color="0.4", lw=0.8)
        ax.set_xlabel(titulo)
        ax.grid(alpha=0.3)
    ejes[0].set_ylim(lat.z[-1], lat.z[0])
    ejes[0].set_ylabel("Profundidad z [m]")
    fig.tight_layout()
    return fig


with st.sidebar:
    st.header("Condición de carga")
    condicion = st.radio("Condición", list(CONDICIONES), format_func=CONDICIONES.get,
                         label_visibility="collapsed",
                         help="Fija los factores de seguridad mínimos de la NSR-10: Tabla H.4.7-1 para la "
                              "punta y Tabla H.2.4-1 para la fricción (H.4.7.2).")
    st.caption("Normativa: NSR-10, H.4.4 y H.4.7. Teoría: Das, capítulo de pilotes.")

tabs = st.tabs(["Perfil", "Pilote", "Cargas", "Métodos", "Factores de seguridad"])

with tabs[0]:
    encabezado("Perfil de suelo", "perfil", nivel="markdown")
    nf = None
    c1, _ = st.columns([1, 2])
    if c1.checkbox("Hay nivel freático", value=True, help="Si no se marca, se supone profundo."):
        nf = c1.number_input("Profundidad del nivel freático [m]", 0.0, value=2.0, step=0.1,
                             help="Medida desde la superficie del perfil. Bajo el nivel freático se usa "
                                  "gamma_sat y los esfuerzos efectivos descuentan la presión de poros.")
    st.caption("Estratos de arriba hacia abajo; el perfil debe llegar al menos hasta la punta del pilote. "
               "En arcillas saturadas (análisis no drenado) ponga phi = 0 y c = cu. E solo lo usan el "
               "método de Vesić y el asentamiento; OCR solo el método beta.")
    tabla = st.data_editor(
        ESTRATOS_INICIALES, num_rows="dynamic", hide_index=True, width="stretch", key="estratos_pilotes",
        column_config={
            "Espesor [m]": st.column_config.NumberColumn(min_value=0.05, step=0.1, format="%.2f"),
            "gamma [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
            "gamma_sat [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
            "c [kPa]": st.column_config.NumberColumn(min_value=0.0, step=5.0,
                                                     help="cu en arcillas con phi = 0; c' en suelos drenados"),
            "phi [°]": st.column_config.NumberColumn(min_value=0.0, max_value=45.0, step=1.0),
            "E [kPa]": st.column_config.NumberColumn(min_value=100.0, step=1000.0, format="%.0f"),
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
                           help="Circular: pilas y pilotes de tubo. Cuadrada: pilotes prefabricados.")
    D = c2.number_input("D: diámetro o lado [m]", 0.10, 3.0, 0.60, 0.05,
                        help="Diámetro de la sección circular o lado de la cuadrada.")
    L = c3.number_input("L: longitud dentro del suelo [m]", 1.0, 80.0, 15.0, 0.5,
                        help="De la cabeza a la punta. La punta queda a la profundidad de la cabeza más L.")
    tipo = c1.selectbox("Tipo de pilote", list(TIPOS), format_func=TIPOS.get,
                        help="Define el K por defecto de la fricción en suelos con fricción: K0 en "
                             "preexcavados, 1.2 K0 en hincados de bajo desplazamiento y 1.4 K0 en los de "
                             "alto desplazamiento.")
    z_cab = c2.number_input("Profundidad de la cabeza [m]", 0.0, 20.0, 0.0, 0.1,
                            help="0 si el pilote arranca en la superficie. Con un dado enterrado, la "
                                 "profundidad de su cara inferior: el fuste se cuenta desde ahí.")
    material = c3.selectbox("Material", list(MATERIALES), format_func=MATERIALES.get,
                            help="Da el módulo de elasticidad: concreto 4700 raíz(f'c) MPa (NSR-10 "
                                 "C.8.5.1) y acero 200 000 MPa (C.8.5.2).")
    fc = c1.number_input("f'c del concreto [MPa]", 14.0, 60.0, 21.0, 1.0, disabled=material != "concreto",
                         help="Resistencia especificada del concreto; solo se usa para el módulo Ep.")
    with st.expander("Sección propia (perfiles de acero, tubos, pilotes octogonales)"):
        propia = st.checkbox("Dar el área, el perímetro, la inercia y el módulo",
                             help="Para un perfil H se suelen usar el área y el perímetro del rectángulo "
                                  "que lo envuelve (la punta se tapona) y la inercia del perfil en la "
                                  "dirección de la carga lateral.")
        e1, e2, e3, e4 = st.columns(4)
        area = e1.number_input("Área de la punta [m2]", 0.001, 10.0, 0.0645, 0.001, format="%.4f",
                               disabled=not propia)
        perimetro = e2.number_input("Perímetro [m]", 0.05, 20.0, 1.016, 0.01, disabled=not propia)
        inercia = e3.number_input("Inercia [m4]", 1e-7, 10.0, 1.23e-4, 1e-5, format="%.3e",
                                  disabled=not propia)
        E_propio = e4.number_input("E del pilote [GPa]", 1.0, 250.0, 200.0, 1.0, disabled=not propia)
    try:
        pilote = Pilote(D, L, seccion, tipo, z_cab, material, fc,
                        E=E_propio * 1e6 if propia else None, area=area if propia else None,
                        perimetro=perimetro if propia else None, inercia=inercia if propia else None)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    st.caption(pilote.resumen())

with tabs[2]:
    encabezado("Cargas en la cabeza", "pilotes_lateral", nivel="markdown")
    c1, c2, c3, c4 = st.columns(4)
    Q = c1.number_input("Carga axial de servicio Q [kN]", 0.0, value=600.0, step=10.0,
                        help="Compresión sin mayorar (carga muerta más carga viva) que lleva este pilote. "
                             "Se compara con la capacidad admisible y se usa en el asentamiento.")
    H = c2.number_input("Fuerza horizontal H [kN]", 0.0, value=30.0, step=5.0,
                        help="Carga lateral de servicio en la cabeza (por ejemplo, el cortante sísmico que "
                             "le llega a este pilote).")
    cabeza = c4.radio("Cabeza", list(CABEZAS), format_func=CABEZAS.get,
                      help="Libre: la cabeza gira (pilote aislado). Empotrada: un dado rígido le impide "
                           "girar; aparece un momento en la cabeza y el desplazamiento baja.")
    M = c3.number_input("Momento M [kN·m]", value=0.0, step=5.0, disabled=cabeza == "empotrada",
                        help="Momento en la cabeza, positivo en el sentido de H. Con la cabeza empotrada no "
                             "se usa: el momento lo da el empotramiento.")

with tabs[3]:
    encabezado("Métodos de capacidad axial", "pilotes", nivel="markdown")
    c1, c2 = st.columns(2)
    metodo_punta = c1.selectbox("Método de punta", list(METODOS_PUNTA), format_func=METODOS_PUNTA.get,
                                help="Meyerhof: Nq* de la Tabla 11.5 de Das con el límite ql. Vesić: "
                                     "expansión de cavidades; en suelos con fricción necesita el E del "
                                     "estrato de la punta.")
    metodo_arcilla = c2.selectbox("Fricción en arcillas (phi = 0)", list(METODOS_ARCILLA),
                                  format_func=METODOS_ARCILLA.get,
                                  help="alfa: f = alfa cu (NSR-10 Ec. H.4.7-3 o Tabla 11.10 de Das). beta: "
                                       "esfuerzos efectivos con phi_R y OCR. lambda: solo si todo el fuste "
                                       "está en arcilla.")
    modo_K = c1.radio("K en suelos con fricción", ["tipo", "propio"], horizontal=True,
                      format_func={"tipo": "Según el tipo de pilote", "propio": "Valor propio"}.get,
                      help="Coeficiente de presión lateral sobre el fuste. Das: K0 a 1.4 K0 en hincados de "
                           "bajo desplazamiento y K0 a 1.8 K0 en los de alto desplazamiento.")
    K = c1.number_input("K", 0.1, 3.0, 0.8, 0.05, disabled=modo_K != "propio",
                        help="Si se usa el valor por tipo, K = factor x (1 - sen phi') en cada estrato.")
    modo_delta = c2.radio("Ángulo de fricción suelo-pilote", ["nsr", "das"], horizontal=True,
                          format_func={"nsr": "NSR-10: tan d = 2/3 tan phi", "das": "d = r phi (Das)"}.get,
                          help="La NSR-10 (Ec. H.4.7-2) toma la resistencia de la interfaz como 2/3 de la "
                               "del suelo. Das da delta' entre 0.5 y 0.8 phi'.")
    r_delta = c2.slider("r = delta'/phi'", 0.5, 0.8, 0.67, 0.01, disabled=modo_delta != "das")
    phi_R = c2.number_input("phi_R de la arcilla remoldeada [°]", 10.0, 40.0, 25.0, 1.0,
                            disabled=metodo_arcilla != "beta",
                            help="Ángulo de fricción drenado de la arcilla remoldeada, para el método beta.")
    usar_critica = c1.checkbox("Limitar la fricción bajo la profundidad crítica", value=True,
                               help="Das: en arenas la fricción deja de crecer por debajo de unos 15 D.")
    rel_critica = c1.number_input("Profundidad crítica / D", 10.0, 30.0, 15.0, 1.0, disabled=not usar_critica)
    negativa = c1.checkbox("Hay fricción negativa", value=False,
                           help="El suelo de arriba se asienta más que el pilote (relleno reciente, arcilla "
                                "que se consolida, descenso del nivel freático) y lo carga hacia abajo.")
    z_neutro = c1.number_input("Profundidad del plano neutro [m]", 0.0, 80.0, 7.5, 0.5, disabled=not negativa,
                               help="Por encima, la fricción es negativa. En pilotes de punta se puede "
                                    "suponer en la punta; si no, cerca del fondo del estrato que se asienta.")

    encabezado("Parámetros del asentamiento", "pilotes_lateral", nivel="markdown")
    c1, c2, c3 = st.columns(3)
    E_punta = perfil.estrato_en(min(pilote.z_punta, perfil.profundidad_total)).E
    Es = c1.number_input("Es del suelo en la punta [kPa]", 100.0, 2e6, float(E_punta or 30000.0), 1000.0,
                         format="%.0f", help="Por defecto, el E del estrato de la punta (30 000 kPa si no "
                                             "lo tiene).")
    mu_s = c2.number_input("Relación de Poisson del suelo", 0.1, 0.49, 0.30, 0.01)
    xi = c3.number_input("xi (reparto de la fricción)", 0.50, 0.67, 0.60, 0.01,
                         help="0.5 si la fricción es uniforme o parabólica a lo largo del fuste; 0.67 si es "
                              "triangular (crece con la profundidad).")

    encabezado("Parámetros de la carga lateral", "pilotes_lateral", nivel="markdown")
    c1, c2, c3 = st.columns(3)
    modelo_k = c1.radio("Módulo de reacción horizontal", ["nh", "kh"],
                        format_func={"nh": "Crece con la profundidad: k = nh z",
                                     "kh": "Constante: k = kh D"}.get,
                        help="nh para arenas y arcillas normalmente consolidadas; kh constante para "
                             "arcillas preconsolidadas.")
    suelo_nh = c2.selectbox("Arena (Tabla 11.15 de Das)", list(NH_DAS), index=1, disabled=modelo_k != "nh",
                            help="Propone el valor medio del rango de nh; se puede cambiar abajo.")
    nh = c2.number_input("nh [kN/m3]", 100.0, 60000.0, float(sum(NH_DAS[suelo_nh]) / 2), 500.0,
                         disabled=modelo_k != "nh")
    kh = c3.number_input("kh [kN/m3]", 500.0, 1e6, 20000.0, 1000.0, disabled=modelo_k != "kh",
                         help="Módulo de reacción horizontal. La rigidez por metro de pilote es kh D.")

    with st.expander("Correlaciones con el SPT (solo para comparar)"):
        s1, s2 = st.columns(2)
        N_punta = s1.number_input("N60 cerca de la punta", 0.0, 100.0, 0.0, 1.0,
                                  help="Promedio de unos 10 D arriba a 5 D debajo de la punta. 0: no se usa.")
        N_fuste = s2.number_input("N60 promedio en el fuste", 0.0, 100.0, 0.0, 1.0,
                                  help="Promedio a lo largo del pilote. 0: no se usa.")

with tabs[4]:
    encabezado("Factores de seguridad", "pilotes", nivel="markdown")
    st.caption(f"Condición: {CONDICIONES[condicion]}. Mínimos de la NSR-10: punta "
               f"{FS_PUNTA_NSR10[condicion]:g} (Tabla H.4.7-1) y fricción {FS_FUSTE_NSR10[condicion]:g} "
               "(H.4.7.2 con la Tabla H.2.4-1).")
    c1, c2 = st.columns(2)
    FS_p = c1.number_input("FS de la punta", 1.0, 5.0, FS_PUNTA_NSR10[condicion], 0.1, key=f"fsp_{condicion}",
                           help="Factor de seguridad indirecto de la punta.")
    FS_s = c2.number_input("FS del fuste", 1.0, 5.0, FS_FUSTE_NSR10[condicion], 0.05, key=f"fss_{condicion}",
                           help="Factor de seguridad de la fricción, FS_L = tau_L / tau_A.")
    if FS_p < FS_PUNTA_NSR10[condicion] or FS_s < FS_FUSTE_NSR10[condicion]:
        st.warning("Hay un factor menor que el mínimo de la NSR-10. Solo con pruebas de carga se pueden "
                   "reducir, y no por debajo del 80 % (H.4.7.3).")

opciones = dict(metodo_arcilla=metodo_arcilla, K=K if modo_K == "propio" else None,
                relacion_delta=r_delta if modo_delta == "das" else None,
                phi_R=phi_R if metodo_arcilla == "beta" else None,
                relacion_critica=rel_critica if usar_critica else None,
                z_neutro=z_neutro if negativa else None, condicion=condicion, FS_punta=FS_p, FS_fuste=FS_s)
try:
    r = capacidad_pilote(perfil, pilote, metodo_punta=metodo_punta, **opciones)
except ValueError as e:
    st.error(str(e))
    st.stop()

# ---------------------------------------------------------------------------
# Resultados
# ---------------------------------------------------------------------------
st.divider()
encabezado("Capacidad axial", "pilotes")
m = st.columns(5)
m[0].metric("Punta Qp", f"{r.Qp:,.0f} kN", help=f"En {r.estrato_punta}, sigma'_v = {r.sigma_punta:.0f} kPa")
m[1].metric("Fuste Qs", f"{r.Qs:,.0f} kN")
m[2].metric("Última Qu", f"{r.Qu:,.0f} kN")
m[3].metric("Admisible", f"{r.Q_adm_neta:,.0f} kN",
            help=f"Qp/{r.FS_punta:g} + Qs/{r.FS_fuste:g}" + (" - Qn" if r.Qn > 0 else ""))
m[4].metric("FS global equivalente", f"{r.FS_global:.2f}", help="Qu / (Qp/FS punta + Qs/FS fuste)")
if Q <= r.Q_adm_neta:
    st.success(f"Q = {Q:,.0f} kN <= Q admisible = {r.Q_adm_neta:,.0f} kN: el pilote cumple "
               f"({Q / r.Q_adm_neta:.0%} de la capacidad admisible).")
else:
    st.error(f"Q = {Q:,.0f} kN > Q admisible = {r.Q_adm_neta:,.0f} kN: el pilote no cumple. Alárguelo, "
             "aumente su diámetro o use más pilotes.")
if r.Qn > 0:
    st.info(f"Fricción negativa: carga de arrastre Qn = {r.Qn:,.0f} kN, ya descontada de la capacidad "
            "admisible.")
for aviso in r.avisos:
    if not aviso.startswith("Fricción negativa"):
        st.warning(aviso)

st.pyplot(dibujar_capacidad(perfil, pilote, r))
plt.close("all")

st.markdown("**Fricción por tramos**")
mostrar_tabla([{"z sup [m]": t["z_sup"], "z inf [m]": t["z_inf"], "Estrato": t["estrato"],
                "Método": t["metodo"], "f sup [kPa]": t["f_sup"], "f inf [kPa]": t["f_inf"],
                "Q [kN]": t["Q"], "Sentido": "negativa" if t["negativa"] else "positiva"}
               for t in r.tramos],
              {"f sup [kPa]": 1, "f inf [kPa]": 1, "Q [kN]": 1})
st.markdown("**Comparación de métodos**")
filas = []
for mp, nombre in METODOS_PUNTA.items():
    try:
        filas.append({"Resistencia": "Punta", "Método": nombre,
                      "Q [kN]": capacidad_pilote(perfil, pilote, metodo_punta=mp, **opciones).Qp,
                      "Nota": "en uso" if mp == metodo_punta else ""})
    except ValueError as e:
        filas.append({"Resistencia": "Punta", "Método": nombre, "Q [kN]": None, "Nota": motivo(e)})
if N_punta > 0:
    for ms in ("meyerhof", "briaud"):
        filas.append({"Resistencia": "Punta", "Método": f"SPT, {ms.capitalize()}",
                      "Q [kN]": punta_spt(N_punta, pilote, ms)["Qp"], "Nota": ""})
hay_arcilla = any(perfil.estrato_en((t["z_sup"] + t["z_inf"]) / 2).phi == 0 and
                  perfil.estrato_en((t["z_sup"] + t["z_inf"]) / 2).c > 0 for t in r.tramos)
if hay_arcilla:
    for ma, nombre in METODOS_ARCILLA.items():
        if ma == "beta" and metodo_arcilla != "beta":
            otras = dict(opciones, metodo_arcilla=ma, phi_R=phi_R)
        else:
            otras = dict(opciones, metodo_arcilla=ma)
        try:
            filas.append({"Resistencia": "Fuste", "Método": nombre,
                          "Q [kN]": capacidad_pilote(perfil, pilote, metodo_punta=metodo_punta, **otras).Qs,
                          "Nota": "en uso" if ma == metodo_arcilla else ""})
        except ValueError as e:
            filas.append({"Resistencia": "Fuste", "Método": nombre, "Q [kN]": None,
                          "Nota": motivo(e)})
if N_fuste > 0:
    for ms in ("meyerhof", "briaud"):
        filas.append({"Resistencia": "Fuste", "Método": f"SPT, {ms.capitalize()}",
                      "Q [kN]": friccion_spt(N_fuste, pilote, ms)["Qs"], "Nota": ""})
mostrar_tabla(filas, {"Q [kN]": 0})
if hay_arcilla and metodo_arcilla != "beta":
    st.caption(f"beta con phi_R = {phi_R:g}° (pestaña Métodos).")
if modo_K != "propio":
    Ks = sorted({round(k_lateral(tipo, e.phi), 3) for e in perfil.estratos if e.phi > 0})
    if Ks:
        st.caption("K por tipo de pilote en los estratos con fricción: " + ", ".join(f"{k:g}" for k in Ks))

# Asentamiento
encabezado("Asentamiento elástico", "pilotes_lateral")
Q_asent = Q + r.Qn
Qwp, Qws = repartir_carga(Q_asent, r.Qp, r.Qs) if r.Qs > 0 else (Q_asent, 0.0)
a = asentamiento_pilote(pilote, Qwp, Qws, Es=Es, mu_s=mu_s, xi=xi)
m = st.columns(4)
m[0].metric("Acortamiento del pilote se1", f"{a.se1 * 1000:.1f} mm")
m[1].metric("Por la punta se2", f"{a.se2 * 1000:.1f} mm")
m[2].metric("Por el fuste se3", f"{a.se3 * 1000:.1f} mm")
m[3].metric("Total se", f"{a.se * 1000:.1f} mm")
st.caption(f"Carga {Q_asent:,.0f} kN" + (" (incluye la carga de arrastre Qn)" if r.Qn > 0 else "")
           + f", repartida en {Qwp:,.0f} kN en la punta y {Qws:,.0f} kN por el fuste, en proporción a "
             "Qp y Qs.")

# Carga lateral
encabezado("Carga lateral", "pilotes_lateral")
lat = None
if H == 0 and (M == 0 or cabeza == "empotrada"):
    st.info("No hay carga lateral en la cabeza.")
else:
    lat = analisis_lateral(pilote, H, M, nh=nh if modelo_k == "nh" else None,
                           kh=kh if modelo_k == "kh" else None, cabeza=cabeza)
    Mmax, zM = lat.M_max
    Vmax, zV = lat.V_max
    m = st.columns(4)
    m[0].metric("Desplazamiento de la cabeza", f"{lat.y_cabeza * 1000:.2f} mm")
    m[1].metric("Giro de la cabeza", f"{lat.theta_cabeza * 1000:.2f} mrad")
    m[2].metric("Momento máximo", f"{Mmax:,.1f} kN·m", help=f"a z = {zM:.2f} m")
    m[3].metric("Cortante máximo", f"{Vmax:,.1f} kN", help=f"a z = {zV:.2f} m")
    if lat.modelo == "nh":
        st.caption(f"Longitud característica T = (EI/nh)^(1/5) = {lat.T:.2f} m: pilote {lat.clasificacion}.")
    else:
        st.caption(f"beta = (kh D / 4 EI)^(1/4) = {lat.beta:.3f} 1/m: pilote {lat.clasificacion}.")
    ana = lat.solucion_analitica()
    if ana:
        texto = f"Comprobación con {ana['metodo']}: desplazamiento de la cabeza {ana['y_cabeza'] * 1000:.2f} mm"
        if ana.get("M_max") is not None:
            texto += f", momento máximo {ana['M_max']:.1f} kN·m"
        if "M_cabeza" in ana:
            texto += f", momento en la cabeza {ana['M_cabeza']:.1f} kN·m"
        st.caption(texto + ".")
    st.pyplot(dibujar_lateral(lat))
    plt.close("all")
    with st.expander("Tabla de resultados a lo largo del pilote"):
        mostrar_tabla(lat.tabla(), {"y [mm]": 3, "giro [mrad]": 3, "M [kN·m]": 1, "V [kN]": 1,
                                    "p [kN/m]": 1})

st.subheader("Memoria de cálculo")
memorias = [r.resumen(), a.resumen()] + ([lat.resumen()] if lat else [])
st.code("\n\n".join(memorias), language=None)
