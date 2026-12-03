"""Página de estabilidad de taludes: Bishop simplificado o Fellenius con
búsqueda del círculo crítico."""

import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from geotecnia_nsr10.suelo import PerfilSuelo
from geotecnia_nsr10.taludes import Circulo, Talud, buscar_circulo_critico, fs_bishop, fs_fellenius
from ayuda_app import encabezado
from utilidades_app import COLORES_ESTRATOS, estratos_desde_tabla

encabezado("Estabilidad de taludes", "taludes", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Arcilla limosa", 10.0, 18.0, 19.0, 20.0, 24.0],
    ["Arena densa", 10.0, 19.0, 20.0, 0.0, 34.0],
], columns=["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]"])

with st.sidebar:
    st.header("Geometría")
    H = st.number_input("Altura H [m]", 1.0, 60.0, value=8.0, step=0.5,
                        help="Diferencia de elevación entre el pie y la corona del talud.")
    beta = st.number_input("Inclinación beta [°]", 5.0, 90.0, value=26.57, step=1.0,
                           help="Ángulo de la cara del talud con la horizontal.")
    st.caption(f"Pendiente equivalente: {1 / math.tan(math.radians(beta)):.2f} H : 1 V")
    st.header("Agua")
    nf = None
    if st.checkbox("Hay nivel freático", value=True, help="Si no se marca, se supone profundo."):
        nf = st.number_input("Profundidad bajo la corona [m] (>= H)", 0.0, value=10.0, step=0.5,
                             help="Nivel freático horizontal. El modelo exige que esté a la altura "
                                  "del pie o más abajo: no representa el flujo dentro del talud.")
    st.header("Análisis")
    metodo = st.radio("Método", ["bishop", "fellenius"],
                      help="Bishop simplificado cumple el equilibrio vertical de cada dovela; "
                           "Fellenius ignora las fuerzas entre dovelas y suele ser conservador.",
                      format_func=lambda m: {"bishop": "Bishop simplificado", "fellenius": "Fellenius"}[m])
    fs_min = st.number_input("FS mínimo requerido", 1.0, 3.0, value=1.5, step=0.05,
                             help="NSR-10 Tabla H.2.4-1 (diseño): 1.50 en condición estática con "
                                  "agua subterránea normal y 1.05 en condición seudoestática.")

encabezado("Perfil de suelo", "perfil")
st.caption("Estratos horizontales de arriba hacia abajo, con profundidades medidas desde la corona. "
           "El perfil debe llegar por debajo del pie (más de H) para que haya círculos de base.")
tabla = st.data_editor(
    ESTRATOS_INICIALES, num_rows="dynamic", hide_index=True, width="stretch", key="estratos_talud",
    column_config={
        "Espesor [m]": st.column_config.NumberColumn(min_value=0.1, step=0.5, format="%.2f"),
        "gamma [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
        "gamma_sat [kN/m3]": st.column_config.NumberColumn(min_value=5.0, max_value=30.0, step=0.5),
        "c [kPa]": st.column_config.NumberColumn(min_value=0.0, step=5.0),
        "phi [°]": st.column_config.NumberColumn(min_value=0.0, max_value=45.0, step=1.0),
    },
)


@st.cache_data(show_spinner="Buscando el círculo crítico...")
def analizar(tabla: pd.DataFrame, H: float, beta: float, nf, metodo: str) -> dict:
    perfil = PerfilSuelo(estratos_desde_tabla(tabla), nivel_freatico=nf)
    talud = Talud(H, beta, perfil)
    r = buscar_circulo_critico(talud, metodo)
    c = r["circulo"]
    return {"FS": r["FS"], "xc": c.xc, "yc": c.yc, "R": c.R, "limites": r["limites"],
            "FS_bishop": fs_bishop(talud, c), "FS_fellenius": fs_fellenius(talud, c)}


try:
    perfil = PerfilSuelo(estratos_desde_tabla(tabla), nivel_freatico=nf)
    talud = Talud(H, beta, perfil)
    if perfil.profundidad_total <= H:
        raise ValueError(f"El perfil llega a {perfil.profundidad_total:.1f} m: debe ser más profundo "
                         f"que la altura del talud (H = {H:g} m).")
    r = analizar(tabla, H, beta, nf, metodo)
except ValueError as e:
    st.error(str(e))
    st.stop()

c = Circulo(r["xc"], r["yc"], r["R"])
cumple = r["FS"] >= fs_min
k1, k2, k3, k4 = st.columns(4)
k1.metric(f"FS ({'Bishop' if metodo == 'bishop' else 'Fellenius'})", f"{r['FS']:.3f}")
k2.metric("Estado", "Cumple" if cumple else "No cumple", f"FS mínimo {fs_min:g}",
          delta_color="off")
k3.metric("Bishop / Fellenius (mismo círculo)", f"{r['FS_bishop']:.3f} / {r['FS_fellenius']:.3f}")
k4.metric("Radio del círculo R [m]", f"{c.R:.2f}", f"centro ({c.xc:.2f}, {c.yc:.2f})",
          delta_color="off", delta_arrow="off")


def dibujar(talud: Talud, c: Circulo, limites):
    perfil, H = talud.perfil, talud.H
    xa, xb = limites
    x_izq = min(xa, 0.0) - 0.4 * H
    x_der = max(xb, talud.x_corona) + 0.4 * H
    y_fondo = max(H - perfil.profundidad_total, min(c.base(x) for x in np.linspace(xa, xb, 50)) - 0.3 * H)
    xs = np.linspace(x_izq, x_der, 400)
    sup = np.array([talud.superficie(x) for x in xs])

    fig, ax = plt.subplots(figsize=(10, 5.5))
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

    # dovelas y arco crítico
    xa_, xb_ = limites
    for x in np.linspace(xa_, xb_, 21):
        ax.plot([x, x], [c.base(x), talud.superficie(x)], color="tab:red", lw=0.4, alpha=0.6)
    xarc = np.linspace(xa_, xb_, 200)
    ax.plot(xarc, [c.base(x) for x in xarc], color="tab:red", lw=2, label="Círculo crítico")
    ax.plot(c.xc, c.yc, "o", color="tab:red", ms=4)
    for x in (xa_, xb_):
        ax.plot([c.xc, x], [c.yc, c.base(x)], color="tab:red", lw=0.6, ls=":")

    ax.set_xlim(x_izq, x_der)
    ax.set_ylim(y_fondo, max(c.yc, H) + 0.15 * H)
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("Elevación [m]")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=8, frameon=False)
    fig.tight_layout()
    return fig


st.pyplot(dibujar(talud, c, r["limites"]))
st.caption("Pie del talud en (0, 0); la masa desliza hacia la izquierda. Nivel freático horizontal. "
           "Búsqueda en malla de centros refinada, con círculos de pie, de cara y de base. "
           "Sin sobrecargas ni sismo.")
