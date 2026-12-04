"""Módulo de pilotes: capacidad axial de un pilote individual por punta y
fricción (NSR-10 H.4.4 y H.4.7), fricción negativa, asentamiento elástico y
carga lateral con resortes de Winkler. Marco de cuadros de flujo_app.py (sin
etapas)."""

import re

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Rectangle

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo
from geotecnia_nsr10.pilotes import (CABEZAS, CONDICIONES, MATERIALES, METODOS_ARCILLA, METODOS_PUNTA, NH_DAS,
                                     SECCIONES, TIPOS, Pilote, analisis_lateral, asentamiento_pilote,
                                     capacidad_pilote, friccion_spt, k_lateral, punta_spt, repartir_carga)
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import (COLORES_ESTRATOS, DEFECTOS_ASENTAMIENTO_PILOTE, DEFECTOS_FS_PILOTE,
                            DEFECTOS_METODOS_PILOTE, config_estratos, dibujar_estratos, entradas_asentamiento_pilote,
                            entradas_factores_seguridad, entradas_metodos_pilote, es_punta, estratos_desde_tabla,
                            mostrar_tabla, opcion_condicion_pilote, opciones_metodos_pilote)

encabezado("Pilotes", "pilotes", nivel="title")

COLUMNAS_PERFIL = ["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]",
                   "E [kPa]", "OCR"]
ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno", 1.5, 17.0, None, 0.0, 28.0, None, None],
    ["Arcilla blanda", 6.0, 16.0, 16.5, 25.0, 0.0, None, 1.0],
    ["Arena densa", 15.0, 19.0, 20.0, 0.0, 34.0, 50000.0, None],
], columns=COLUMNAS_PERFIL)

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("perfil", "Perfil y suelos", ":material/layers:", 1),
    Cuadro("agua", "Agua", ":material/water_drop:", 1),
    Cuadro("geometria", "Pilote", ":material/vertical_align_bottom:", 2),
    Cuadro("cargas", "Cargas", ":material/download:", 2),
    Cuadro("metodos", "Métodos de cálculo", ":material/tune:", 3),
    Cuadro("fs", "Factores de seguridad", ":material/shield:", 3),
    Cuadro("capacidad", "Capacidad vertical", ":material/bar_chart:", 4),
    Cuadro("asentamiento", "Asentamiento", ":material/south:", 4),
    Cuadro("lateral", "Capacidad horizontal", ":material/east:", 4),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 5),
]

f = Flujo("pilotes", CUADROS, comun={
    "condicion": list(CONDICIONES)[0], "estratos": ESTRATOS_INICIALES, "hay_nf": True, "nf": 2.0,
    "seccion": list(SECCIONES)[0], "D": 0.60, "L": 15.0, "tipo": list(TIPOS)[0], "z_cab": 0.0,
    "material": list(MATERIALES)[0], "fc": 21.0, "propia": False, "area": 0.0645, "perimetro": 1.016,
    "inercia": 1.23e-4, "E_propio": 200.0,
    "Q": 600.0, "H": 30.0, "M": 0.0, "cabeza": list(CABEZAS)[0],
    "modelo_k": "nh", "suelo_nh": list(NH_DAS)[1], "nh": None, "kh": 20000.0, "N_punta": 0.0, "N_fuste": 0.0,
    **DEFECTOS_METODOS_PILOTE, **DEFECTOS_ASENTAMIENTO_PILOTE, **DEFECTOS_FS_PILOTE,
})


def motivo(error: ValueError) -> str:
    """Primera frase del mensaje de error, sin paréntesis, para una tabla."""
    return re.sub(r"\s*\([^)]*\)", "", str(error).split(". ")[0]).rstrip(".")


def nh_de(d) -> float:
    """nh dado o, si está vacío, el valor medio del rango de Das para la arena elegida."""
    return d.nh if d.nh is not None else sum(NH_DAS[d.suelo_nh]) / 2


