"""Página de estabilidad de taludes: Bishop simplificado, Spencer o Fellenius con
búsqueda del círculo crítico.

Marco de cuadros y etapas (flujo_app.py): la geometría y los suelos son
comunes; el nivel freático es de cada etapa, para comparar, por ejemplo, el
talud seco y con agua."""

import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.suelo import PerfilSuelo
from geotecnia_nsr10.taludes import Circulo, Talud, buscar_circulo_critico, fs_bishop, fs_fellenius
from utilidades_app import COLORES_ESTRATOS, config_estratos, estratos_desde_tabla, mostrar_tabla

encabezado("Estabilidad de taludes", "taludes", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Arcilla limosa", 10.0, 18.0, 19.0, 20.0, 24.0],
    ["Arena densa", 10.0, 19.0, 20.0, 0.0, 34.0],
], columns=["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]"])
METODOS = {"bishop": "Bishop simplificado", "spencer": "Spencer", "fellenius": "Fellenius"}

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("geometria", "Geometría", ":material/landslide:", 1),
    Cuadro("perfil", "Perfil y suelos", ":material/layers:", 2),
    Cuadro("agua", "Agua", ":material/water_drop:", 3),
    Cuadro("analisis", "Análisis", ":material/bar_chart:", 4),
]
CONFIGURACION = [
    Opcion("metodo", "Método de análisis", st.selectbox, {
        "format_func": METODOS.get,
        "help": "Bishop simplificado cumple el equilibrio vertical de cada dovela; Spencer cumple el equilibrio "
                "completo (fuerzas y momentos) con fuerzas entre dovelas inclinadas theta, y el círculo crítico "
                "se busca con Bishop; Fellenius ignora las fuerzas entre dovelas y suele ser conservador."}, (list(METODOS),)),
    Opcion("fs_min", "FS mínimo requerido", st.number_input, {
        "min_value": 1.0, "max_value": 3.0, "step": 0.05,
        "help": "NSR-10 Tabla H.2.4-1 (diseño): 1.50 en condición estática con agua subterránea normal y "
                "1.05 en condición seudoestática."}),
]

f = Flujo("taludes", CUADROS,
          comun={"metodo": "bishop", "fs_min": 1.5, "H": 8.0, "beta": 26.57, "estratos": ESTRATOS_INICIALES},
          etapa={"hay_nf": True, "nf": 10.0})

# ---------------------------------------------------------------------------
# Cuadros de entrada
# ---------------------------------------------------------------------------
with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "taludes")
        f.cuadro_configuracion(CONFIGURACION, "Superficie de falla **circular**, con búsqueda del círculo "
                                              "crítico en una malla de centros refinada.")

    elif f.activo == "geometria":
        encabezado("Geometría", "taludes")
        c1, c2 = st.columns(2)
        f.widget(c1.number_input, "H", "Altura H [m]", min_value=1.0, max_value=60.0, step=0.5,
                 help="Diferencia de elevación entre el pie y la corona del talud.")
        beta = f.widget(c2.number_input, "beta", "Inclinación beta [°]", min_value=5.0, max_value=90.0,
                        step=1.0, help="Ángulo de la cara del talud con la horizontal.")
        st.caption(f"Pendiente equivalente: {1 / math.tan(math.radians(beta)):.2f} H : 1 V. Pie del talud "
                   "en (0, 0); la masa desliza hacia la izquierda.")
        f.nota_etapa("H")

    elif f.activo == "perfil":
        encabezado("Perfil y suelos", "perfil")
        st.caption("Estratos horizontales de arriba hacia abajo, con profundidades medidas desde la corona. "
                   "El perfil debe llegar por debajo del pie (más de H) para que haya círculos de base.")
        f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                column_config=config_estratos(ESTRATOS_INICIALES))
        f.nota_etapa("estratos")

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático", help="Si no se marca, se supone profundo."):
            f.widget(st.number_input, "nf", "Profundidad bajo la corona [m] (>= H)", min_value=0.0, step=0.5,
                     help="Nivel freático horizontal. El modelo exige que esté a la altura del pie o más "
                          "abajo: no representa el flujo dentro del talud.")
        f.nota_etapa("nf")


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Buscando el círculo crítico...")
def analizar(tabla: pd.DataFrame, H: float, beta: float, nf, metodo: str) -> dict:
    perfil = PerfilSuelo(estratos_desde_tabla(tabla), nivel_freatico=nf)
    talud = Talud(H, beta, perfil)
    r = buscar_circulo_critico(talud, metodo)
    c = r["circulo"]
    return {"FS": r["FS"], "xc": c.xc, "yc": c.yc, "R": c.R, "limites": r["limites"],
            "FS_bishop": fs_bishop(talud, c), "FS_fellenius": fs_fellenius(talud, c), "theta": r.get("theta")}


def modelo(i: int | None = None):
    """Talud de la etapa i (la activa si es None). Lanza ValueError si los datos no sirven."""
    d = f.datos(i)
    nf = d.nf if d.hay_nf else None
    perfil = PerfilSuelo(estratos_desde_tabla(d.estratos), nivel_freatico=nf)
    talud = Talud(d.H, d.beta, perfil)
    if perfil.profundidad_total <= d.H:
        raise ValueError(f"El perfil llega a {perfil.profundidad_total:.1f} m: debe ser más profundo que la "
                         f"altura del talud (H = {d.H:g} m).")
    return talud, nf


def resultado(i: int | None = None) -> dict:
    d = f.datos(i)
    _, nf = modelo(i)
    return analizar(d.estratos, d.H, d.beta, nf, d.metodo)


