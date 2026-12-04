"""Módulo de zapatas aisladas: dimensionamiento, capacidad portante,
asentamientos y diseño estructural (NSR-10), con el marco de cuadros de
flujo_app.py (sin etapas)."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Rectangle

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.suelo import PerfilSuelo
from geotecnia_nsr10.superficiales import Cargas, Columna, Materiales, Opciones, ParametrosSuelo, disenar_zapata
from utilidades_app import (COLORES_ESTRATOS, COLUMNAS, config_estratos, dibujar_estratos, estratos_desde_tabla,
                            mostrar_tabla)

encabezado("Diseño de zapatas aisladas (NSR-10)", "zapatas", nivel="title")

MODO_Q_ADM = "Dada por el estudio de suelos"
MODO_HOMOGENEO = "Suelo homogéneo (c, phi, gamma)"
MODO_PERFIL = "Perfil de suelo con nivel freático"
MODOS = [MODO_Q_ADM, MODO_HOMOGENEO, MODO_PERFIL]

ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno", 1.0, 17.0, None, 0.0, 0.0, None, None, None, None, None, None],
    ["Arena", 9.0, 18.0, 20.0, 0.0, 30.0, 25000.0, None, None, None, None, None],
], columns=list(COLUMNAS))

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("suelo", "Suelo", ":material/layers:", 1),
    Cuadro("agua", "Agua", ":material/water_drop:", 1),
    Cuadro("cimentacion", "Cimentación", ":material/foundation:", 2),
    Cuadro("geometria", "Columna", ":material/view_column:", 2),
    Cuadro("material", "Material", ":material/texture:", 2),
    Cuadro("cargas", "Cargas", ":material/download:", 3),
    Cuadro("capacidad", "Capacidad portante", ":material/bar_chart:", 4),
    Cuadro("asentamientos", "Asentamientos", ":material/south:", 4),
    Cuadro("dimensionamiento", "Dimensionamiento", ":material/square_foot:", 4),
    Cuadro("despiece", "Despiece y cantidades", ":material/table_chart:", 4),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 5),
]
CONFIGURACION = [
    Opcion("modo", "Presión admisible", st.selectbox, {
        "help": "Darla directamente (del estudio de suelos), o calcularla con la ecuación general de "
                "capacidad portante para un suelo homogéneo o para un perfil de estratos con nivel "
                "freático."}, (MODOS,)),
    Opcion("FS", "Factor de seguridad de la capacidad portante", st.number_input, {
        "min_value": 1.5, "step": 0.1,
        "help": "Sobre la capacidad última, cuando se calcula. NSR-10 Tabla H.4.7-1: 3.0 para carga muerta + "
                "carga viva normal."}),
    Opcion("contacto_pct", "Contacto mínimo con el suelo [%]", st.number_input, {
        "min_value": 50.0, "max_value": 100.0, "step": 5.0,
        "help": "100: la resultante de las cargas de servicio debe caer en el núcleo central (q_min >= 0). Con "
                "menos de 100 se acepta que parte de la base se despegue (excentricidad grande) si el área en "
                "contacto es al menos ese porcentaje; la presión máxima se calcula sin tracción en el suelo. Es "
                "un criterio del diseñador."}),
    Opcion("s_max_mm", "Asentamiento máximo [mm] (0 = no verificar)", st.number_input, {
        "min_value": 0.0, "step": 5.0, "help": "Asentamiento total admisible de la zapata (solo con perfil)."}),
]

f = Flujo("zapatas", CUADROS, comun={
    "modo": MODO_Q_ADM, "FS": 3.0, "contacto_pct": 100.0, "s_max_mm": 25.0,
    "q_adm": 250.0, "c": 10.0, "phi": 28.0, "gamma": 18.0, "estratos": ESTRATOS_INICIALES,
    "hay_nf": True, "nf": 2.5,
    "Df": 1.5, "rel": 1.0, "c1": 0.40, "c2": 0.40, "fc": 21.0, "fy": 420.0,
    "PD": 600.0, "PL": 300.0, "MxD": 0.0, "MxL": 0.0, "MyD": 0.0, "MyL": 0.0,
})

# ---------------------------------------------------------------------------
# Cuadros de entrada
# ---------------------------------------------------------------------------
with f.cuadro:
    modo = f.valor("modo")
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "capacidad")
        f.cuadro_configuracion(CONFIGURACION, "Capacidad portante con la ecuación general (Meyerhof, factores "
                                              "de forma de De Beer y de profundidad de Hansen). Concreto según "
                                              "el Título C de la NSR-10.")

    elif f.activo == "suelo":
        encabezado("Suelo", "perfil" if modo == MODO_PERFIL else "capacidad")
        st.caption(f"Presión admisible: **{modo}** (se cambia en Configuración).")
        if modo == MODO_Q_ADM:
            f.widget(st.number_input, "q_adm", "q_adm [kPa]", min_value=10.0, step=10.0,
                     help="Presión admisible bruta recomendada por el estudio de suelos.")
        elif modo == MODO_HOMOGENEO:
            c1, c2, c3 = st.columns(3)
            f.widget(c1.number_input, "c", "c [kPa]", min_value=0.0,
                     help="Cohesión del suelo de apoyo: c' en análisis drenado o su (con phi = 0) en arcillas "
                          "a corto plazo.")
            f.widget(c2.number_input, "phi", "phi [grados]", min_value=0.0, max_value=45.0,
                     help="Ángulo de fricción interna del suelo de apoyo.")
            f.widget(c3.number_input, "gamma", "gamma [kN/m3]", min_value=10.0, help="Peso unitario del suelo.")
        else:
            st.caption("Estratos de arriba hacia abajo. gamma se usa sobre el nivel freático y gamma_sat debajo "
                       "de él; si gamma_sat queda vacío se usa gamma. El perfil debe llegar al menos hasta "
                       "Df + B. Para asentamientos: E en los estratos dentro de 2B a 4B bajo la base "
                       "(inmediato) y Cc, e0 (y Cr, OCR si es sobreconsolidado) en los estratos compresibles.")
            f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                    column_config=config_estratos(ESTRATOS_INICIALES))

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if modo != MODO_PERFIL:
            st.info("El nivel freático solo se usa con el perfil de suelo (Configuración).")
        elif f.widget(st.checkbox, "hay_nf", "Hay nivel freático", help="Si no se marca, se supone profundo."):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático [m]", min_value=0.0, step=0.1,
                     help="Desde la superficie del terreno.")

    elif f.activo == "cimentacion":
        encabezado("Cimentación", "zapatas")
        c1, c2 = st.columns(2)
        f.widget(c1.number_input, "Df", "Profundidad de desplante Df [m]", min_value=0.5, step=0.1,
                 help="De la superficie del terreno a la base de la zapata.")
        f.widget(c2.number_input, "rel", "Relación L/B deseada", min_value=1.0, max_value=3.0, step=0.1,
                 help="Proporción de la planta: 1 es una zapata cuadrada. B y L los calcula el programa.")

    elif f.activo == "geometria":
        encabezado("Columna", "zapatas")
        c1, c2 = st.columns(2)
        f.widget(c1.number_input, "c1", "c1 (dirección x) [m]", min_value=0.15, step=0.05,
                 help="Lado de la columna paralelo a B (dirección x).")
        f.widget(c2.number_input, "c2", "c2 (dirección y) [m]", min_value=0.15, step=0.05,
                 help="Lado de la columna paralelo a L (dirección y).")

    elif f.activo == "material":
        encabezado("Material", "zapatas")
        c1, c2 = st.columns(2)
        f.widget(c1.number_input, "fc", "f'c [MPa]", min_value=17.5, step=3.5,
                 help="Resistencia especificada a la compresión del concreto.")
        f.widget(c2.number_input, "fy", "fy [MPa]", min_value=280.0, step=10.0,
                 help="Resistencia a la fluencia del acero de refuerzo.")

    elif f.activo == "cargas":
        encabezado("Cargas de servicio", "zapatas")
        c1, c2 = st.columns(2)
        f.widget(c1.number_input, "PD", "Carga muerta PD [kN]", min_value=0.0, step=10.0,
                 help="Carga muerta de servicio de la columna, sin mayorar. La aplicación aplica las "
                      "combinaciones 1.4D y 1.2D + 1.6L (NSR-10 B.2.4).")
        f.widget(c2.number_input, "PL", "Carga viva PL [kN]", min_value=0.0, step=10.0,
                 help="Carga viva de servicio de la columna, sin mayorar.")
        f.widget(c1.number_input, "MxD", "MxD [kN·m] (excentricidad en x)",
                 help="Momento de carga muerta que produce excentricidad en x: ex = Mx / P.")
        f.widget(c2.number_input, "MxL", "MxL [kN·m]", help="Momento de carga viva en la dirección x.")
        f.widget(c1.number_input, "MyD", "MyD [kN·m] (excentricidad en y)",
                 help="Momento de carga muerta que produce excentricidad en y: ey = My / P.")
        f.widget(c2.number_input, "MyL", "MyL [kN·m]", help="Momento de carga viva en la dirección y.")

# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
d = f.datos()
nf = d.nf if d.hay_nf else None
perfil = r = error = None
try:
    q_adm = d.q_adm if d.modo == MODO_Q_ADM else None
    suelo = ParametrosSuelo(c=d.c, phi=d.phi, gamma=d.gamma, FS=d.FS) if d.modo == MODO_HOMOGENEO else None
    if d.modo == MODO_PERFIL:
        perfil = PerfilSuelo(estratos_desde_tabla(d.estratos), nivel_freatico=nf)
    r = disenar_zapata(
        Cargas(d.PD, d.PL, d.MxD, d.MxL, d.MyD, d.MyL), Columna(d.c1, d.c2),
        q_adm=q_adm, suelo=suelo, perfil=perfil, FS=d.FS,
        materiales=Materiales(fc=d.fc, fy=d.fy),
        opciones=Opciones(Df=d.Df, relacion_LB=d.rel,
                          asentamiento_max=d.s_max_mm / 1000 if d.s_max_mm > 0 else None,
                          contacto_min=d.contacto_pct / 100 if d.contacto_pct < 100 else None),
    )
except ValueError as e:
    error = str(e)


# ---------------------------------------------------------------------------
# Dibujo: corte de la zapata en el terreno
# ---------------------------------------------------------------------------
def dibujar_corte():
    B = r.B if r else 1.5
    h = r.h if r else 0.4
    Df = d.Df
    z_max = Df + 1.5 * B
    arriba = 0.35 * z_max
    ancho = (10 / 3.0) * (z_max + arriba)
    fig, ax = plt.subplots(figsize=(10, 3.0))
    if perfil is not None:
        dibujar_estratos(ax, perfil.estratos, -ancho / 2, ancho / 2, z_max, nf)
    else:
        ax.add_patch(Rectangle((-ancho / 2, -z_max), ancho, z_max, color=COLORES_ESTRATOS[1], ec="0.5", lw=0.5))
    ax.plot([-ancho / 2, ancho / 2], [0, 0], color="0.3", lw=1.2)
    # zapata, columna y carga
    ax.add_patch(Rectangle((-B / 2, -Df), B, h, color="0.75", ec="0.2", lw=1.2, hatch="//", zorder=3))
    ax.add_patch(Rectangle((-d.c1 / 2, -Df + h), d.c1, Df - h + 0.25 * arriba, color="0.65", ec="0.2", lw=1.2,
                           zorder=3))
    P = d.PD + d.PL
    ax.annotate("", (0, 0.3 * arriba), (0, 0.95 * arriba),
                arrowprops={"arrowstyle": "-|>", "color": "tab:red", "lw": 1.5})
    ax.text(0.03 * ancho, 0.7 * arriba, f"P = {P:g} kN", color="tab:red", fontsize=8, va="center")
    # cotas
    ax.annotate("", (-B / 2, -Df - 0.12 * z_max), (B / 2, -Df - 0.12 * z_max),
                arrowprops={"arrowstyle": "<->", "color": "tab:green", "lw": 1})
    ax.text(0, -Df - 0.14 * z_max, f"B = {B:.2f} m" if r else "B por calcular", ha="center", va="top",
            fontsize=8, color="tab:green")
    xc = -B / 2 - 0.08 * ancho
    ax.annotate("", (xc, 0), (xc, -Df), arrowprops={"arrowstyle": "<->", "color": "tab:green", "lw": 1})
    ax.text(xc - 0.01 * ancho, -Df / 2, f"Df = {Df:g} m", ha="right", va="center", fontsize=8, color="tab:green")
    ax.set_xlim(-ancho / 2, ancho / 2)
    ax.set_ylim(-z_max, arriba)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout(pad=0.2)
    st.pyplot(fig)
    plt.close(fig)


with f.dibujo:
    try:
        dibujar_corte()
    except ValueError as e:
        st.warning(f"No se puede dibujar el modelo: {e}")
    if r is not None:
        st.caption(f"B = {r.B:.2f} m, L = {r.L:.2f} m, h = {r.h:.2f} m. "
                   + ("Cumple todas las verificaciones." if r.cumple else "No cumple alguna verificación."))


def dibujar_esfuerzos(perfil: PerfilSuelo, Df: float, B: float):
    """Diagrama de esfuerzos verticales in situ con la zona de falla Df a Df + B."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    zs = sorted(set(perfil.profundidades_clave()) | {Df, min(Df + B, perfil.profundidad_total)})
    filas = perfil.tabla_esfuerzos(zs)
    ax.axhspan(Df, Df + B, color="tab:orange", alpha=0.12)
    ax.plot([x["sigma"] for x in filas], zs, label="sigma (total)", color="0.3")
    ax.plot([x["u"] for x in filas], zs, label="u (poros)", color="tab:blue")
    ax.plot([x["sigma_ef"] for x in filas], zs, label="sigma' (efectivo)", color="tab:red", lw=2)
    if perfil.nivel_freatico is not None and perfil.nivel_freatico <= perfil.profundidad_total:
        ax.axhline(perfil.nivel_freatico, color="tab:blue", ls="--", lw=1)
    ax.set_ylim(perfil.profundidad_total, 0)
    ax.set_xlim(left=0)
    ax.set_xlabel("Esfuerzo vertical [kPa]")
    ax.set_ylabel("Profundidad z [m]")
    ax.grid(alpha=0.3)
    ax.set_title("Esfuerzos in situ (zona sombreada: Df a Df + B)", fontsize=10)
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Cuadros de resultados
# ---------------------------------------------------------------------------
RESULTADOS = ("capacidad", "asentamientos", "dimensionamiento", "despiece", "memoria")
if f.activo in RESULTADOS:
    with f.cuadro:
        if error is not None:
            st.error(error)
            st.stop()

        if f.activo == "capacidad":
            encabezado("Capacidad portante", "capacidad")
            if not r.geotecnia:
                st.info(f"Presión admisible dada por el estudio de suelos: q_adm = {d.q_adm:g} kPa. Para "
                        "calcularla, cambie la presión admisible en Configuración.")
            else:
                g = r.geotecnia
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Sobrecarga q [kPa]", f"{g['q']:.1f}")
                m2.metric("gamma_eq [kN/m³]", f"{g['gamma_eq']:.2f}")
                m3.metric("q_ult [kPa]", f"{g['qu']:.1f}")
                m4.metric(f"q_adm [kPa] (FS = {g['FS']:g})", f"{g['q_adm']:.1f}")
                if "caso_nf" in g:
                    st.info(f"Estrato de apoyo: {g['estrato'] or 'sin nombre'}. Nivel freático: {g['caso_nf']}.")
                for aviso in g.get("avisos", []):
                    st.warning(aviso)
                if perfil is not None:
                    fig = dibujar_esfuerzos(perfil, d.Df, min(r.B, r.L))
                    st.pyplot(fig)
                    plt.close(fig)

        elif f.activo == "asentamientos":
            encabezado("Asentamientos", "asentamientos")
            if not r.asentamientos:
                st.info("Los asentamientos se calculan con el perfil de suelo (Configuración), con E en los "
                        "estratos bajo la base o Cc y e0 en los compresibles.")
            else:
                a = r.asentamientos
                s1, s2, s3, s4 = st.columns(4)
                s1.metric("Presión de servicio [kPa]", f"{a['q']:.1f}")
                s2.metric("Inmediato [mm]", f"{a['Se'] * 1000:.1f}" if a["Se"] is not None else "-")
                s3.metric("Consolidación [mm]", f"{a['Sc'] * 1000:.1f}" if a["Sc"] is not None else "-")
                estado = "" if a["cumple"] is None else (" (cumple)" if a["cumple"] else " (no cumple)")
                s4.metric("Total [mm]" + estado, f"{a['total'] * 1000:.1f}")
            for aviso in r.avisos:
                if aviso.startswith(("Asentamiento", "El asentamiento")):
                    st.warning(aviso)

        elif f.activo == "dimensionamiento":
            encabezado("Dimensionamiento", "zapatas")
            col_a, col_b, col_c, col_d = st.columns(4)
            col_a.metric("B [m]", f"{r.B:.2f}")
            col_b.metric("L [m]", f"{r.L:.2f}")
            col_c.metric("h [m]", f"{r.h:.2f}")
            col_d.metric("Estado", "Cumple" if r.cumple else "No cumple")
            p = r.planta
            st.caption(f"Servicio: q_max = {p['q_max']:.1f} kPa (q_ef = {p['q_ef']:.1f} kPa), "
                       f"q_min = {p['q_min']:.1f} kPa"
                       + (f"; contacto parcial en el {100 * p['contacto']:.0f} % del área." if p["contacto"] < 1
                          else "; toda la base en contacto."))
            izq, der = st.columns([1, 1])
            with izq:
                fig, ax = plt.subplots(figsize=(5, 5))
                ax.add_patch(Rectangle((-r.B / 2, -r.L / 2), r.B, r.L, fill=False, lw=2))
                b1, b2 = d.c1 + r.d, d.c2 + r.d
                ax.add_patch(Rectangle((-b1 / 2, -b2 / 2), b1, b2, fill=False, ls="--", color="tab:red",
                                       label="Perímetro crítico de punzonamiento"))
                ax.add_patch(Rectangle((-d.c1 / 2, -d.c2 / 2), d.c1, d.c2, color="0.4", label="Columna"))
                ax.set_xlim(-r.B / 2 - 0.2, r.B / 2 + 0.2)
                ax.set_ylim(-r.L / 2 - 0.2, r.L / 2 + 0.2)
                ax.set_aspect("equal")
                ax.set_xlabel("x [m]")
                ax.set_ylabel("y [m]")
                ax.set_title("Vista en planta")
                ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8, frameon=False)
                st.pyplot(fig)
                plt.close(fig)
            with der:
                st.markdown("**Chequeos**")
                mostrar_tabla([{"Chequeo": nombre, "Vu [kN]": c["Vu"], "phiVc [kN]": c["phiVc"],
                                "Vu/phiVc": c["relacion"]}
                               for nombre, c in (("Punzonamiento", r.punzonamiento), ("Cortante en x", r.cortante_x),
                                                 ("Cortante en y", r.cortante_y))],
                              {"Vu [kN]": 1, "phiVc [kN]": 1, "Vu/phiVc": 2})
                st.markdown("**Refuerzo**")
                for nombre, rf in (("Paralelo a B (x)", r.refuerzo_x), ("Paralelo a L (y)", r.refuerzo_y)):
                    st.write(f"{nombre}: {rf['n']} barras {rf['barra']} cada {rf['s'] * 100:.0f} cm")

        elif f.activo == "despiece":
            encabezado("Despiece y cantidades", "zapatas")
            mostrar_tabla([{"Marca": x["marca"], "Cantidad": x["cantidad"], "Barra": x["barra"],
                            "Longitud [m]": x["longitud"], "Forma": x["forma"], "Peso [kg]": x["peso"]}
                           for x in r.despiece], {"Longitud [m]": 2, "Peso [kg]": 1})
            k1, k2, k3 = st.columns(3)
            k1.metric("Acero [kg]", f"{r.cantidades['acero_kg']:.1f}")
            k2.metric("Concreto [m³]", f"{r.cantidades['concreto_m3']:.2f}")
            k3.metric("Cuantía [kg/m³]", f"{r.cantidades['cuantia_kg_m3']:.1f}")

        else:
            encabezado("Memoria de cálculo", "zapatas")
            f.memoria(r.resumen(), "Memoria de cálculo de la zapata")