# ---------------------------------------------------------------------------
# Cálculo (antes de los cuadros: algunos usan el perfil y el pilote)
# ---------------------------------------------------------------------------
def calcular():
    d = f.datos()
    nf = d.nf if d.hay_nf else None
    perfil = PerfilSuelo(estratos_desde_tabla(d.estratos), nivel_freatico=nf)
    pilote = Pilote(d.D, d.L, d.seccion, d.tipo, d.z_cab, d.material, d.fc,
                    E=d.E_propio * 1e6 if d.propia else None, area=d.area if d.propia else None,
                    perimetro=d.perimetro if d.propia else None, inercia=d.inercia if d.propia else None)
    opciones = dict(opciones_metodos_pilote(d), condicion=d.condicion, FS_punta=getattr(d, f"fsp_{d.condicion}"),
                    FS_fuste=getattr(d, f"fss_{d.condicion}"))
    r = capacidad_pilote(perfil, pilote, metodo_punta=d.metodo_punta, **opciones)
    return d, perfil, pilote, opciones, r


def calcular_asentamiento(d, perfil, pilote, r):
    Q_asent = d.Q + r.Qn
    Qwp, Qws = repartir_carga(Q_asent, r.Qp, r.Qs) if r.Qs > 0 else (Q_asent, 0.0)
    Es = d.Es if d.Es is not None else es_punta(perfil, pilote)
    return Q_asent, Qwp, Qws, asentamiento_pilote(pilote, Qwp, Qws, Es=Es, mu_s=d.mu_s, xi=d.xi)


def calcular_lateral(d, pilote):
    if d.H == 0 and (d.M == 0 or d.cabeza == "empotrada"):
        return None
    return analisis_lateral(pilote, d.H, d.M, nh=nh_de(d) if d.modelo_k == "nh" else None,
                            kh=d.kh if d.modelo_k == "kh" else None, cabeza=d.cabeza)