# el círculo crítico solo se busca en el cuadro de análisis (la búsqueda tarda unos segundos)
r = error = None
try:
    talud, nf = modelo()
    if f.activo == "analisis":
        r = resultado()
except ValueError as e:
    talud, error = None, str(e)


# ---------------------------------------------------------------------------
# Dibujo del modelo
# ---------------------------------------------------------------------------
def dibujar(talud: Talud, r: dict | None):
    perfil, H = talud.perfil, talud.H
    if r is not None:
        c = Circulo(r["xc"], r["yc"], r["R"])
        xa, xb = r["limites"]
    else:
        c, xa, xb = None, -0.5 * H, talud.x_corona + 0.5 * H
    x_izq = min(xa, 0.0) - 0.4 * H
    x_der = max(xb, talud.x_corona) + 0.4 * H
    y_fondo = -0.6 * H
    if c is not None:
        y_fondo = max(H - perfil.profundidad_total, min(c.base(x) for x in np.linspace(xa, xb, 50)) - 0.3 * H)
    y_fondo = max(y_fondo, H - perfil.profundidad_total)
    y_tope = (max(c.yc, H) if c else H) + 0.15 * H
    xs = np.linspace(x_izq, x_der, 400)
    sup = np.array([talud.superficie(x) for x in xs])

    fig, ax = plt.subplots(figsize=(10, 3.6))
    z = 0.0
    for i, e in enumerate(perfil.estratos):
        techo, piso = H - z, H - z - e.espesor
        z += e.espesor
        if techo <= y_fondo:
            break
        arriba = np.minimum(sup, techo)
        ax.fill_between(xs, np.maximum(piso, y_fondo), arriba, where=arriba > max(piso, y_fondo),
                        color=COLORES_ESTRATOS[i % len(COLORES_ESTRATOS)], ec="0.5", lw=0.5,
                        label=f"{e.nombre or f'Estrato {i + 1}'} (c = {e.c:g}, phi = {e.phi:g}°)")
    ax.plot(xs, sup, color="0.2", lw=1.5)
    if perfil.nivel_freatico is not None and H - perfil.nivel_freatico > y_fondo:
        ax.axhline(H - perfil.nivel_freatico, color="tab:blue", ls="--", lw=1, label="Nivel freático")
    if c is not None:
        for x in np.linspace(xa, xb, 21):
            ax.plot([x, x], [c.base(x), talud.superficie(x)], color="tab:red", lw=0.4, alpha=0.6)
        xarc = np.linspace(xa, xb, 200)
        ax.plot(xarc, [c.base(x) for x in xarc], color="tab:red", lw=2, label=f"Círculo crítico, FS = {r['FS']:.3f}")
        ax.plot(c.xc, c.yc, "o", color="tab:red", ms=4)
        for x in (xa, xb):
            ax.plot([c.xc, x], [c.yc, c.base(x)], color="tab:red", lw=0.6, ls=":")
    ax.set_xlim(x_izq, x_der)
    ax.set_ylim(y_fondo, y_tope)
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]", fontsize=8)
    ax.set_ylabel("Elevación [m]", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=7, frameon=False)
    fig.tight_layout(pad=0.3)
    return fig


with f.dibujo:
    if talud is not None:
        fig = dibujar(talud, r)
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.warning(f"No se puede dibujar el modelo: {error}")
    st.caption(f"Etapa {f.etapa + 1} de {f.n_etapas}. Método: {METODOS[f.valor('metodo')]}.")


# ---------------------------------------------------------------------------
# Análisis
# ---------------------------------------------------------------------------
if f.activo == "analisis":
    with f.cuadro:
        encabezado(f"Análisis de la etapa {f.etapa + 1}", "taludes")
        if error is not None:
            st.error(error)
            st.stop()
        d = f.datos()
        c = Circulo(r["xc"], r["yc"], r["R"])
        cumple = r["FS"] >= d.fs_min
        k1, k2, k3, k4 = st.columns(4)
        k1.metric(f"FS ({METODOS[d.metodo]})", f"{r['FS']:.3f}",
                  None if r.get("theta") is None else f"theta = {r['theta']:.1f}°", delta_color="off")
        k2.metric("Estado", "Cumple" if cumple else "No cumple", f"FS mínimo {d.fs_min:g}", delta_color="off")
        k3.metric("Bishop / Fellenius (mismo círculo)", f"{r['FS_bishop']:.3f} / {r['FS_fellenius']:.3f}")
        k4.metric("Radio del círculo R [m]", f"{c.R:.2f}", f"centro ({c.xc:.2f}, {c.yc:.2f})",
                  delta_color="off", delta_arrow="off")
        if cumple:
            st.success(f"FS = {r['FS']:.3f} >= {d.fs_min:g}: el talud cumple en la etapa {f.etapa + 1}.")
        else:
            st.error(f"FS = {r['FS']:.3f} < {d.fs_min:g}: el talud no cumple en la etapa {f.etapa + 1}.")
        st.caption("Nivel freático horizontal. Búsqueda en malla de centros refinada, con círculos de pie, de "
                   "cara y de base. Sin sobrecargas ni sismo.")

        if f.n_etapas > 1:
            encabezado("Comparación de etapas", "taludes", nivel="markdown")
            filas = []
            for i in range(f.n_etapas):
                di = f.datos(i)
                fila = {"Etapa": i + 1, "NF [m]": di.nf if di.hay_nf else None}
                try:
                    ri = resultado(i)
                    fila.update({"FS": ri["FS"], "Estado": "Cumple" if ri["FS"] >= di.fs_min else "No cumple"})
                except ValueError as e:
                    fila["Estado"] = str(e)
                filas.append(fila)
            mostrar_tabla(filas, {"FS": 3})