# ---------------------------------------------------------------------------
# Cuadros de entrada
# ---------------------------------------------------------------------------
with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "pilotes")
        f.cuadro_configuracion([opcion_condicion_pilote()],
                               "Normativa: NSR-10, H.4.4 y H.4.7. Teoría: Das, capítulo de pilotes.")

    elif f.activo == "perfil":
        encabezado("Perfil y suelos", "perfil")
        st.caption("Estratos de arriba hacia abajo; el perfil debe llegar al menos hasta la punta del pilote. En "
                   "arcillas saturadas (análisis no drenado) ponga phi = 0 y c = cu. E solo lo usan el método de "
                   "Vesić y el asentamiento; OCR solo el método beta.")
        f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                column_config=config_estratos(ESTRATOS_INICIALES))

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático", help="Si no se marca, se supone profundo."):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático [m]", min_value=0.0, step=0.1,
                     help="Medida desde la superficie del perfil. Bajo el nivel freático se usa gamma_sat y los "
                          "esfuerzos efectivos descuentan la presión de poros.")

    elif f.activo == "geometria":
        encabezado("Pilote", "pilotes")
        c1, c2, c3 = st.columns(3)
        f.widget(c1.selectbox, "seccion", "Sección", list(SECCIONES), format_func=SECCIONES.get,
                 help="Circular: pilas y pilotes de tubo. Cuadrada: pilotes prefabricados.")
        f.widget(c2.number_input, "D", "D: diámetro o lado [m]", min_value=0.10, max_value=3.0, step=0.05,
                 help="Diámetro de la sección circular o lado de la cuadrada.")
        f.widget(c3.number_input, "L", "L: longitud dentro del suelo [m]", min_value=1.0, max_value=80.0, step=0.5,
                 help="De la cabeza a la punta. La punta queda a la profundidad de la cabeza más L.")
        f.widget(c1.selectbox, "tipo", "Tipo de pilote", list(TIPOS), format_func=TIPOS.get,
                 help="Define el K por defecto de la fricción en suelos con fricción: K0 en preexcavados, 1.2 K0 "
                      "en hincados de bajo desplazamiento y 1.4 K0 en los de alto desplazamiento.")
        f.widget(c2.number_input, "z_cab", "Profundidad de la cabeza [m]", min_value=0.0, max_value=20.0, step=0.1,
                 help="0 si el pilote arranca en la superficie. Con un dado enterrado, la profundidad de su cara "
                      "inferior: el fuste se cuenta desde ahí.")
        material = f.widget(c3.selectbox, "material", "Material", list(MATERIALES), format_func=MATERIALES.get,
                            help="Da el módulo de elasticidad: concreto 4700 raíz(f'c) MPa (NSR-10 C.8.5.1) y "
                                 "acero 200 000 MPa (C.8.5.2).")
        f.widget(c1.number_input, "fc", "f'c del concreto [MPa]", min_value=14.0, max_value=60.0, step=1.0,
                 disabled=material != "concreto",
                 help="Resistencia especificada del concreto; solo se usa para el módulo Ep.")
        with st.expander("Sección propia (perfiles de acero, tubos, pilotes octogonales)"):
            propia = f.widget(st.checkbox, "propia", "Dar el área, el perímetro, la inercia y el módulo",
                              help="Para un perfil H se suelen usar el área y el perímetro del rectángulo que lo "
                                   "envuelve (la punta se tapona) y la inercia del perfil en la dirección de la "
                                   "carga lateral.")
            e1, e2, e3, e4 = st.columns(4)
            f.widget(e1.number_input, "area", "Área de la punta [m2]", min_value=0.001, max_value=10.0, step=0.001,
                     format="%.4f", disabled=not propia)
            f.widget(e2.number_input, "perimetro", "Perímetro [m]", min_value=0.05, max_value=20.0, step=0.01,
                     disabled=not propia)
            f.widget(e3.number_input, "inercia", "Inercia [m4]", min_value=1e-7, max_value=10.0, step=1e-5,
                     format="%.3e", disabled=not propia)
            f.widget(e4.number_input, "E_propio", "E del pilote [GPa]", min_value=1.0, max_value=250.0, step=1.0,
                     disabled=not propia)

    elif f.activo == "cargas":
        encabezado("Cargas en la cabeza", "pilotes_lateral")
        c1, c2, c3, c4 = st.columns(4)
        f.widget(c1.number_input, "Q", "Carga axial de servicio Q [kN]", min_value=0.0, step=10.0,
                 help="Compresión sin mayorar (carga muerta más carga viva) que lleva este pilote. Se compara con "
                      "la capacidad admisible y se usa en el asentamiento.")
        f.widget(c2.number_input, "H", "Fuerza horizontal H [kN]", min_value=0.0, step=5.0,
                 help="Carga lateral de servicio en la cabeza (por ejemplo, el cortante sísmico que le llega a "
                      "este pilote).")
        cabeza = f.widget(c4.radio, "cabeza", "Cabeza", list(CABEZAS), format_func=CABEZAS.get,
                          help="Libre: la cabeza gira (pilote aislado). Empotrada: un dado rígido le impide girar; "
                               "aparece un momento en la cabeza y el desplazamiento baja.")
        f.widget(c3.number_input, "M", "Momento M [kN·m]", step=5.0, disabled=cabeza == "empotrada",
                 help="Momento en la cabeza, positivo en el sentido de H. Con la cabeza empotrada no se usa: el "
                      "momento lo da el empotramiento.")

    elif f.activo == "metodos":
        encabezado("Métodos de capacidad axial", "pilotes")
        entradas_metodos_pilote(f)
        with st.expander("Correlaciones con el SPT (solo para comparar)"):
            s1, s2 = st.columns(2)
            f.widget(s1.number_input, "N_punta", "N60 cerca de la punta", min_value=0.0, max_value=100.0, step=1.0,
                     help="Promedio de unos 10 D arriba a 5 D debajo de la punta. 0: no se usa.")
            f.widget(s2.number_input, "N_fuste", "N60 promedio en el fuste", min_value=0.0, max_value=100.0,
                     step=1.0, help="Promedio a lo largo del pilote. 0: no se usa.")

    elif f.activo == "fs":
        encabezado("Factores de seguridad", "pilotes")
        entradas_factores_seguridad(f, f.valor("condicion"))

error = None
try:
    d, perfil, pilote, opciones, r = calcular()
except ValueError as e:
    error = str(e)


# ---------------------------------------------------------------------------
# Dibujo: perfil con el pilote y sus cargas
# ---------------------------------------------------------------------------
def dibujar_modelo():
    dd = f.datos()
    estratos = estratos_desde_tabla(dd.estratos)
    zf = max(sum(e.espesor for e in estratos), dd.z_cab + dd.L)
    nf = dd.nf if dd.hay_nf else None
    fig, ax = plt.subplots(figsize=(10, 3.0))
    dibujar_estratos(ax, estratos, 0, 10, zf, nf)
    ancho = 0.25
    ax.add_patch(Rectangle((5 - ancho / 2, -dd.z_cab - dd.L), ancho, dd.L, color="0.55", ec="0.2", zorder=3))
    if error is None and r.Qn > 0 and r.z_neutro is not None:
        ax.axhspan(-min(r.z_neutro, pilote.z_punta), -dd.z_cab, xmin=0.4, xmax=0.6, color="tab:red", alpha=0.15)
    ax.annotate("", (5, -dd.z_cab + 0.02 * zf), (5, -dd.z_cab + 0.22 * zf),
                arrowprops={"arrowstyle": "-|>", "color": "tab:red", "lw": 1.5}, annotation_clip=False)
    ax.text(5.15, -dd.z_cab + 0.15 * zf, f"Q = {dd.Q:g} kN", color="tab:red", fontsize=7)
    if dd.H > 0:
        ax.annotate("", (5 - ancho / 2, -dd.z_cab - 0.03 * zf), (3.8, -dd.z_cab - 0.03 * zf),
                    arrowprops={"arrowstyle": "-|>", "color": "tab:orange", "lw": 1.5})
        ax.text(3.8, -dd.z_cab - 0.08 * zf, f"H = {dd.H:g} kN", color="tab:orange", fontsize=7, va="top")
    ax.text(5.2, -dd.z_cab - dd.L, f"punta a {dd.z_cab + dd.L:g} m", fontsize=7, va="center")
    ax.set_xlim(0, 10)
    ax.set_ylim(-zf, 0.25 * zf)
    ax.set_xticks([])
    ax.set_ylabel("Elevación [m]", fontsize=8)
    ax.tick_params(labelsize=7)
    for lado in ("top", "right", "bottom"):
        ax.spines[lado].set_visible(False)
    fig.tight_layout(pad=0.3)
    st.pyplot(fig)
    plt.close(fig)


with f.dibujo:
    try:
        dibujar_modelo()
    except ValueError as e:
        st.warning(f"No se puede dibujar el modelo: {e}")
    st.caption("Escala vertical; el ancho del pilote no está a escala."
               + (f" Q admisible = {r.Q_adm_neta:,.0f} kN." if error is None else ""))


def dibujar_capacidad(perfil: PerfilSuelo, pilote: Pilote, r):
    """Fricción unitaria y resistencia acumulada del fuste."""
    fig, (ax2, ax3) = plt.subplots(1, 2, figsize=(10, 5), sharey=True)
    curva = r.curva_fuste()
    zs = [c["z"] for c in curva]
    ax2.plot([c["f"] for c in curva], zs, color="tab:red", lw=2)
    ax2.fill_betweenx(zs, 0, [c["f"] for c in curva], color="tab:red", alpha=0.15)
    ax2.set_xlabel("Fricción unitaria f [kPa]")
    ax2.set_title("Fricción en el fuste", fontsize=10)
    ax3.plot([c["Q"] for c in curva], zs, color="tab:blue", lw=2)
    ax3.set_xlabel("Resistencia acumulada [kN]")
    ax3.set_title("Fuste acumulado desde la cabeza", fontsize=10)
    nf = perfil.nivel_freatico
    for ax in (ax2, ax3):
        ax.axvline(0, color="0.4", lw=0.8)
        ax.grid(alpha=0.3)
        if nf is not None and nf <= perfil.profundidad_total:
            ax.axhline(nf, color="tab:blue", ls="--", lw=1)
        if r.z_critica is not None:
            ax.axhline(r.z_critica, color="0.4", ls=":", lw=1)
    if r.z_critica is not None:
        ax2.text(0.02, r.z_critica - 0.1, "profundidad crítica", fontsize=7, color="0.3",
                 transform=ax2.get_yaxis_transform(), va="bottom")
    ax2.set_ylim(max(zs), 0)
    ax2.set_ylabel("Profundidad z [m]")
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


# ---------------------------------------------------------------------------
# Cuadros de resultados
# ---------------------------------------------------------------------------
if f.activo in ("capacidad", "asentamiento", "lateral", "memoria"):
    with f.cuadro:
        if error is not None:
            st.error(error)
            st.stop()

        if f.activo == "capacidad":
            encabezado("Capacidad vertical", "pilotes")
            m = st.columns(5)
            m[0].metric("Punta Qp", f"{r.Qp:,.0f} kN", help=f"En {r.estrato_punta}, sigma'_v = {r.sigma_punta:.0f} kPa")
            m[1].metric("Fuste Qs", f"{r.Qs:,.0f} kN")
            m[2].metric("Última Qu", f"{r.Qu:,.0f} kN")
            m[3].metric("Admisible", f"{r.Q_adm_neta:,.0f} kN",
                        help=f"Qp/{r.FS_punta:g} + Qs/{r.FS_fuste:g}" + (" - Qn" if r.Qn > 0 else ""))
            m[4].metric("FS global equivalente", f"{r.FS_global:.2f}", help="Qu / (Qp/FS punta + Qs/FS fuste)")
            if d.Q <= r.Q_adm_neta:
                st.success(f"Q = {d.Q:,.0f} kN <= Q admisible = {r.Q_adm_neta:,.0f} kN: el pilote cumple "
                           f"({d.Q / r.Q_adm_neta:.0%} de la capacidad admisible).")
            else:
                st.error(f"Q = {d.Q:,.0f} kN > Q admisible = {r.Q_adm_neta:,.0f} kN: el pilote no cumple. "
                         "Alárguelo, aumente su diámetro o use más pilotes.")
            if r.Qn > 0:
                st.info(f"Fricción negativa: carga de arrastre Qn = {r.Qn:,.0f} kN, ya descontada de la capacidad "
                        "admisible.")
            for aviso in r.avisos:
                if not aviso.startswith("Fricción negativa"):
                    st.warning(aviso)
            fig = dibujar_capacidad(perfil, pilote, r)
            st.pyplot(fig)
            plt.close(fig)

            st.markdown("**Fricción por tramos**")
            mostrar_tabla([{"z sup [m]": t["z_sup"], "z inf [m]": t["z_inf"], "Estrato": t["estrato"],
                            "Método": t["metodo"], "f sup [kPa]": t["f_sup"], "f inf [kPa]": t["f_inf"],
                            "Q [kN]": t["Q"], "Sentido": "negativa" if t["negativa"] else "positiva"}
                           for t in r.tramos], {"f sup [kPa]": 1, "f inf [kPa]": 1, "Q [kN]": 1})
            st.markdown("**Comparación de métodos**")
            filas = []
            for mp, nombre in METODOS_PUNTA.items():
                try:
                    filas.append({"Resistencia": "Punta", "Método": nombre,
                                  "Q [kN]": capacidad_pilote(perfil, pilote, metodo_punta=mp, **opciones).Qp,
                                  "Nota": "en uso" if mp == d.metodo_punta else ""})
                except ValueError as e:
                    filas.append({"Resistencia": "Punta", "Método": nombre, "Q [kN]": None, "Nota": motivo(e)})
            if d.N_punta > 0:
                for ms in ("meyerhof", "briaud"):
                    filas.append({"Resistencia": "Punta", "Método": f"SPT, {ms.capitalize()}",
                                  "Q [kN]": punta_spt(d.N_punta, pilote, ms)["Qp"], "Nota": ""})
            hay_arcilla = any(perfil.estrato_en((t["z_sup"] + t["z_inf"]) / 2).phi == 0 and
                              perfil.estrato_en((t["z_sup"] + t["z_inf"]) / 2).c > 0 for t in r.tramos)
            if hay_arcilla:
                for ma, nombre in METODOS_ARCILLA.items():
                    otras = dict(opciones, metodo_arcilla=ma, phi_R=d.phi_R if ma == "beta" else opciones["phi_R"])
                    try:
                        filas.append({"Resistencia": "Fuste", "Método": nombre,
                                      "Q [kN]": capacidad_pilote(perfil, pilote, metodo_punta=d.metodo_punta,
                                                                 **otras).Qs,
                                      "Nota": "en uso" if ma == d.metodo_arcilla else ""})
                    except ValueError as e:
                        filas.append({"Resistencia": "Fuste", "Método": nombre, "Q [kN]": None, "Nota": motivo(e)})
            if d.N_fuste > 0:
                for ms in ("meyerhof", "briaud"):
                    filas.append({"Resistencia": "Fuste", "Método": f"SPT, {ms.capitalize()}",
                                  "Q [kN]": friccion_spt(d.N_fuste, pilote, ms)["Qs"], "Nota": ""})
            mostrar_tabla(filas, {"Q [kN]": 0})
            if hay_arcilla and d.metodo_arcilla != "beta":
                st.caption(f"beta con phi_R = {d.phi_R:g}° (cuadro Métodos de cálculo).")
            if d.modo_K != "propio":
                Ks = sorted({round(k_lateral(d.tipo, e.phi), 3) for e in perfil.estratos if e.phi > 0})
                if Ks:
                    st.caption("K por tipo de pilote en los estratos con fricción: " + ", ".join(f"{k:g}" for k in Ks))

        elif f.activo == "asentamiento":
            encabezado("Asentamiento elástico", "pilotes_lateral")
            entradas_asentamiento_pilote(f, es_punta(perfil, pilote))
            d = f.datos()
            Q_asent, Qwp, Qws, a = calcular_asentamiento(d, perfil, pilote, r)
            m = st.columns(4)
            m[0].metric("Acortamiento del pilote se1", f"{a.se1 * 1000:.1f} mm")
            m[1].metric("Por la punta se2", f"{a.se2 * 1000:.1f} mm")
            m[2].metric("Por el fuste se3", f"{a.se3 * 1000:.1f} mm")
            m[3].metric("Total se", f"{a.se * 1000:.1f} mm")
            st.caption(f"Carga {Q_asent:,.0f} kN" + (" (incluye la carga de arrastre Qn)" if r.Qn > 0 else "")
                       + f", repartida en {Qwp:,.0f} kN en la punta y {Qws:,.0f} kN por el fuste, en proporción a "
                         "Qp y Qs.")

        elif f.activo == "lateral":
            encabezado("Capacidad horizontal", "pilotes_lateral")
            c1, c2, c3 = st.columns(3)
            modelo_k = f.widget(c1.radio, "modelo_k", "Módulo de reacción horizontal", ["nh", "kh"],
                                format_func={"nh": "Crece con la profundidad: k = nh z",
                                             "kh": "Constante: k = kh D"}.get,
                                help="nh para arenas y arcillas normalmente consolidadas; kh constante para "
                                     "arcillas preconsolidadas.")
            suelo_nh = f.widget(c2.selectbox, "suelo_nh", "Arena (Tabla 11.15 de Das)", list(NH_DAS),
                                disabled=modelo_k != "nh", help="Propone el valor medio del rango de nh.")
            f.widget(c2.number_input, "nh", "nh [kN/m3]", min_value=100.0, max_value=60000.0, step=500.0,
                     disabled=modelo_k != "nh", placeholder=f"{sum(NH_DAS[suelo_nh]) / 2:.0f} (valor medio)",
                     help="Vacío: el valor medio del rango de Das para la arena elegida.")
            f.widget(c3.number_input, "kh", "kh [kN/m3]", min_value=500.0, max_value=1e6, step=1000.0,
                     disabled=modelo_k != "kh",
                     help="Módulo de reacción horizontal. La rigidez por metro de pilote es kh D.")
            d = f.datos()
            lat = calcular_lateral(d, pilote)
            if lat is None:
                st.info("No hay carga lateral en la cabeza (cuadro Cargas).")
            else:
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
                    texto = (f"Comprobación con {ana['metodo']}: desplazamiento de la cabeza "
                             f"{ana['y_cabeza'] * 1000:.2f} mm")
                    if ana.get("M_max") is not None:
                        texto += f", momento máximo {ana['M_max']:.1f} kN·m"
                    if "M_cabeza" in ana:
                        texto += f", momento en la cabeza {ana['M_cabeza']:.1f} kN·m"
                    st.caption(texto + ".")
                fig = dibujar_lateral(lat)
                st.pyplot(fig)
                plt.close(fig)
                with st.expander("Tabla de resultados a lo largo del pilote"):
                    mostrar_tabla(lat.tabla(), {"y [mm]": 3, "giro [mrad]": 3, "M [kN·m]": 1, "V [kN]": 1,
                                                "p [kN/m]": 1})

        else:
            encabezado("Memoria de cálculo", "pilotes")
            _, _, _, a = calcular_asentamiento(d, perfil, pilote, r)
            lat = calcular_lateral(d, pilote)
            memorias = [r.resumen(), a.resumen()] + ([lat.resumen()] if lat else [])
            f.memoria("\n\n".join(memorias), "Memoria de cálculo del pilote")
